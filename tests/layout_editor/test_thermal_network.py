"""Tests of the thermal network file (<name>.thermal.json, schema bms-sils/thermal-network/draft).

From the pack clone root:

    py -3.12 -P -m unittest discover -s tests/layout_editor -v

What they cover:
- the two fixture files tests/layout_editor/fixtures/*.thermal.json are what the command writes for the fixture
  layouts (the platform takes them as its test vectors);
- every file validates against tools/layout_editor/thermal_network.schema.json (needs the Python package jsonschema;
  skipped with a message without it) and keeps the rules that the schema cannot state;
- the numbers of the platform's brief for the two fixtures, and a base plate case with the numbers of our own run;
- the command: exit codes, the same bytes on a second run, no file for a layout the network refuses;
- the reference: the steady state of thermal_model.py, and the steady state of the file's own numbers;
- with Node.js: layout_core.js (the editor's "Export thermal network...") gives the same bytes.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EDITOR = ROOT / "tools" / "layout_editor"
sys.path.insert(0, str(EDITOR))
sys.path.insert(0, str(ROOT / "plugins" / "m50t_pack" / "thermal_ref"))

import check_layout as cl  # noqa: E402
import export_thermal_network as ex  # noqa: E402
import thermal_model as tm  # noqa: E402

try:
    import jsonschema
except ImportError:  # pragma: no cover - depends on the PC
    jsonschema = None

FIX = HERE / "fixtures"
PAIRS = [(FIX / "3s4p_grid.layout.json", FIX / "3s4p_grid.thermal.json"),
         (FIX / "4s3p_staggered.layout.json", FIX / "4s3p_staggered.thermal.json")]
SCHEMA = json.loads((EDITOR / "thermal_network.schema.json").read_text(encoding="utf-8"))
NODE = shutil.which("node")
CORE_JS = EDITOR / "layout_core.js"


def export(layout_path: Path, **kw) -> bytes:
    data, errors = ex.build(layout_path.read_bytes(), layout_path.name, tm.PARAMS_FILE.read_bytes(), **kw)
    assert data is not None, errors
    return data


def variants() -> list[tuple[str, bytes]]:
    """Files of the fixture layouts with every option the tests use."""
    out = []
    for lay, _ in PAIRS:
        for kw in ({}, {"base_plate": True}, {"gap_k": 0.2}, {"gap_k": 0.05, "base_plate": True},
                   {"which": "prior"}):
            out.append((f"{lay.name} {kw}", export(lay, **kw)))
    return out


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-P", "-B", str(EDITOR / "export_thermal_network.py"), *args],
                          capture_output=True, text=True, encoding="utf-8")


def solve(doc: dict) -> np.ndarray:
    """Steady state from the file's numbers alone (what the platform computes): 1 W per cell, 25 degC."""
    ns, np_ = doc["ns"], doc["np"]
    n = ns * np_
    idx = lambda k, j: (k - 1) * np_ + (j - 1)  # noqa: E731
    g_amb = 1.0 / np.array(doc["r_ambient_k_per_w"], dtype=float).ravel()
    g_plate = 0.0 if doc["r_plate_k_per_w"] is None else 1.0 / doc["r_plate_k_per_w"]
    k = np.diag(g_amb + g_plate)
    for k1, j1, k2, j2, r in doc["paths"]:
        a, b, g = idx(k1, j1), idx(k2, j2), 1.0 / r
        k[a, a] += g
        k[b, b] += g
        k[a, b] -= g
        k[b, a] -= g
    rhs = np.ones(n) + g_amb * 25.0 + g_plate * 25.0
    return np.linalg.solve(k, rhs).reshape(ns, np_)


