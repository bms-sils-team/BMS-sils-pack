"""Check layout files (bms-sils/layout/1) without a browser.

The same rules as the editor's layout_core.js: the header rules of layouts/README.md, the geometry of the body the
editor writes into `plugin`, and the byte rules (UTF-8 without BOM, LF only, canonical form). It prints the SHA-256 of
every file, which is the layout's identity.

The platform's layout validator at the tag of platform.lock is authoritative; this script is the editor's own check
until that validator runs (step S3), and the tests compare the two once it exists.

Standard library only. Usage, from the pack clone root:

    py -3.12 -P tools/layout_editor/check_layout.py layouts/3s4p_default.layout.json
    py -3.12 -P tools/layout_editor/check_layout.py --strict layouts/*.layout.json

Exit code: 0 = no errors (and with --strict no warnings either); 1 = a file has errors (or warnings with --strict);
2 = usage error or a file that cannot be read.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA = "bms-sils/layout/1"
UNITS = "mm"
NS_MIN, NS_MAX = 1, 16
NP_MIN, NP_MAX = 1, 8
SENSOR_KINDS = ("temperature", "voltage")

TOP_KEYS = ["schema", "ns", "np", "units", "cells", "sensors", "plugin"]
CELL_KEYS = ["k", "j", "id", "x_mm", "y_mm", "rotation_deg"]
SENSOR_KEYS = ["id", "kind", "at"]
POS_KEYS = ["x_mm", "y_mm"]
BODY_KEYS = ["cell_diameter_mm", "spacing_mm", "housing"]
HOUSING_KEYS = ["shape", "width_mm", "height_mm"]

EPS = 1e-9
GAP_TOL = 0.01  # positions are rounded to 0.01 mm


@dataclass
class Issue:
    code: str
    msg: str
    ref: str | None = None


@dataclass
class Result:
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)


# --------------------------------------------------------------------------------------------------------------------
# value helpers (JSON numbers: an integral float such as 3.0 counts as an integer, as in JavaScript)


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def is_int(v: Any) -> bool:
    return is_num(v) and float(v).is_integer()


def is_obj(v: Any) -> bool:
    return isinstance(v, dict)


def r2(v: float) -> float:
    """Rounding for messages only (JavaScript Math.round(v * 100) / 100)."""
    return math.floor(v * 100 + 0.5) / 100


def body_of(layout: dict) -> dict:
    p = layout.get("plugin") if is_obj(layout.get("plugin")) else {}
    h = p.get("housing") if is_obj(p.get("housing")) else {}

    def pos(v: Any, allow_zero: bool = False) -> float | None:
        if not is_num(v):
            return None
        return float(v) if (v >= 0 if allow_zero else v > 0) else None

    return {
        "diameter": pos(p.get("cell_diameter_mm")),
        "spacing": pos(p.get("spacing_mm"), allow_zero=True),
        "width": pos(h.get("width_mm")),
        "height": pos(h.get("height_mm")),
    }


# --------------------------------------------------------------------------------------------------------------------
# validation


def validate(layout: Any) -> Result:
    res = Result()
    err, warn = res.errors, res.warnings
    if not is_obj(layout):
        err.append(Issue("E_JSON", "The file is not a JSON object."))
        return res

    if layout.get("schema") != SCHEMA:
        err.append(Issue("E_SCHEMA", f'schema must be "{SCHEMA}".'))
    ns, np_ = layout.get("ns"), layout.get("np")
    ns_ok = is_int(ns) and NS_MIN <= ns <= NS_MAX
    np_ok = is_int(np_) and NP_MIN <= np_ <= NP_MAX
    if not ns_ok:
        err.append(Issue("E_NS", f"ns must be an integer from {NS_MIN} to {NS_MAX}."))
    if not np_ok:
        err.append(Issue("E_NP", f"np must be an integer from {NP_MIN} to {NP_MAX}."))
    if layout.get("units") != UNITS:
        err.append(Issue("E_UNITS", f'units must be "{UNITS}".'))
    if not is_obj(layout.get("plugin")):
        err.append(Issue("E_PLUGIN", "plugin must be an object (the body the pack plugin reads)."))
    for key in layout:
        if key not in TOP_KEYS:
            err.append(Issue("E_TOPLEVEL_KEY", f'Unknown top-level field "{key}": the layout/1 schema refuses it; '
                                               "what the plugin needs goes into plugin."))

    cell_ids: set[str] = set()
    good_cells: list[dict] = []
    cells = layout.get("cells")
    if not isinstance(cells, list):
        err.append(Issue("E_CELLS_TYPE", "cells must be a list."))
    else:
        seen: set[tuple[int, int]] = set()
        for idx, c in enumerate(cells):
            where = f"cells[{idx}]"
            if not is_obj(c):
                err.append(Issue("E_CELL_FIELD", f"{where} is not an object.", where))
                continue
            ok = True
            for key in c:
                if key not in CELL_KEYS:
                    err.append(Issue("E_CELL_KEY", f'{where}: unknown field "{key}"; the layout/1 schema refuses it.', where))
            k, j, cid = c.get("k"), c.get("j"), c.get("id")
            if not (is_int(k) and is_int(j)):
                err.append(Issue("E_CELL_FIELD", f"{where}: k and j must be integers.", where))
                ok = False
            if not isinstance(cid, str) or cid == "":
                err.append(Issue("E_CELL_FIELD", f"{where}: id must be a non-empty string.", where))
                ok = False
            if not (is_num(c.get("x_mm")) and is_num(c.get("y_mm"))):
                err.append(Issue("E_CELL_FIELD", f"{where}: x_mm and y_mm must be numbers.", where))
                ok = False
            if "rotation_deg" in c and not is_num(c.get("rotation_deg")):
                err.append(Issue("E_CELL_FIELD", f"{where}: rotation_deg must be a number when present.", where))
                ok = False
            if is_int(k) and is_int(j):
                if ns_ok and np_ok and not (1 <= k <= ns and 1 <= j <= np_):
                    err.append(Issue("E_CELL_RANGE", f"{where}: (k, j) = ({int(k)}, {int(j)}) lies outside 1..ns x 1..np.", where))
                    ok = False
                key = (int(k), int(j))
                if key in seen:
                    err.append(Issue("E_CELL_DUP", f"(k, j) = ({key[0]}, {key[1]}) appears more than once.", where))
                    ok = False
                seen.add(key)
            if isinstance(cid, str) and cid != "":
                if cid in cell_ids:
                    err.append(Issue("E_CELL_ID_DUP", f'Cell id "{cid}" is used more than once.', where))
                cell_ids.add(cid)
            if ok:
                good_cells.append(c)
        if ns_ok and np_ok:
            for kk in range(1, int(ns) + 1):
                for jj in range(1, int(np_) + 1):
                    if (kk, jj) not in seen:
                        err.append(Issue("E_CELL_MISSING", f"Cell (k, j) = ({kk}, {jj}) is not placed.", f"{kk},{jj}"))

    body = body_of(layout)
    sensors = layout.get("sensors")
    if not isinstance(sensors, list):
        err.append(Issue("E_SENSORS_TYPE", "sensors must be a list (it may be empty)."))
    else:
        sensor_ids: set[str] = set()
        for idx, s in enumerate(sensors):
            where = f"sensors[{idx}]"
            if not is_obj(s):
                err.append(Issue("E_SENSOR_FIELD", f"{where} is not an object.", where))
                continue
            for key in s:
                if key not in SENSOR_KEYS:
                    err.append(Issue("E_SENSOR_KEY", f'{where}: unknown field "{key}"; the layout/1 schema refuses it.',
                                     where))
            if is_obj(s.get("at")):
                for key in s["at"]:
                    if key not in POS_KEYS:
                        err.append(Issue("E_SENSOR_KEY", f'{where}: unknown field "{key}" in the position; the layout/1 '
                                                         "schema refuses it.", where))
            sid = s.get("id")
            if not isinstance(sid, str) or sid == "":
                err.append(Issue("E_SENSOR_FIELD", f"{where}: id must be a non-empty string.", where))
            else:
                if sid in sensor_ids:
                    err.append(Issue("E_SENSOR_ID_DUP", f'Sensor id "{sid}" is used more than once.', where))
                sensor_ids.add(sid)
                if sid in cell_ids:
                    warn.append(Issue("W_ID_SHARED", f'Sensor id "{sid}" equals a cell id.', where))
            if s.get("kind") not in SENSOR_KINDS:
                err.append(Issue("E_SENSOR_KIND", f'{where}: kind must be "temperature" or "voltage".', where))
            at = s.get("at")
            if isinstance(at, str):
                if at not in cell_ids:
                    err.append(Issue("E_SENSOR_AT", f'{where}: at = "{at}" names no cell.', where))
            elif is_obj(at):
                if not (is_num(at.get("x_mm")) and is_num(at.get("y_mm"))):
                    err.append(Issue("E_SENSOR_AT", f"{where}: a position needs numeric x_mm and y_mm.", where))
                elif body["width"] is not None and body["height"] is not None and (
                    at["x_mm"] < -EPS or at["y_mm"] < -EPS
                    or at["x_mm"] > body["width"] + EPS or at["y_mm"] > body["height"] + EPS
                ):
                    warn.append(Issue("W_SENSOR_OUTSIDE", f"{where}: the position lies outside the housing.", where))
            else:
                err.append(Issue("E_SENSOR_AT", f"{where}: at must be a cell id or {{x_mm, y_mm}}.", where))

    if None in (body["diameter"], body["width"], body["height"], body["spacing"]):
        warn.append(Issue("W_BODY", "plugin has no cell_diameter_mm, spacing_mm or housing size; geometry is not checked."))
    else:
        d, w, h, sp = body["diameter"], body["width"], body["height"], body["spacing"]
        r = d / 2
        for c in good_cells:
            x, y = c["x_mm"], c["y_mm"]
            if x - r < -EPS or y - r < -EPS or x + r > w + EPS or y + r > h + EPS:
                err.append(Issue("E_OUTSIDE", f'Cell "{c["id"]}" (k {c["k"]}, j {c["j"]}) does not lie fully inside the housing.',
                                 f'{int(c["k"])},{int(c["j"])}'))
        for a in range(len(good_cells)):
            for b in range(a + 1, len(good_cells)):
                p, q = good_cells[a], good_cells[b]
                gap = math.hypot(p["x_mm"] - q["x_mm"], p["y_mm"] - q["y_mm"]) - d
                ref = f'{int(p["k"])},{int(p["j"])}'
                if gap < -EPS:
                    err.append(Issue("E_OVERLAP", f'Cells "{p["id"]}" and "{q["id"]}" overlap (gap {r2(gap)} mm).', ref))
                elif gap < sp - GAP_TOL:
                    warn.append(Issue("W_GAP", f'Gap between "{p["id"]}" and "{q["id"]}" is {r2(gap)} mm, below spacing_mm {sp} mm.', ref))
    return res


def drop_unknown_fields(layout: Any) -> list[str]:
    """Removes every field the layout/1 schema does not name (top level, cell, sensor, sensor position); fields inside
    plugin stay. Same as dropUnknownFields of layout_core.js. Returns the dropped fields; changes the layout in place."""
    dropped: list[str] = []
    if not is_obj(layout):
        return dropped

    def strip(obj: dict, keys: list[str], where: str) -> None:
        for key in list(obj):
            if key not in keys:
                dropped.append(where + key)
                del obj[key]

    strip(layout, TOP_KEYS, "")
    if isinstance(layout.get("cells"), list):
        for i, c in enumerate(layout["cells"]):
            if is_obj(c):
                strip(c, CELL_KEYS, f"cells[{i}].")
    if isinstance(layout.get("sensors"), list):
        for i, s in enumerate(layout["sensors"]):
            if is_obj(s):
                strip(s, SENSOR_KEYS, f"sensors[{i}].")
                if is_obj(s.get("at")):
                    strip(s["at"], POS_KEYS, f"sensors[{i}].at.")
    return dropped


# --------------------------------------------------------------------------------------------------------------------
# canonical bytes (must equal JSON.stringify(canonicalObject(layout), null, 2) + "\n" of layout_core.js)


def _ordered(obj: dict, keys: list[str]) -> dict:
    out = {k: obj[k] for k in keys if k in obj}
    out.update({k: v for k, v in obj.items() if k not in keys})
    return out


def _js_numbers(v: Any) -> Any:
    """JavaScript prints 12.0 as 12 and has no -0 in JSON; Python would print 12.0."""
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, float):
        if v.is_integer():
            return int(v)
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, list):
        return [_js_numbers(x) for x in v]
    if isinstance(v, dict):
        return {k: _js_numbers(x) for k, x in v.items()}
    return v


def canonical_object(layout: dict) -> dict:
    top = _ordered(layout, TOP_KEYS)

    def cell_key(c: Any) -> tuple[float, float]:
        if not is_obj(c):
            return (math.inf, math.inf)
        k, j = c.get("k"), c.get("j")
        return (k if is_int(k) else math.inf, j if is_int(j) else math.inf)

    if isinstance(top.get("cells"), list):
        top["cells"] = [(_ordered(c, CELL_KEYS) if is_obj(c) else c) for c in sorted(top["cells"], key=cell_key)]
    if isinstance(top.get("sensors"), list):
        sensors = []
        # JavaScript's sort compares String(id) by UTF-16 code units; for ids in the Basic Multilingual Plane this is
        # the same order as Python's code-point comparison.
        for s in sorted(top["sensors"], key=lambda s: _js_string(s.get("id", _MISSING)) if is_obj(s) else "undefined"):
            if is_obj(s):
                s = _ordered(s, SENSOR_KEYS)
                if is_obj(s.get("at")):
                    s["at"] = _ordered(s["at"], POS_KEYS)
            sensors.append(s)
        top["sensors"] = sensors
    if is_obj(top.get("plugin")):
        top["plugin"] = _ordered(top["plugin"], BODY_KEYS)
        if is_obj(top["plugin"].get("housing")):
            top["plugin"]["housing"] = _ordered(top["plugin"]["housing"], HOUSING_KEYS)
    return top


_MISSING = object()


def _js_string(v: Any) -> str:
    """String(v) of JavaScript for the JSON values an id can hold."""
    if v is _MISSING:
        return "undefined"
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return v
    if isinstance(v, (list, dict)):
        return "[object Object]" if isinstance(v, dict) else ",".join(_js_string(x) for x in v)
    return json.dumps(_js_numbers(v))


def serialize(layout: dict) -> str:
    return json.dumps(_js_numbers(canonical_object(layout)), indent=2, ensure_ascii=False) + "\n"


# --------------------------------------------------------------------------------------------------------------------
# bytes


def _reject_constant(name: str) -> Any:
    raise ValueError(f"{name} is not valid JSON")


def check_bytes(data: bytes) -> tuple[Any, Result]:
    res = Result()
    if data.startswith(b"\xef\xbb\xbf"):
        res.errors.append(Issue("E_BYTES_BOM", "The file starts with a byte-order mark; save it as UTF-8 without BOM."))
        data = data[3:]
    if b"\r" in data:
        res.errors.append(Issue("E_BYTES_CR", "The file contains CR characters; layout files use LF line endings only."))
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as e:
        res.errors.append(Issue("E_JSON", f"Not UTF-8: {e}"))
        return None, res
    try:
        layout = json.loads(text, parse_constant=_reject_constant)
    except ValueError as e:
        res.errors.append(Issue("E_JSON", f"Not valid JSON: {e}"))
        return None, res
    v = validate(layout)
    res.errors.extend(v.errors)
    res.warnings.extend(v.warnings)
    if is_obj(layout) and serialize(layout) != text:
        res.warnings.append(Issue("W_NOT_CANONICAL",
                                  "The bytes are not in canonical form: saving it in the editor changes its SHA-256."))
    if re.search(r"[A-Za-z]:\\|/home/|/Users/|\\\\", text):
        res.warnings.append(Issue("W_ABS_PATH", "The file seems to contain an absolute path; layout files must not."))
    if re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text):
        res.warnings.append(Issue("W_TIMESTAMP", "The file seems to contain a time stamp; layout files must not."))
    return layout, res


def check_file(path: Path) -> dict:
    data = path.read_bytes()
    _, res = check_bytes(data)
    return {
        "file": path.as_posix(),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "errors": [vars(i) for i in res.errors],
        "warnings": [vars(i) for i in res.warnings],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check bms-sils/layout/1 layout files.")
    ap.add_argument("files", nargs="+", help="layout files (wildcards are expanded)")
    ap.add_argument("--strict", action="store_true", help="fail on warnings as well")
    ap.add_argument("--json", action="store_true", help="print the results as JSON")
    args = ap.parse_args(argv)

    paths: list[Path] = []
    for pattern in args.files:
        hits = sorted(glob.glob(pattern)) or [pattern]
        paths.extend(Path(h) for h in hits)
    reports = []
    for p in paths:
        if not p.is_file():
            print(f"ERROR: no such file: {p}", file=sys.stderr)
            return 2
        reports.append(check_file(p))

    if args.json:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
    else:
        for r in reports:
            print(f"{r['file']}  sha256 {r['sha256']}  {r['bytes']} B")
            for i in r["errors"]:
                print(f"  ERROR   {i['code']:16s} {i['msg']}")
            for i in r["warnings"]:
                print(f"  warning {i['code']:16s} {i['msg']}")
            if not r["errors"] and not r["warnings"]:
                print("  ok")
    failed = any(r["errors"] for r in reports) or (args.strict and any(r["warnings"] for r in reports))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
