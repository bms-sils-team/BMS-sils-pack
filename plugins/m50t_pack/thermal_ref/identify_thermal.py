"""Identify the single-cell thermal parameters of the LG INR21700-M50T from measured records.

Identifies C (heat capacity, J/K) and R_amb (resistance from the cell to its surroundings, K/W) of the one-node model
of thermal_model.py from the surface temperature that the Imperial College M50T records carry (Kirkaldy et al.,
Zenodo 7235858 and 10637534, CC BY 4.0), then checks the result on hold-out records that the fit never saw.

Heat is computed from the measurement itself, not from a model: Q = I (V - U), with U the open-circuit voltage
estimated from the record's own rests (the voltage at the end of every rest, interpolated over the charge passed).
Records with GITT pulses or hybrid pulses and their relaxations suit this best. A record without rests needs an OCV
table (--ocv-table, --capacity-ah, --soc0). Reversible (entropic) heat is not included: no M50T value is public.

Input: the CSV files of the Imperial records, columns found by name: "Time (s)", "Voltage (V)", "Current (mA)"
(discharge negative), "Temperature (degC)". The data stays outside every repository; pass the file paths.

    py -3.12 -P plugins/m50t_pack/thermal_ref/identify_thermal.py ^
        --fit "<data>\\...\\cell D - RPT0 - GITT data.csv" ^
        --holdout "<data>\\...\\cell E - RPT0 - GITT data.csv" --holdout "<data>\\...\\cell F - RPT0 - GITT data.csv"
    (add --write to store the result in plugins/m50t_pack/data/m50t_thermal.json; the layout editor's preview
     constants in tools/layout_editor/layout_core.js are updated with it, and use the identified values only if the
     hold-out acceptance was met)

Choose the fit and hold-out records before looking at any result and write the choice down (docs/thermal_model.md).
Needs numpy and scipy (both in the platform's requirements.txt).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_thermal_params as mtp  # noqa: E402
import thermal_model as tm  # noqa: E402

EDITOR_JS = Path(__file__).resolve().parents[3] / "tools" / "layout_editor" / "layout_core.js"

COLUMNS = {"t": "Time (s)", "v": "Voltage (V)", "i_ma": "Current (mA)", "temp": "Temperature (degC)"}


@dataclass
class Record:
    name: str
    sha256: str
    t: np.ndarray       # s, uniform grid
    q: np.ndarray       # W, heat in each step [t_k, t_k+1)
    temp: np.ndarray    # degC, measured surface temperature on the grid
    t_amb: float        # degC


# --------------------------------------------------------------------------------------------------------------------
# reading


def read_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        header = [h.strip() for h in next(reader)]
        idx = {}
        for key, name in COLUMNS.items():
            hits = [k for k, h in enumerate(header) if h.lower() == name.lower()]
            if not hits:
                raise ValueError(f"{path.name}: column '{name}' not found (header: {header})")
            idx[key] = hits[0]
        rows = []
        for row in reader:
            try:
                rows.append([float(row[idx[k]]) for k in ("t", "v", "i_ma", "temp")])
            except (ValueError, IndexError):
                continue
    if len(rows) < 10:
        raise ValueError(f"{path.name}: fewer than 10 usable rows")
    m = np.array(rows)
    m = m[np.all(np.isfinite(m), axis=1)]
    keep = np.concatenate([[True], np.diff(m[:, 0]) > 0])  # strictly increasing time
    m = m[keep]
    return {"t": m[:, 0] - m[0, 0], "v": m[:, 1], "i": m[:, 2] / 1000.0, "temp": m[:, 3]}


def cumulative_ah(t: np.ndarray, i: np.ndarray) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(0.5 * (i[1:] + i[:-1]) * np.diff(t))]) / 3600.0


def rest_points(t: np.ndarray, i: np.ndarray, v: np.ndarray, q_ah: np.ndarray, temp: np.ndarray,
                rest_current_a: float, rest_min_s: float) -> list[tuple[float, float, float, float]]:
    """(charge Ah, voltage V, temperature degC, rest length s) at the end of every rest of at least rest_min_s."""
    out = []
    resting = np.abs(i) < rest_current_a
    k = 0
    n = len(t)
    while k < n:
        if not resting[k]:
            k += 1
            continue
        start = k
        while k < n and resting[k]:
            k += 1
        end = k - 1
        if t[end] - t[start] >= rest_min_s:
            out.append((q_ah[end], v[end], temp[end], t[end] - t[start]))
    return out


def open_circuit_voltage(t, i, v, temp, q_ah, args) -> tuple[np.ndarray, float]:
    """U along the record and the ambient estimate (temperature at the end of the longest rest)."""
    rests = rest_points(t, i, v, q_ah, temp, args.rest_current, args.rest_min)
    t_amb = args.ambient
    if t_amb is None:
        if not rests:
            raise ValueError("no rest found to estimate the ambient temperature: give --ambient")
        t_amb = max(rests, key=lambda r: r[3])[2]
    if args.ocv_table:
        if args.capacity_ah is None or args.soc0 is None:
            raise ValueError("--ocv-table needs --capacity-ah and --soc0")
        tab = np.loadtxt(args.ocv_table, delimiter=",", skiprows=1)
        soc = np.clip(args.soc0 + q_ah / args.capacity_ah, tab[:, 0].min(), tab[:, 0].max())
        return np.interp(soc, tab[:, 0], tab[:, 1]), t_amb
    if len(rests) < 2:
        raise ValueError("fewer than two rests: U cannot be estimated; use a GITT or pulse record, or --ocv-table")
    rq = np.array([r[0] for r in rests])
    rv = np.array([r[1] for r in rests])
    order = np.argsort(rq)
    rq, rv = rq[order], rv[order]
    rq, uniq = np.unique(rq, return_index=True)
    return np.interp(q_ah, rq, rv[uniq]), t_amb


def load_record(path: Path, args) -> Record:
    data = path.read_bytes()
    d = read_csv(path)
    t, i, v, temp = d["t"], d["i"], d["v"], d["temp"]
    q_ah = cumulative_ah(t, i)
    u, t_amb = open_circuit_voltage(t, i, v, temp, q_ah, args)
    heat = i * (v - u)  # W; +charge convention: positive for charge (v > u) and for discharge (i < 0, v < u)
    # energy-preserving resampling to a uniform grid: heat per step from the integral of heat
    energy = np.concatenate([[0.0], np.cumsum(0.5 * (heat[1:] + heat[:-1]) * np.diff(t))])
    grid = np.arange(0.0, t[-1], args.dt)
    e_grid = np.interp(grid, t, energy)
    q_step = np.diff(e_grid) / args.dt
    temp_grid = np.interp(grid, t, temp)
    return Record(name=path.name, sha256=hashlib.sha256(data).hexdigest(), t=grid, q=np.append(q_step, q_step[-1]),
                  temp=temp_grid, t_amb=float(t_amb))


# --------------------------------------------------------------------------------------------------------------------
# model and fit


def simulate(rec: Record, c_j_k: float, r_k_w: float) -> np.ndarray:
    """One-node model on the uniform grid (exact for heat held over each step)."""
    from scipy.signal import lfilter

    dt = rec.t[1] - rec.t[0]
    a = math.exp(-dt / (c_j_k * r_k_w))
    y0 = rec.temp[0] - rec.t_amb
    y = lfilter([0.0, (1 - a) * r_k_w], [1.0, -a], rec.q, zi=[y0])[0]
    return y + rec.t_amb


def metrics(rec: Record, c: float, r: float) -> dict:
    err = simulate(rec, c, r) - rec.temp
    return {"rmse_k": float(np.sqrt(np.mean(err ** 2))), "max_abs_k": float(np.max(np.abs(err))),
            "t_rise_k": float(rec.temp.max() - rec.temp.min())}


def fit(records: list[Record], c0: float, r0: float) -> tuple[float, float]:
    from scipy.optimize import least_squares

    def residuals(p):
        c, r = math.exp(p[0]), math.exp(p[1])
        return np.concatenate([(simulate(rec, c, r) - rec.temp) for rec in records])

    best = None
    for r_start in (r0 / 4, r0, r0 * 4):  # a few starts against a local minimum
        sol = least_squares(residuals, x0=[math.log(c0), math.log(r_start)], method="trf", x_scale="jac")
        if best is None or sol.cost < best.cost:
            best = sol
    return math.exp(best.x[0]), math.exp(best.x[1])


# --------------------------------------------------------------------------------------------------------------------


def sync_editor(params: dict, path: Path = EDITOR_JS) -> bool:
    """Write the active parameters into the THERMAL object of the layout editor. Returns False if not found."""
    if not path.is_file():
        return False
    text = path.read_bytes().decode("utf-8")
    new = text
    for key, val in tm.editor_constants(params).items():
        lit = f"'{val}'" if isinstance(val, str) else repr(val)
        new, n = re.subn(rf"(\n    {key}: )([^,\s]+)", lambda m: m.group(1) + lit, new, count=1)
        if n != 1:
            return False
    if new != text:
        path.write_bytes(new.encode("utf-8"))
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Identify C and R_amb of the M50T one-node thermal model.")
    ap.add_argument("--fit", action="append", required=True, help="record used for the fit (repeatable)")
    ap.add_argument("--holdout", action="append", default=[], help="hold-out record, never used by the fit (repeatable)")
    ap.add_argument("--ambient", type=float, default=None, help="ambient temperature, degC (default: estimated)")
    ap.add_argument("--dt", type=float, default=2.0, help="resampling step, s (default 2)")
    ap.add_argument("--rest-current", type=float, default=0.02, help="current below which the cell rests, A")
    ap.add_argument("--rest-min", type=float, default=600.0, help="shortest rest used for U and the ambient, s")
    ap.add_argument("--ocv-table", default=None, help="CSV with header and columns soc,ocv_v (records without rests)")
    ap.add_argument("--capacity-ah", type=float, default=None)
    ap.add_argument("--soc0", type=float, default=None)
    ap.add_argument("--write", action="store_true", help="store the result in data/m50t_thermal.json")
    args = ap.parse_args(argv)

    params = json.loads(mtp.OUT.read_text(encoding="utf-8"))
    mass = params["geometry"]["mass_kg"]["value"]
    c0 = params["priors"]["heat_capacity_j_k"]["value"]
    r0 = params["priors"]["r_ambient_k_w"]["value"]
    acc = params["acceptance"]

    fit_recs = [load_record(Path(p), args) for p in args.fit]
    hold_recs = [load_record(Path(p), args) for p in args.holdout]
    names = {r.sha256 for r in fit_recs}
    if any(r.sha256 in names for r in hold_recs):
        print("ERROR: a hold-out record is also a fit record", file=sys.stderr)
        return 2

    c, r = fit(fit_recs, c0, r0)
    print(f"identified: C = {c:.2f} J/K (c_p = {c / mass:.0f} J/(kg K) with m = {mass * 1000:.2f} g), "
          f"R_amb = {r:.3f} K/W, tau = {c * r:.0f} s")
    rows = []
    for kind, recs in (("fit", fit_recs), ("holdout", hold_recs)):
        for rec in recs:
            m = metrics(rec, c, r)
            ok = m["rmse_k"] <= acc["surface_rmse_k"] and m["max_abs_k"] <= acc["surface_max_abs_k"]
            rows.append({"role": kind, "file": rec.name, "sha256": rec.sha256, "ambient_c": round(rec.t_amb, 3),
                         "rmse_k": round(m["rmse_k"], 4), "max_abs_k": round(m["max_abs_k"], 4),
                         "temperature_rise_k": round(m["t_rise_k"], 3), "meets_acceptance": ok})
            print(f"  {kind:8s} {rec.name}: RMSE {m['rmse_k']:.3f} K, max {m['max_abs_k']:.3f} K, "
                  f"rise {m['t_rise_k']:.2f} K, ambient {rec.t_amb:.2f} degC  {'ok' if ok else 'ABOVE LIMIT'}")
    held = [x for x in rows if x["role"] == "holdout"]
    accepted = bool(held) and all(x["meets_acceptance"] for x in held)
    if not held:
        print("note: no hold-out record given; the result cannot be accepted without one")
    print("acceptance on hold-out records:", "met" if accepted else "NOT met")

    if args.write:
        params["identified"] = {
            "heat_capacity_j_k": {"value": mtp.sig(c)},
            "specific_heat_j_kgk": {"value": mtp.sig(c / mass), "method": "heat_capacity_j_k / geometry.mass_kg"},
            "r_ambient_k_w": {"value": mtp.sig(r),
                              "note": "includes the surroundings of the test chamber; a pack housing or cooling changes it"},
            "tau_s": {"value": mtp.sig(c * r)},
            "source": "kirkaldy",
            "method": "least squares of the one-node model (thermal_model.py) on the measured surface temperature; heat "
                      "Q = I (V - U) with U from the record's own rests; no entropic heat; "
                      f"resampling step {args.dt} s",
            "records": rows,
            "acceptance_met": accepted,
        }
        mtp.write(params)
        print(f"wrote the identified block to {mtp.OUT.name}")
        if sync_editor(params):
            print(f"layout editor preview now uses the {tm.active_block(params)} parameters ({EDITOR_JS.name})")
        else:
            print("WARNING: could not update THERMAL in tools/layout_editor/layout_core.js; edit it by hand")
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