class FixtureFileTests(unittest.TestCase):
    def test_fixture_files_are_what_the_command_writes(self):
        for lay, net in PAIRS:
            with self.subTest(lay.name):
                self.assertEqual(export(lay), net.read_bytes(),
                                 "rerun tools/layout_editor/export_thermal_network.py on the fixture layout")

    def test_fixture_files_name_their_layout_and_parameters(self):
        params_sha = hashlib.sha256(tm.PARAMS_FILE.read_bytes()).hexdigest()
        for lay, net in PAIRS:
            with self.subTest(lay.name):
                doc = json.loads(net.read_bytes())
                self.assertEqual(doc["layout"], {"file": lay.name, "sha256": hashlib.sha256(lay.read_bytes()).hexdigest()})
                self.assertEqual(doc["parameters"], {"file": "m50t_thermal.json", "sha256": params_sha,
                                                     "active": tm.active_block(tm.load_params())})


@unittest.skipUnless(jsonschema, "Python package jsonschema not installed: schema checks skipped")
class SchemaTests(unittest.TestCase):
    def test_schema_is_valid(self):
        jsonschema.Draft202012Validator.check_schema(SCHEMA)

    def test_every_file_validates(self):
        v = jsonschema.Draft202012Validator(SCHEMA)
        for name, data in variants():
            with self.subTest(name):
                errors = [e.message for e in v.iter_errors(json.loads(data))]
                self.assertEqual(errors, [])

    def test_schema_refuses_an_extra_field(self):
        doc = json.loads(PAIRS[0][1].read_bytes())
        doc["heat_w"] = 1.0
        self.assertFalse(jsonschema.Draft202012Validator(SCHEMA).is_valid(doc))


