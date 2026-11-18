"""Tests of the M50T thermal model (plugins/m50t_pack/thermal_ref, data/m50t_thermal.json, the editor's preview).

From the pack clone root (numpy and scipy, both in the platform's requirements.txt):

    py -3.12 -P -m unittest discover -s tests/thermal -v

What they cover:
- the parameter file: deterministic bytes, LF, no paths, every number tied to a listed source with a licence;
- the network: physics checks (no heat gives ambient, energy balance, symmetry, wider spacing runs cooler, a base
  plate cools, transient settles to the steady state);
- the identification: on synthetic records with known C and R_amb it recovers them, and a hold-out passes;
- with Node.js: the layout editor's preview (layout_core.js) uses the numbers of the parameter file and gives the
  same temperatures as thermal_model.py.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "plugins" / "m50t_pack" / "thermal_ref"
PARAMS = ROOT / "plugins" / "m50t_pack" / "data" / "m50t_thermal.json"
LAYOUTS = sorted((ROOT / "tests" / "layout_editor" / "fixtures").glob("*.layout.json"))
CORE_JS = ROOT / "tools" / "layout_editor" / "layout_core.js"
sys.path.insert(0, str(REF))

import identify_thermal as idt  # noqa: E402
import make_thermal_params as mtp  # noqa: E402
import thermal_model as tm  # noqa: E402

NODE = shutil.which("node")


def grid_layout(gap_mm: float, ns: int = 3, np_: int = 4, d_mm: float = 21.44) -> dict:
    cells = [{"k": k, "j": j, "id": f"c{k}_{j}", "x_mm": (j - 1) * (d_mm + gap_mm), "y_mm": (k - 1) * (d_mm + gap_mm)}
             for k in range(1, ns + 1) for j in range(1, np_ + 1)]
    return {"cells": cells, "plugin": {"cell_diameter_mm": d_mm}}


class ParameterFileTests(unittest.TestCase):
    def setUp(self):
        self.data = PARAMS.read_bytes()
        self.p = json.loads(self.data)

    def test_bytes_are_reproducible_and_clean(self):
        rebuilt = (json.dumps(mtp.build(self.p.get("identified")), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        self.assertEqual(rebuilt, self.data, "rerun make_thermal_params.py")
        self.assertNotIn(b"\r", self.data)
        text = self.data.decode("utf-8")
        self.assertNotRegex(text, r"[A-Za-z]:\\\\|/home/|/Users/")
        self.assertNotRegex(text, r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")

    def test_cell_is_the_m50t(self):
        self.assertEqual(self.p["cell"], "LG INR21700-M50T")

    def test_every_number_names_a_source_with_a_licence(self):
        sources = self.p["sources"]
        for key, s in sources.items():
            with self.subTest(key):
                self.assertTrue(s["licence"])
                self.assertTrue(s["citation"])
        cited = []

        def walk(node):
            if isinstance(node, dict):
                if "value" in node and isinstance(node["value"], (int, float)):
                    self.assertTrue("source" in node or "method" in node, node)
                    if "source" in node:
                        cited.append(node["source"])
                for v in node.values():
                    walk(v)

        for block in ("geometry", "jellyroll_conductivity_w_mk", "base_cooling", "priors"):
            walk(self.p[block])
        for c in cited:
            self.assertIn(c, sources)

    def test_data_used_for_values_is_cc_by(self):
        for key in ("piombo2024", "li2024", "marzook2022", "kirkaldy"):
            self.assertIn("CC BY 4.0", self.p["sources"][key]["licence"])

    def test_published_m50t_values(self):
        self.assertEqual(self.p["base_cooling"]["ccc_base_w_k"]["value"], 0.139)
        self.assertEqual(self.p["jellyroll_conductivity_w_mk"]["radial"]["value"], 1.17)
        self.assertEqual(self.p["jellyroll_conductivity_w_mk"]["axial"]["value"], 37.91)
        self.assertEqual(self.p["geometry"]["mass_kg"]["value"], 0.06925)
        self.assertIsNone(self.p["entropic_coefficient"]["value"])

    def test_priors_follow_their_methods(self):
        pr = self.p["priors"]
        g = self.p["geometry"]
        self.assertAlmostEqual(pr["heat_capacity_j_k"]["value"],
                               g["mass_kg"]["value"] * pr["specific_heat_j_kgk"]["value"], places=3)
        d, h = g["diameter_m"]["value"], g["height_m"]["value"]
        area = math.pi * d * h + 2 * math.pi * (d / 2) ** 2
        self.assertAlmostEqual(pr["r_ambient_k_w"]["value"], 1 / (30 * area), places=4)
        k_r = self.p["jellyroll_conductivity_w_mk"]["radial"]["value"]
        self.assertAlmostEqual(pr["r_core_surface_k_w"]["value"], 1 / (4 * math.pi * k_r * h), places=5)


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.cell = tm.cell_thermal(tm.load_params(), "prior")

    def test_no_heat_gives_ambient(self):
        net = tm.network_from_layout(grid_layout(2.0), self.cell)
        t = tm.steady_state(net, np.zeros(12), 31.5)
        np.testing.assert_allclose(t, 31.5, atol=1e-9)

    def test_matrix_is_symmetric_and_energy_balances(self):
        net = tm.network_from_layout(grid_layout(1.0), self.cell)
        k = net.conductance_matrix()
        np.testing.assert_allclose(k, k.T)
        q = np.linspace(0.2, 1.4, 12)
        t = tm.steady_state(net, q, 25.0)
        self.assertAlmostEqual(float(np.sum(net.g_amb * (t - 25.0))), float(q.sum()), places=9)

    def test_free_cell_is_fully_exposed(self):
        net = tm.network_from_layout(grid_layout(25.0), self.cell)
        np.testing.assert_allclose(net.exposure, 1.0)
        self.assertEqual(net.g_pairs, [])
        t = tm.steady_state(net, np.ones(12), 25.0)
        np.testing.assert_allclose(t, 25.0 + self.cell.r_ambient_k_w)

    def test_wider_spacing_runs_cooler(self):
        hottest = [tm.steady_state(tm.network_from_layout(grid_layout(g), self.cell), np.ones(12), 25.0).max()
                   for g in (0.5, 1, 2, 5, 10, 20)]
        self.assertTrue(all(a > b for a, b in zip(hottest, hottest[1:])), hottest)

    def test_inner_cells_run_hotter(self):
        net = tm.network_from_layout(grid_layout(2.0), self.cell)
        t = tm.steady_state(net, np.ones(12), 25.0)
        ids = net.ids
        self.assertGreater(t[ids.index("c2_2")], t[ids.index("c1_1")])

    def test_base_plate_cools(self):
        hot = tm.steady_state(tm.network_from_layout(grid_layout(2.0), self.cell), np.ones(12), 25.0)
        plate = tm.cell_thermal(tm.load_params(), "prior", base_plate=True)
        cool = tm.steady_state(tm.network_from_layout(grid_layout(2.0), plate), np.ones(12), 25.0)
        self.assertTrue(np.all(cool < hot))

    def test_touching_cells_are_refused(self):
        with self.assertRaises(ValueError):
            tm.network_from_layout(grid_layout(0.0), self.cell)

    def test_transient_settles_to_steady_state(self):
        net = tm.network_from_layout(grid_layout(2.0), self.cell)
        t = np.arange(0.0, 20000.0, 20.0)
        q = np.tile(np.linspace(0.5, 1.0, 12), (len(t), 1))
        x = tm.simulate(net, t, q, 25.0, 25.0)
        np.testing.assert_allclose(x[-1], tm.steady_state(net, q[0], 25.0), atol=1e-6)
        self.assertTrue(np.all(np.diff(x[:, 5]) >= -1e-12))

    def test_core_runs_above_surface_by_q_r_core(self):
        p = tm.load_params()
        t = tm.core_temperature([30.0, 40.0], [1.0, 0.0], p)
        np.testing.assert_allclose(t, [30.0 + p["priors"]["r_core_surface_k_w"]["value"], 40.0])

    def test_single_cell_paths_agree(self):
        t = np.arange(0.0, 3000.0, 5.0)
        q = np.where((t > 300) & (t < 1500), 0.8, 0.0)
        net = tm.single_cell(70.0, 8.0)
        a = tm.simulate(net, t, q, 25.0, 25.0)[:, 0]
        b = tm.simulate_single(t, q, 25.0, 25.0, 70.0, 8.0)
        np.testing.assert_allclose(a, b, atol=1e-9)


def synthetic_csv(path: Path, c_j_k: float, r_k_w: float, pulse_a: float, seed: int, t_amb: float = 25.0) -> None:
    """A GITT-like record: rests and discharge pulses, ideal OCV plus R0, surface temperature from the one-node model."""
    rng = np.random.default_rng(seed)
    r0 = 0.03
    cap_ah = 4.85
    seg = [(0.0, 3600)] + [(-pulse_a, 600), (0.0, 3600)] * 8
    i = np.concatenate([np.full(n, a) for a, n in seg])
    t = np.arange(len(i), dtype=float)
    q_ah = np.concatenate([[0.0], np.cumsum(i[:-1]) / 3600.0])
    ocv = 3.45 + 0.7 * (1.0 + q_ah / cap_ah) - 0.1 * (1.0 + q_ah / cap_ah) ** 2
    v = ocv + i * r0
    heat = i * i * r0
    temp = tm.simulate_single(t, heat, t_amb, t_amb, c_j_k, r_k_w) + rng.normal(0, 0.02, len(t))
    with path.open("w", encoding="utf-8", newline="") as fh:
        fh.write("Time (s),Voltage (V),Current (mA),Charge (mA.h),Temperature (degC)\n")
        for k in range(len(t)):
            fh.write(f"{t[k]:.0f},{v[k]:.6f},{i[k] * 1000:.3f},{q_ah[k] * 1000:.4f},{temp[k]:.4f}\n")


def ident_args(**kw) -> argparse.Namespace:
    base = dict(ambient=None, dt=2.0, rest_current=0.02, rest_min=600.0, ocv_table=None, capacity_ah=None, soc0=None)
    base.update(kw)
    return argparse.Namespace(**base)


class ActiveBlockTests(unittest.TestCase):
    def test_identified_values_only_when_accepted(self):
        p = tm.load_params()
        self.assertEqual(tm.active_block({**p, "identified": None}), "priors")
        ident = {"heat_capacity_j_k": {"value": 80.0}, "r_ambient_k_w": {"value": 9.0}, "acceptance_met": False}
        q = {**p, "identified": ident}
        self.assertEqual(tm.active_block(q), "priors")
        self.assertEqual(tm.cell_thermal(q, "auto").heat_capacity_j_k, p["priors"]["heat_capacity_j_k"]["value"])
        self.assertEqual(tm.cell_thermal(q, "identified").heat_capacity_j_k, 80.0)
        q["identified"] = {**ident, "acceptance_met": True}
        self.assertEqual(tm.active_block(q), "identified")
        self.assertEqual(tm.cell_thermal(q, "auto").r_ambient_k_w, 9.0)

    def test_editor_sync_rewrites_only_the_constants(self):
        p = tm.load_params()
        p["identified"] = {"heat_capacity_j_k": {"value": 71.7464}, "r_ambient_k_w": {"value": 9.15409},
                           "acceptance_met": True}
        with tempfile.TemporaryDirectory() as d:
            js = Path(d) / "layout_core.js"
            original = CORE_JS.read_bytes()
            js.write_bytes(original)
            self.assertTrue(idt.sync_editor(p, js))
            new = js.read_bytes().decode("utf-8")
            self.assertIn("    source: 'identified',", new)
            self.assertIn("    heatCapacityJK: 71.7464,", new)
            self.assertIn("    rAmbientKW: 9.15409,", new)
            self.assertEqual(len(new.splitlines()), len(original.decode("utf-8").splitlines()))
            self.assertNotIn("\r", new)
            self.assertTrue(idt.sync_editor(tm.load_params(), js))
            self.assertEqual(js.read_bytes(), original)


class IdentificationTests(unittest.TestCase):
    C_TRUE, R_TRUE = 72.0, 9.0

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.fit_file = d / "fit.csv"
        cls.hold_file = d / "hold.csv"
        synthetic_csv(cls.fit_file, cls.C_TRUE, cls.R_TRUE, pulse_a=5.0, seed=1)
        synthetic_csv(cls.hold_file, cls.C_TRUE, cls.R_TRUE, pulse_a=7.0, seed=2)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_recovers_known_parameters(self):
        rec = idt.load_record(self.fit_file, ident_args())
        self.assertAlmostEqual(rec.t_amb, 25.0, delta=0.1)
        c, r = idt.fit([rec], 67.0, 6.0)
        self.assertAlmostEqual(c / self.C_TRUE, 1.0, delta=0.03)
        self.assertAlmostEqual(r / self.R_TRUE, 1.0, delta=0.03)

    def test_holdout_meets_the_proposed_acceptance(self):
        args = ident_args()
        c, r = idt.fit([idt.load_record(self.fit_file, args)], 67.0, 6.0)
        m = idt.metrics(idt.load_record(self.hold_file, args), c, r)
        acc = json.loads(PARAMS.read_text(encoding="utf-8"))["acceptance"]
        self.assertLess(m["rmse_k"], acc["surface_rmse_k"])
        self.assertLess(m["max_abs_k"], acc["surface_max_abs_k"])
        self.assertGreater(m["t_rise_k"], 2.0)

    def test_heat_from_measurement_matches_true_heat(self):
        rec = idt.load_record(self.fit_file, ident_args())
        true_energy = 8 * 600 * 25.0 * 0.03
        self.assertAlmostEqual(float(rec.q.sum() * 2.0) / true_energy, 1.0, delta=0.02)

    def test_missing_column_is_reported(self):
        bad = Path(self.tmp.name) / "bad.csv"
        bad.write_text("Time (s),Voltage (V)\n0,3.6\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            idt.load_record(bad, ident_args())


@unittest.skipUnless(NODE, "Node.js not installed: JavaScript cross-checks skipped")
class EditorPreviewCrossCheck(unittest.TestCase):
    def run_js(self, script: str, payload) -> object:
        p = subprocess.run([NODE, "-e", script, str(CORE_JS)], input=json.dumps(payload), capture_output=True,
                           text=True, encoding="utf-8", check=True)
        return json.loads(p.stdout)

    def test_constants_equal_the_parameter_file(self):
        js = self.run_js("const C=require(process.argv[1]);process.stdout.write(JSON.stringify(C.THERMAL));", None)
        expected = tm.editor_constants(json.loads(PARAMS.read_text(encoding="utf-8")))
        self.assertEqual(js, expected, "run identify_thermal.py --write again (it updates layout_core.js)")

    def test_same_steady_state_as_python(self):
        script = ("const C=require(process.argv[1]);const cases=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                  "process.stdout.write(JSON.stringify(cases.map(x=>{const n=C.thermalNetwork(x.layout,{basePlate:x.base});"
                  "return {ids:n.ids,t:C.thermalSteady(n,n.ids.map(()=>x.q),25)};})));")
        layouts = [json.loads(p.read_text(encoding="utf-8")) for p in LAYOUTS] + [grid_layout(0.7), grid_layout(8.0, 4, 3)]
        cases = [{"layout": L, "base": base, "q": 0.9} for L in layouts for base in (False, True)]
        js = self.run_js(script, cases)
        params = tm.load_params()
        for case, out in zip(cases, js):
            cell = tm.cell_thermal(params, "auto", base_plate=case["base"])
            net = tm.network_from_layout(case["layout"], cell)
            t = tm.steady_state(net, np.full(len(net.ids), case["q"]), 25.0)
            self.assertEqual(out["ids"], net.ids)
            np.testing.assert_allclose(out["t"], t, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
