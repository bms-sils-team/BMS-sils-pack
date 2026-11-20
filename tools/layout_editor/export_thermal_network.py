"""Write the thermal network file of a layout: layouts/<name>.thermal.json (schema bms-sils/thermal-network/draft).

The file holds the numbers of the thermal network that plugins/m50t_pack/thermal_ref/thermal_model.py builds for the
layout (heat capacity, resistance of every cell to ambient, one resistance per pair of joined cells, the base plate)
and the steady state for 1 W in every cell at 25 degC as a reference. It holds nothing of a run (no heat, no ambient,
no start temperature). The editor's "Export thermal network..." writes the same bytes for the same layout and options.

The numbers are an estimate for comparing layouts; no measured pack has checked them (docs/thermal_model.md).

Usage, from the pack clone root:

    py -3.12 -P tools/layout_editor/export_thermal_network.py layouts/3s4p_default.layout.json
    py -3.12 -P tools/layout_editor/export_thermal_network.py <layout.json> [--gap-k 0.026] [--base-plate]
        [--which auto|prior|identified] [--out <file>]

It checks the layout first with the rules of check_layout.py, writes <name>.thermal.json next to the layout (or to
--out) and prints the SHA-256 of the bytes it wrote.

Exit code: 0 = written; 1 = the layout has errors or the network refuses it (touching cans): no file is written;
2 = a file cannot be read (or a usage error).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "plugins" / "m50t_pack" / "thermal_ref"))

import check_layout as cl  # noqa: E402
import thermal_model as tm  # noqa: E402

LAYOUT_SUFFIX = ".layout.json"
NETWORK_SUFFIX = ".thermal.json"


def network_name(layout_name: str) -> str:
    """<name>.layout.json -> <name>.thermal.json (other names: the suffix .json is replaced)."""
    if layout_name.endswith(LAYOUT_SUFFIX):
        return layout_name[: -len(LAYOUT_SUFFIX)] + NETWORK_SUFFIX
    return (layout_name[:-5] if layout_name.endswith(".json") else layout_name) + NETWORK_SUFFIX


def build(layout_bytes: bytes, layout_name: str, params_bytes: bytes, *, gap_k: float | None = None,
          base_plate: bool = False, which: str = "auto") -> tuple[bytes | None, list[str]]:
    """(file bytes, []) or (None, error messages)."""
    layout, res = cl.check_bytes(layout_bytes)
    if res.errors:
        return None, [f"{i.code}: {i.msg}" for i in res.errors]
    params = json.loads(params_bytes.decode("utf-8"))
    try:
        cell = tm.cell_thermal(params, which, base_plate=base_plate, gap_k_w_mk=gap_k)
    except ValueError as e:
        return None, [str(e)]
    active = {"prior": "priors", "identified": "identified"}.get(which, tm.active_block(params))
    try:
        doc = tm.network_document(layout, cell, layout_file=layout_name,
                                  layout_sha256=hashlib.sha256(layout_bytes).hexdigest(),
                                  params_sha256=hashlib.sha256(params_bytes).hexdigest(), active=active)
    except ValueError as e:
        return None, [f"the thermal network refuses the layout: {e}"]
    return tm.network_document_bytes(doc), []


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write the thermal network file (<name>.thermal.json) of a layout.")
    ap.add_argument("layout", help="layout file (bms-sils/layout/1)")
    ap.add_argument("--gap-k", type=float, default=None,
                    help="thermal conductivity of the gap medium, W/(m K) (default: the parameter file's, 0.026)")
    ap.add_argument("--base-plate", action="store_true", help="every cell has the M50T base cooling path to a plate")
    ap.add_argument("--which", choices=("auto", "prior", "identified"), default="auto",
                    help="parameter block: auto = identified when its acceptance was met, else the priors")
    ap.add_argument("--out", default=None, help="output file (default: <name>.thermal.json next to the layout)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if args.gap_k is not None and not args.gap_k > 0:
        print("ERROR: --gap-k must be positive", file=sys.stderr)
        return 2

    layout_path = Path(args.layout)
    try:
        layout_bytes = layout_path.read_bytes()
        params_bytes = tm.PARAMS_FILE.read_bytes()
    except OSError as e:
        print(f"ERROR: cannot read {e.filename}: {e.strerror}", file=sys.stderr)
        return 2

    if args.which == "identified" and not json.loads(params_bytes.decode("utf-8")).get("identified"):
        print(f"ERROR: {tm.PARAMS_FILE.name} has no identified block; use --which auto or prior", file=sys.stderr)
        return 2
    data, errors = build(layout_bytes, layout_path.name, params_bytes, gap_k=args.gap_k,
                         base_plate=args.base_plate, which=args.which)
    if data is None:
        print(f"ERROR: {layout_path.as_posix()}: no thermal network file written", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    out = Path(args.out) if args.out else layout_path.with_name(network_name(layout_path.name))
    try:
        out.write_bytes(data)
    except OSError as e:
        print(f"ERROR: cannot write {out.as_posix()}: {e.strerror}", file=sys.stderr)
        return 2
    print(f"{out.as_posix()}  sha256 {hashlib.sha256(data).hexdigest()}  {len(data)} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