class RuleTests(unittest.TestCase):
    """Rules of the brief (section 4.1) that the schema cannot state."""

    KEYS = ["schema", "ns", "np", "layout", "parameters", "options", "thermal_mass_j_per_k", "r_ambient_k_per_w",
            "paths", "r_plate_k_per_w", "sensors", "reference", "assumptions"]

    def test_rules(self):
        for name, data in variants():
            with self.subTest(name):
                doc = json.loads(data)
                ns, np_ = doc["ns"], doc["np"]
                self.assertEqual(list(doc), self.KEYS)
                self.assertEqual(list(doc["options"]), ["cell_diameter_mm", "cell_height_mm",
                                                        "gap_medium_k_w_per_m_k", "base_plate"])
                for rows in (doc["r_ambient_k_per_w"], doc["reference"]["temp_cell_c"]):
                    self.assertEqual(len(rows), ns)
                    self.assertTrue(all(len(r) == np_ for r in rows))
                keys = [tuple(p[:4]) for p in doc["paths"]]
                self.assertEqual(keys, sorted(keys))
                self.assertEqual(len(set(keys)), len(keys))
                for k1, j1, k2, j2 in keys:
                    self.assertTrue(1 <= k1 <= ns and 1 <= k2 <= ns and 1 <= j1 <= np_ and 1 <= j2 <= np_)
                    self.assertLess((k1, j1), (k2, j2))
                self.assertEqual(doc["options"]["base_plate"], doc["r_plate_k_per_w"] is not None)

    def test_numbers_have_nine_significant_digits(self):
        def walk(v):
            if isinstance(v, float):
                self.assertEqual(v, tm.round9(v))
            elif isinstance(v, list):
                for x in v:
                    walk(x)
            elif isinstance(v, dict):
                for x in v.values():
                    walk(x)

        for name, data in variants():
            with self.subTest(name):
                walk(json.loads(data))

    def test_bytes(self):
        for name, data in variants():
            with self.subTest(name):
                self.assertFalse(data.startswith(b"\xef\xbb\xbf"))
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"}\n"))
                doc = json.loads(data)
                self.assertEqual(data, (json.dumps(tm._js_number_tree(doc), indent=2, ensure_ascii=False) + "\n").encode())
                text = data.decode("utf-8")
                self.assertNotRegex(text, r"[A-Za-z]:\\\\|/home/|/Users/")
                self.assertNotRegex(text, r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
                self.assertNotRegex(doc["layout"]["file"], r"[/\\:]")

    def test_sensors_in_id_order_with_their_cell(self):
        doc = json.loads(PAIRS[0][1].read_bytes())
        self.assertEqual(doc["sensors"], [{"id": "t1", "kind": "temperature", "cell": [2, 2]},
                                          {"id": "v1", "kind": "voltage", "cell": None}])


class BriefNumberTests(unittest.TestCase):
    """Section 4.4 of the platform's brief (thermal_model.py of 78aebf1, priors, gap 0.026, no plate)."""

    def test_3s4p_grid(self):
        doc = json.loads(PAIRS[0][1].read_bytes())
        self.assertEqual(doc["thermal_mass_j_per_k"], 67.1472)
        self.assertEqual(doc["r_ambient_k_per_w"], [[8.4250997, 10.8373142, 10.8373142, 8.4250997],
                                                    [10.8373142, 16.9352547, 16.9352547, 10.8373142],
                                                    [8.4250997, 10.8373142, 10.8373142, 8.4250997]])
        p = doc["paths"]
        self.assertEqual(len(p), 29)
        self.assertEqual(sum(1 for x in p if x[4] == 74.1210184), 17)
        self.assertEqual(sum(1 for x in p if x[4] == 173.368192), 12)
        self.assertEqual(self.split(p), (9, 20, 0))
        self.assertEqual(p[:3], [[1, 1, 1, 2, 74.1210184], [1, 1, 2, 1, 74.1210184], [1, 1, 2, 2, 173.368192]])
        self.assertEqual(p[-1], [3, 3, 3, 4, 74.1210184])
        self.assertEqual(doc["reference"]["temp_cell_c"], [[34.0716489, 36.0712619, 36.0712619, 34.0716489],
                                                           [35.7913191, 38.6767084, 38.6767084, 35.7913191],
                                                           [34.0716489, 36.0712619, 36.0712619, 34.0716489]])
        self.assertIsNone(doc["r_plate_k_per_w"])

    def test_4s3p_staggered(self):
        doc = json.loads(PAIRS[1][1].read_bytes())
        self.assertEqual(doc["r_ambient_k_per_w"], [[8.34089942, 12.7048768, 10.0701408],
                                                    [17.772918, 28.0333197, 10.2608179],
                                                    [10.2608179, 28.0333197, 17.772918],
                                                    [10.0701408, 12.7048768, 8.34089942]])
        p = doc["paths"]
        self.assertEqual(len(p), 38)
        self.assertEqual(self.split(p), (8, 24, 6))
        self.assertEqual(p[:4], [[1, 1, 1, 2, 64.3119369], [1, 1, 2, 1, 64.3738934], [1, 1, 2, 2, 212.308656],
                                 [1, 1, 3, 1, 212.28315]])
        self.assertEqual(p[-1], [4, 2, 4, 3, 64.3119369])
        self.assertEqual(doc["reference"]["temp_cell_c"], [[34.8451869, 38.1537155, 36.5975106],
                                                           [40.2672852, 42.3139781, 36.8615777],
                                                           [36.8615777, 42.3139781, 40.2672852],
                                                           [36.5975106, 38.1537155, 34.8451869]])

    def test_base_plate(self):
        """Our own run (2026-11-20, priors): the plate path 1 / 0.139 W/K to a plate at 25 degC."""
        want = {
            "3s4p_grid": [[28.9415912, 29.3427056, 29.3427056, 28.9415912],
                          [29.313692, 29.8584465, 29.8584465, 29.313692],
                          [28.9415912, 29.3427056, 29.3427056, 28.9415912]],
            "4s3p_staggered": [[28.9908361, 29.6149299, 29.3120557], [29.9855168, 30.3369125, 29.3509048],
                               [29.3509048, 30.3369125, 29.9855168], [29.3120557, 29.6149299, 28.9908361]],
        }
        for lay, net in PAIRS:
            with self.subTest(lay.name):
                doc = json.loads(export(lay, base_plate=True))
                plain = json.loads(net.read_bytes())
                self.assertEqual(doc["r_plate_k_per_w"], 7.1942446)
                self.assertTrue(doc["options"]["base_plate"])
                self.assertEqual(doc["paths"], plain["paths"])
                self.assertEqual(doc["r_ambient_k_per_w"], plain["r_ambient_k_per_w"])
                self.assertEqual(doc["reference"]["temp_cell_c"], want[lay.name.split(".")[0]])

    @staticmethod
    def split(paths) -> tuple[int, int, int]:
        inside = sum(1 for p in paths if p[0] == p[2])
        neighbour = sum(1 for p in paths if p[2] - p[0] == 1)
        return inside, neighbour, len(paths) - inside - neighbour


class ReferenceTests(unittest.TestCase):
    def test_reference_is_the_steady_state_of_thermal_model(self):
        """temp_cell_c is thermal_model.steady_state rounded to nine significant digits (so equal to it within 1e-9
        K after the same rounding, and within 5e-8 K before it)."""
        params = tm.load_params()
        for lay, _ in PAIRS:
            for base in (False, True):
                with self.subTest(f"{lay.name} plate={base}"):
                    doc = json.loads(export(lay, base_plate=base))
                    layout = json.loads(lay.read_bytes())
                    net = tm.network_from_layout(layout, tm.cell_thermal(params, "auto", base_plate=base))
                    t = tm.steady_state(net, np.ones(len(net.ids)), 25.0, 25.0)
                    got = np.array(doc["reference"]["temp_cell_c"]).ravel()
                    np.testing.assert_allclose(got, [tm.round9(x) for x in t], rtol=0, atol=1e-9)
                    np.testing.assert_allclose(got, t, rtol=0, atol=5e-8)

    def test_file_numbers_reproduce_the_reference(self):
        """The platform solves the system from the file's numbers and accepts up to 1e-6 K."""
        for name, data in variants():
            with self.subTest(name):
                doc = json.loads(data)
                np.testing.assert_allclose(solve(doc), doc["reference"]["temp_cell_c"], rtol=0, atol=1e-6)

    def test_heat_balance(self):
        for name, data in variants():
            with self.subTest(name):
                doc = json.loads(data)
                t = np.array(doc["reference"]["temp_cell_c"]).ravel()
                out = np.sum((t - 25.0) / np.array(doc["r_ambient_k_per_w"]).ravel())
                if doc["r_plate_k_per_w"] is not None:
                    out += np.sum((t - 25.0) / doc["r_plate_k_per_w"])
                self.assertAlmostEqual(float(out), doc["ns"] * doc["np"], delta=1e-5)


class CommandTests(unittest.TestCase):
    def test_two_runs_give_the_fixture_bytes(self):
        lay, net = PAIRS[0]
        want = hashlib.sha256(net.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("a.thermal.json", "b.thermal.json"):
                out = Path(tmp) / name
                p = run_cli(str(lay), "--out", str(out))
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn(want, p.stdout)
                self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(), want)

    def test_default_output_lies_next_to_the_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            lay = Path(tmp) / "x.layout.json"
            lay.write_bytes(PAIRS[1][0].read_bytes())
            p = run_cli(str(lay))
            self.assertEqual(p.returncode, 0, p.stderr)
            out = Path(tmp) / "x.thermal.json"
            self.assertTrue(out.is_file())
            self.assertEqual(json.loads(out.read_bytes())["layout"]["file"], "x.layout.json")

    def test_layout_with_errors_gives_exit_1_and_no_file(self):
        L = json.loads(PAIRS[0][0].read_bytes())
        L["cells"][1]["x_mm"] = L["cells"][0]["x_mm"] + 10  # overlap
        self.no_file(L, "E_OVERLAP")

    def test_touching_cells_give_exit_1_and_name_both_cells(self):
        """Without a body the checker does not check the geometry; the network refuses cans that touch."""
        L = json.loads(PAIRS[0][0].read_bytes())
        L["plugin"] = {}
        L["cells"][1]["x_mm"] = L["cells"][0]["x_mm"] + 20.0
        self.assertEqual(cl.validate(L).errors, [])
        self.no_file(L, "cells c1_1 and c1_2 touch or overlap")

    def no_file(self, layout: dict, needle: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lay = Path(tmp) / "bad.layout.json"
            lay.write_bytes(cl.serialize(layout).encode("utf-8"))
            p = run_cli(str(lay))
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn(needle, p.stderr)
            self.assertEqual(sorted(x.name for x in Path(tmp).iterdir()), ["bad.layout.json"])

    def test_missing_file_gives_exit_2(self):
        self.assertEqual(run_cli("no_such.layout.json").returncode, 2)

    def test_identified_without_block_gives_exit_2(self):
        self.assertEqual(run_cli(str(PAIRS[0][0]), "--which", "identified", "--out", "x").returncode, 2)

    def test_network_name(self):
        self.assertEqual(ex.network_name("a.layout.json"), "a.thermal.json")
        self.assertEqual(ex.network_name("b.json"), "b.thermal.json")


class ParameterHashTests(unittest.TestCase):
    def test_editor_constant_is_the_parameter_file_hash(self):
        self.assertEqual(tm.params_bytes(tm.load_params()), tm.PARAMS_FILE.read_bytes())
        self.assertEqual(tm.editor_constants(tm.load_params())["paramsSha256"],
                         hashlib.sha256(tm.PARAMS_FILE.read_bytes()).hexdigest())


@unittest.skipUnless(NODE, "Node.js not installed: JavaScript cross-checks skipped")
class JavaScriptCrossCheck(unittest.TestCase):
    """The editor's export (layout_core.js) writes the same bytes as the command."""

    SCRIPT = r"""
const C = require(process.argv[1]);
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(cases.map(x => {
  const r = C.thermalNetworkDocument(x.layout, x.opts);
  return r.error ? {error: r.error} : {text: C.thermalNetworkText(r.doc)};
})));
"""

    def test_same_bytes(self):
        cases, want = [], []
        for lay, _ in PAIRS:
            text = lay.read_text(encoding="utf-8")
            for kw in ({}, {"base_plate": True}, {"gap_k": 0.2}):
                opts = {"layoutFile": lay.name, "layoutSha256": hashlib.sha256(text.encode()).hexdigest(),
                        "basePlate": kw.get("base_plate", False), "kGap": kw.get("gap_k", 0.026)}
                cases.append({"layout": json.loads(text), "opts": opts})
                want.append(export(lay, **kw).decode("utf-8"))
        bad = json.loads(PAIRS[0][0].read_bytes())
        bad["plugin"] = {}
        bad["cells"][1]["x_mm"] = bad["cells"][0]["x_mm"] + 20.0
        cases.append({"layout": bad, "opts": {"layoutFile": "bad.layout.json", "layoutSha256": "0" * 64}})
        p = subprocess.run([NODE, "-e", self.SCRIPT, str(CORE_JS)], input=json.dumps(cases), capture_output=True,
                           text=True, encoding="utf-8", check=True)
        out = json.loads(p.stdout)
        for i, w in enumerate(want):
            with self.subTest(i):
                self.assertEqual(out[i].get("text"), w)
        self.assertIn("touch or overlap", out[-1]["error"])

    def test_round9_agrees(self):
        values = [math.pi * 10 ** e for e in range(-4, 15)] + [1 / 3, 2 / 3, 7.19424460431655, 0.1 + 0.2]
        p = subprocess.run([NODE, "-e", "const C=require(process.argv[1]);const v=JSON.parse(require('fs')"
                            ".readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(v.map(C.round9)));",
                            str(CORE_JS)], input=json.dumps(values), capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(p.stdout), [tm.round9(v) for v in values])


if __name__ == "__main__":
    unittest.main()
