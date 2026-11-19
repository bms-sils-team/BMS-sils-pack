"""Reference thermal model of the M50T pack: one lumped node per cell (module M04 PACK, thermal side).

This is the Python reference of the thermal network that the pack plugin will build in Simscape (step S10). It is used
for three things: the identification of the single-cell parameters (identify_thermal.py), the tests, and as the
reference that the layout editor's thermal preview (tools/layout_editor/layout_core.js) must agree with.

Model, per cell i (temperatures in degC, heat in W, conductances in W/K):

    C dT_i/dt = Q_i - G_amb,i (T_i - T_amb) - G_base (T_i - T_plate) - sum_j G_ij (T_i - T_j)

- C = m c_p: heat capacity of one cell.
- G_amb,i = (1 / R_amb) (a_side f_i + a_end): from the cell surface to the surrounding air. R_amb is identified on a
  single free cell. a_side and a_end are the side and end shares of the cell's surface. f_i is the exposed share of
  the side: a neighbour at centre distance w hides the angle 2 asin(D / (2 w)) of the side, fully when the cans touch
  and fading linearly to nothing at a gap of one diameter (geometric assumption, not measured on M50T packs).
- G_base: from the cell to a base cooling plate when the layout uses one; the M50T's measured base cell cooling
  coefficient (Marzook et al. 2022) is the conductance from the positive cap to the base, so it bounds this path.
- G_ij: conduction between neighbouring cans through the gap medium (air unless a filler is named), from the exact
  two-dimensional shape factor of two parallel cylinders. Only pairs whose gap is below one diameter are joined.

Coupling is one way: the electrical model supplies Q_i, the thermal model reports temperatures, and nothing feeds back
into the electrical model (the identified cell tables are flat over temperature; pack README, "Thermal scope").

Standard library and numpy only.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

PARAMS_FILE = Path(__file__).resolve().parents[1] / "data" / "m50t_thermal.json"


# --------------------------------------------------------------------------------------------------------------------
# parameters


@dataclass(frozen=True)
class CellThermal:
    """Thermal parameters of one cell. SI units."""

    heat_capacity_j_k: float      # C = m c_p
    r_ambient_k_w: float          # 1 / G_amb
    length_m: float               # cell height, for the inter-cell conduction
    diameter_m: float
    gap_k_w_mk: float             # thermal conductivity of the gap medium
    g_base_w_k: float = 0.0       # 0 = no base plate

    @property
    def tau_s(self) -> float:
        return self.heat_capacity_j_k * self.r_ambient_k_w


def load_params(path: Path = PARAMS_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def active_block(params: dict) -> str:
    """'identified' when an identified block exists and met the acceptance on its hold-out records, else 'priors'."""
    ident = params.get("identified")
    return "identified" if ident and ident.get("acceptance_met") is True else "priors"


def editor_constants(params: dict) -> dict:
    """The THERMAL object of tools/layout_editor/layout_core.js, from the parameter file (same rule as "auto")."""
    src = active_block(params)
    block = params[src]
    return {"source": src,
            "heatCapacityJK": block["heat_capacity_j_k"]["value"],
            "rAmbientKW": block["r_ambient_k_w"]["value"],
            "lengthM": params["geometry"]["height_m"]["value"],
            "diameterM": params["geometry"]["diameter_m"]["value"],
            "gapKWmK": params["gap_medium"]["k_w_mk"]["value"],
            "cccBaseWK": params["base_cooling"]["ccc_base_w_k"]["value"]}


def core_temperature(t_surface_c, q_w, params: dict):
    """Quasi-steady core temperature: T_core = T_surface + Q R_core_surface (solid cylinder, uniform heat).

    Valid when the heat changes slowly against the radial time constant (about C R_core, ~1 min); an estimate only.
    """
    r = params["priors"]["r_core_surface_k_w"]["value"]
    return np.asarray(t_surface_c, dtype=float) + r * np.asarray(q_w, dtype=float)


def cell_thermal(params: dict, which: str = "auto", base_plate: bool = False,
                 gap_k_w_mk: float | None = None) -> CellThermal:
    """CellThermal from m50t_thermal.json.

    which = "identified" uses the identified block (error if it is missing), "prior" the documented priors,
    "auto" the identified block when its hold-out acceptance was met and the priors otherwise (active_block()).
    """
    ident = params.get("identified")
    if which == "identified" and not ident:
        raise ValueError("m50t_thermal.json has no identified block yet; run identify_thermal.py --write first")
    use_ident = which == "identified" or (which == "auto" and active_block(params) == "identified")
    geo = params["geometry"]
    if use_ident:
        c = ident["heat_capacity_j_k"]["value"]
        r = ident["r_ambient_k_w"]["value"]
    else:
        pri = params["priors"]
        c = pri["heat_capacity_j_k"]["value"]
        r = pri["r_ambient_k_w"]["value"]
    k_gap = params["gap_medium"]["k_w_mk"]["value"] if gap_k_w_mk is None else gap_k_w_mk
    g_base = params["base_cooling"]["ccc_base_w_k"]["value"] if base_plate else 0.0
    return CellThermal(heat_capacity_j_k=c, r_ambient_k_w=r, length_m=geo["height_m"]["value"],
                       diameter_m=geo["diameter_m"]["value"], gap_k_w_mk=k_gap, g_base_w_k=g_base)


# --------------------------------------------------------------------------------------------------------------------
# network


def pair_conductance(centre_distance_m: float, diameter_m: float, length_m: float, k_w_mk: float) -> float:
    """Conductance [W/K] between two parallel cylinders of equal diameter through a medium of conductivity k.

    Shape factor of two parallel cylinders in an infinite medium: S = 2 pi L / acosh((4 w^2 - 2 D^2) / (2 D^2)),
    w = centre distance. It neglects convection and radiation in the gap and the other cells nearby, so it is an
    estimate of the trend with spacing, not a validated value.
    """
    if centre_distance_m <= diameter_m:
        raise ValueError("cells touch or overlap: the shape factor needs a positive gap")
    x = (4 * centre_distance_m ** 2 - 2 * diameter_m ** 2) / (2 * diameter_m ** 2)
    return k_w_mk * 2 * math.pi * length_m / math.acosh(x)


def side_end_shares(diameter_m: float, length_m: float) -> tuple[float, float]:
    side = math.pi * diameter_m * length_m
    ends = 2 * math.pi * (diameter_m / 2) ** 2
    return side / (side + ends), ends / (side + ends)


def hidden_angle(centre_distance_m: float, diameter_m: float) -> float:
    """Angle [rad] of a cell's side hidden by one neighbour (exposure assumption, see the module notes)."""
    gap = centre_distance_m - diameter_m
    weight = max(0.0, 1.0 - gap / diameter_m)
    return 2 * math.asin(min(1.0, diameter_m / (2 * centre_distance_m))) * weight


@dataclass(frozen=True)
class Network:
    ids: list[str]
    g_amb: np.ndarray                       # W/K per cell, to ambient
    g_pairs: list[tuple[int, int, float]]   # (i, j, G_ij)
    cell: CellThermal

    @property
    def exposure(self) -> np.ndarray:
        """Exposed share of each cell's surface, 1 for a free cell."""
        return self.g_amb * self.cell.r_ambient_k_w

    def conductance_matrix(self) -> np.ndarray:
        """Matrix K with K T = Q + G_amb T_amb + G_base T_plate at steady state."""
        k = np.diag(self.g_amb + self.cell.g_base_w_k)
        for i, j, g in self.g_pairs:
            k[i, i] += g
            k[j, j] += g
            k[i, j] -= g
            k[j, i] -= g
        return k


def network_from_layout(layout: dict, cell: CellThermal) -> Network:
    """Thermal network of a bms-sils/layout/1 layout (cell positions in mm).

    The can diameter is the layout body's cell_diameter_mm when present, else the parameter file's diameter.
    """
    cells = sorted(layout["cells"], key=lambda c: (c["k"], c["j"]))
    ids = [c["id"] for c in cells]
    body = layout.get("plugin") if isinstance(layout.get("plugin"), dict) else {}
    d_mm = body.get("cell_diameter_mm")
    d = d_mm / 1000.0 if isinstance(d_mm, (int, float)) and d_mm > 0 else cell.diameter_m
    a_side, a_end = side_end_shares(d, cell.length_m)
    hidden = np.zeros(len(cells))
    pairs: list[tuple[int, int, float]] = []
    for a in range(len(cells)):
        for b in range(a + 1, len(cells)):
            w = math.hypot(cells[a]["x_mm"] - cells[b]["x_mm"], cells[a]["y_mm"] - cells[b]["y_mm"]) / 1000.0
            gap = w - d
            if gap <= 0:
                raise ValueError(f"cells {ids[a]} and {ids[b]} touch or overlap")
            if gap < d:
                pairs.append((a, b, pair_conductance(w, d, cell.length_m, cell.gap_k_w_mk)))
                h = hidden_angle(w, d)
                hidden[a] += h
                hidden[b] += h
    exposed_side = np.clip(1.0 - hidden / (2 * math.pi), 0.0, 1.0)
    g_amb = (a_side * exposed_side + a_end) / cell.r_ambient_k_w
    return Network(ids=ids, g_amb=g_amb, g_pairs=pairs, cell=cell)


def steady_state(net: Network, q_w: Sequence[float], t_amb_c: float, t_plate_c: float | None = None) -> np.ndarray:
    """Cell temperatures [degC] at steady state for constant heat q_w [W] per cell."""
    q = np.asarray(q_w, dtype=float)
    plate = t_amb_c if t_plate_c is None else t_plate_c
    rhs = q + net.g_amb * t_amb_c + net.cell.g_base_w_k * plate
    return np.linalg.solve(net.conductance_matrix(), rhs)


def simulate(net: Network, t_s: Sequence[float], q_w: np.ndarray, t_amb_c: float, t0_c: Sequence[float] | float,
             t_plate_c: float | None = None) -> np.ndarray:
    """Transient cell temperatures, shape (len(t_s), n).

    q_w has shape (len(t_s), n) (or (len(t_s),) for one cell): the heat of each step, held from t_s[k] to t_s[k+1].
    Exact for piecewise-constant heat: x[k+1] = T_inf + expm(-A dt) (x[k] - T_inf) with A = K / C, solved through
    the eigen-decomposition of the symmetric matrix K.
    """
    t = np.asarray(t_s, dtype=float)
    q = np.asarray(q_w, dtype=float)
    if q.ndim == 1:
        q = q[:, None]
    n = len(net.ids)
    kmat = net.conductance_matrix()
    c = net.cell.heat_capacity_j_k
    lam, vec = np.linalg.eigh(kmat / c)
    plate = t_amb_c if t_plate_c is None else t_plate_c
    bias = net.g_amb * t_amb_c + net.cell.g_base_w_k * plate
    x = np.empty((len(t), n))
    x[0] = np.broadcast_to(np.asarray(t0_c, dtype=float), (n,))
    kinv = np.linalg.inv(kmat)
    for step in range(len(t) - 1):
        dt = t[step + 1] - t[step]
        t_inf = kinv @ (q[step] + bias)
        decay = vec @ np.diag(np.exp(-lam * dt)) @ vec.T
        x[step + 1] = t_inf + decay @ (x[step] - t_inf)
    return x


def single_cell(heat_capacity_j_k: float, r_ambient_k_w: float) -> Network:
    """Network of one cell alone (identification and single-cell checks)."""
    cell = CellThermal(heat_capacity_j_k=heat_capacity_j_k, r_ambient_k_w=r_ambient_k_w, length_m=0.07,
                       diameter_m=0.021, gap_k_w_mk=0.0)
    return Network(ids=["cell"], g_amb=np.array([1.0 / r_ambient_k_w]), g_pairs=[], cell=cell)


def simulate_single(t_s: np.ndarray, q_w: np.ndarray, t_amb_c: float, t0_c: float, heat_capacity_j_k: float,
                    r_ambient_k_w: float) -> np.ndarray:
    """Fast path of simulate() for one cell: T[k+1] = Ta + (T[k]-Ta) e^(-dt/tau) + Q[k] R (1 - e^(-dt/tau))."""
    tau = heat_capacity_j_k * r_ambient_k_w
    dt = np.diff(t_s)
    a = np.exp(-dt / tau)
    out = np.empty(len(t_s))
    out[0] = t0_c
    for k in range(len(dt)):
        out[k + 1] = t_amb_c + (out[k] - t_amb_c) * a[k] + q_w[k] * r_ambient_k_w * (1 - a[k])
    return out
