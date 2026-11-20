"""Tests of the layout editor's file rules (tools/layout_editor).

Standard library only. From the pack clone root:

    py -3.12 -P -m unittest discover -s tests/layout_editor -v

What they cover:
- the editor-made fixtures pass every check and are in canonical form (load + save gives the same bytes);
- each header, geometry and byte rule reports its code;
- the browser code (layout_core.js) and the Python checker give the same canonical bytes and the same codes. These
  cross-checks need Node.js; without it they are skipped (Node is not part of the team PC set-up).

- every layout the checker accepts is accepted by the platform's layout/1 schema (contracts/layout/1/layout.schema.json
  of the platform clone at the tag of platform.lock, found at ../bms_sils or $BMS_PLATFORM_CLONE; skipped with a
  message without the clone or without the Python package jsonschema), and the three kinds of extra field are refused.

The platform's layout/1 contract at the tag of platform.lock is authoritative.
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EDITOR = ROOT / "tools" / "layout_editor"
sys.path.insert(0, str(EDITOR))

import check_layout as cl  # noqa: E402

FIXTURES = sorted((HERE / "fixtures").glob("*.layout.json"))
NODE = shutil.which("node")


def load(name: str = "3s4p_grid.layout.json") -> dict:
    return json.loads((HERE / "fixtures" / name).read_text(encoding="utf-8"))


def codes(res: cl.Result) -> tuple[set[str], set[str]]:
    return {i.code for i in res.errors}, {i.code for i in res.warnings}


def cell(layout: dict, k: int, j: int) -> dict:
    return next(c for c in layout["cells"] if c["k"] == k and c["j"] == j)


# Each case: a name, a change to the 3S4P fixture, the error and warning codes it must report.
def _cases() -> list[tuple[str, object, set[str], set[str]]]:
    def drop_cell(L):
        L["cells"] = [c for c in L["cells"] if not (c["k"] == 2 and c["j"] == 3)]
        L["sensors"] = [s for s in L["sensors"] if s["at"] != "c2_3"]

    def dup_cell(L):
        c = copy.deepcopy(cell(L, 1, 1))
        c["id"] = "extra"
        c["x_mm"] += 0.0
        L["cells"].append(c)

    return [
        ("missing cell", drop_cell, {"E_CELL_MISSING"}, set()),
        ("duplicate (k, j)", dup_cell, {"E_CELL_DUP"}, set()),
        ("cell outside 1..ns", lambda L: cell(L, 3, 4).__setitem__("k", 4), {"E_CELL_RANGE", "E_CELL_MISSING"}, set()),
        ("duplicate cell id", lambda L: cell(L, 1, 2).__setitem__("id", "c1_1"), {"E_CELL_ID_DUP"}, set()),
        ("non-integer k", lambda L: cell(L, 1, 1).__setitem__("k", 1.5), {"E_CELL_FIELD", "E_CELL_MISSING"}, set()),
        ("string rotation", lambda L: cell(L, 1, 1).__setitem__("rotation_deg", "90"), {"E_CELL_FIELD"}, set()),
        ("schema", lambda L: L.__setitem__("schema", "bms-sils/layout/2"), {"E_SCHEMA"}, set()),
        ("ns too large", lambda L: L.__setitem__("ns", 17), {"E_NS"}, set()),
        ("np zero", lambda L: L.__setitem__("np", 0), {"E_NP"}, set()),
        ("units", lambda L: L.__setitem__("units", "cm"), {"E_UNITS"}, set()),
        ("cells not a list", lambda L: L.__setitem__("cells", {}), {"E_CELLS_TYPE", "E_SENSOR_AT"}, set()),
        ("sensors not a list", lambda L: L.__setitem__("sensors", None), {"E_SENSORS_TYPE"}, set()),
        ("sensor kind", lambda L: L["sensors"][0].__setitem__("kind", "current"), {"E_SENSOR_KIND"}, set()),
        ("sensor at unknown cell", lambda L: L["sensors"][0].__setitem__("at", "c9_9"), {"E_SENSOR_AT"}, set()),
        ("sensor at bad position", lambda L: L["sensors"][1].__setitem__("at", {"x_mm": "a"}), {"E_SENSOR_AT"}, set()),
        ("duplicate sensor id", lambda L: L["sensors"][1].__setitem__("id", "t1"), {"E_SENSOR_ID_DUP"}, set()),
        ("sensor id equals cell id", lambda L: L["sensors"][1].__setitem__("id", "c1_1"), set(), {"W_ID_SHARED"}),
        ("sensor outside housing", lambda L: L["sensors"][1].__setitem__("at", {"x_mm": -5, "y_mm": 3}), set(), {"W_SENSOR_OUTSIDE"}),
        ("no plugin body", lambda L: L.pop("plugin"), {"E_PLUGIN"}, {"W_BODY"}),
        ("empty plugin body", lambda L: L.__setitem__("plugin", {}), set(), {"W_BODY"}),
        # the platform schema (contracts/layout/1) refuses every field it does not name, outside plugin
        ("unknown top-level key", lambda L: L.__setitem__("created", "x"), {"E_TOPLEVEL_KEY"}, set()),
        ("unknown cell key", lambda L: cell(L, 2, 3).__setitem__("note", "x"), {"E_CELL_KEY"}, set()),
        ("unknown sensor key", lambda L: L["sensors"][0].__setitem__("offset_mm", 1), {"E_SENSOR_KEY"}, set()),
        ("unknown position key", lambda L: L["sensors"][1]["at"].__setitem__("z_mm", 3), {"E_SENSOR_KEY"}, set()),
        ("unknown plugin key is free", lambda L: L["plugin"].__setitem__("busbar", {"w_mm": 8}), set(), set()),
        ("overlap", lambda L: cell(L, 1, 2).__setitem__("x_mm", cell(L, 1, 1)["x_mm"] + 10), {"E_OVERLAP"}, set()),
        ("outside housing", lambda L: cell(L, 1, 1).__setitem__("x_mm", 5), {"E_OUTSIDE"}, set()),
        ("gap below spacing", lambda L: cell(L, 1, 2).__setitem__("x_mm", cell(L, 1, 1)["x_mm"] + 22.0), set(), {"W_GAP"}),
    ]


CASES = _cases()


class FixtureTests(unittest.TestCase):
    def test_fixtures_exist(self):
        self.assertGreaterEqual(len(FIXTURES), 2)

    def test_fixtures_pass_and_are_canonical(self):
        for path in FIXTURES:
            with self.subTest(path.name):
                data = path.read_bytes()
                layout, res = cl.check_bytes(data)
                self.assertEqual(res.errors, [], [i.msg for i in res.errors])
                self.assertEqual(res.warnings, [], [i.msg for i in res.warnings])
                self.assertEqual(cl.serialize(layout).encode("utf-8"), data, "load + save must give the same bytes")
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"\n") and not data.endswith(b"\n\n"))

    def test_canonical_form_is_stable(self):
        L = load()
        once = cl.serialize(L)
        self.assertEqual(cl.serialize(json.loads(once)), once)

    def test_key_order_and_sorting_do_not_matter(self):
        L = load()
        shuffled = {k: L[k] for k in reversed(list(L))}
        shuffled["cells"] = [dict(reversed(list(c.items()))) for c in reversed(L["cells"])]
        shuffled["sensors"] = list(reversed(L["sensors"]))
        self.assertEqual(cl.serialize(shuffled), cl.serialize(L))

    def test_integral_floats_print_like_javascript(self):
        L = load()
        L["ns"] = 3.0
        cell(L, 1, 1)["x_mm"] = 16.0
        text = cl.serialize(L)
        self.assertIn('"ns": 3,', text)
        self.assertIn('"x_mm": 16,', text)
        self.assertEqual(cl.validate(L).errors, [])


class RuleTests(unittest.TestCase):
    def test_each_rule_reports_its_code(self):
        for name, change, want_err, want_warn in CASES:
            with self.subTest(name):
                L = load()
                change(L)
                got_err, got_warn = codes(cl.validate(L))
                self.assertEqual(got_err, want_err)
                self.assertEqual(got_warn, want_warn)


class ByteTests(unittest.TestCase):
    def setUp(self):
        self.data = (HERE / "fixtures" / "3s4p_grid.layout.json").read_bytes()

    def test_crlf(self):
        _, res = cl.check_bytes(self.data.replace(b"\n", b"\r\n"))
        self.assertIn("E_BYTES_CR", codes(res)[0])

    def test_bom(self):
        _, res = cl.check_bytes(b"\xef\xbb\xbf" + self.data)
        self.assertIn("E_BYTES_BOM", codes(res)[0])

    def test_not_json(self):
        _, res = cl.check_bytes(b"{ not json")
        self.assertEqual(codes(res)[0], {"E_JSON"})

    def test_nan_is_rejected(self):
        _, res = cl.check_bytes(self.data.replace(b'"np": 4', b'"np": NaN'))
        self.assertEqual(codes(res)[0], {"E_JSON"})

    def test_re_indented_file_is_not_canonical(self):
        text = json.dumps(json.loads(self.data), indent=4) + "\n"
        _, res = cl.check_bytes(text.encode("utf-8"))
        self.assertEqual(codes(res), (set(), {"W_NOT_CANONICAL"}))

    def test_absolute_path_and_time_stamp(self):
        L = json.loads(self.data)
        L["plugin"]["note"] = "C:\\Work\\x 2026-11-18T10:00"
        _, res = cl.check_bytes(cl.serialize(L).encode("utf-8"))
        self.assertTrue({"W_ABS_PATH", "W_TIMESTAMP"} <= codes(res)[1])


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-P", str(EDITOR / "check_layout.py"), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_ok_file_exits_0_and_prints_sha256(self):
        path = FIXTURES[0]
        p = self.run_cli(str(path))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn(hashlib.sha256(path.read_bytes()).hexdigest(), p.stdout)

    def test_errors_exit_1_and_strict_fails_on_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.layout.json"
            L = load()
            L["units"] = "cm"
            bad.write_bytes(cl.serialize(L).encode("utf-8"))
            self.assertEqual(self.run_cli(str(bad)).returncode, 1)
            warn = Path(tmp) / "warn.layout.json"
            warn.write_bytes((json.dumps(load(), indent=4) + "\n").encode("utf-8"))
            self.assertEqual(self.run_cli(str(warn)).returncode, 0)
            self.assertEqual(self.run_cli("--strict", str(warn)).returncode, 1)

    def test_missing_file_exits_2(self):
        self.assertEqual(self.run_cli("no_such.layout.json").returncode, 2)


class DropUnknownFieldsTests(unittest.TestCase):
    def test_drop_unknown_fields(self):
        L = load()
        L["created"] = "x"
        cell(L, 1, 1)["note"] = "x"
        L["sensors"][0]["offset_mm"] = 1
        L["sensors"][1]["at"]["z_mm"] = 3
        L["plugin"]["busbar"] = 1
        self.assertEqual(sorted(cl.drop_unknown_fields(L)),
                         sorted(["created", "cells[0].note", "sensors[0].offset_mm", "sensors[1].at.z_mm"]))
        want = load()
        want["plugin"]["busbar"] = 1
        self.assertEqual(L, want)
        self.assertEqual(cl.validate(L).errors, [])


def _platform_schema_path() -> Path:
    import os
    clone = Path(os.environ.get("BMS_PLATFORM_CLONE", ROOT.parent / "bms_sils"))
    return clone / "contracts" / "layout" / "1" / "layout.schema.json"


PLATFORM_SCHEMA = _platform_schema_path()
try:
    import jsonschema
except ImportError:  # pragma: no cover - depends on the PC
    jsonschema = None


@unittest.skipUnless(PLATFORM_SCHEMA.is_file(),
                     f"platform clone not found ({PLATFORM_SCHEMA}): layout/1 schema checks skipped; "
                     "set BMS_PLATFORM_CLONE to the clone at the tag of platform.lock")
@unittest.skipUnless(jsonschema, "Python package jsonschema not installed: layout/1 schema checks skipped")
class PlatformSchemaTests(unittest.TestCase):
    """Every layout this checker accepts, the platform's layout/1 schema (at the locked tag) accepts as well."""

    @classmethod
    def setUpClass(cls):
        cls.v = jsonschema.Draft202012Validator(json.loads(PLATFORM_SCHEMA.read_text(encoding="utf-8")))

    def schema_errors(self, layout) -> list[str]:
        return [e.message for e in self.v.iter_errors(layout)]

    def test_fixtures_validate(self):
        for path in FIXTURES:
            with self.subTest(path.name):
                self.assertEqual(self.schema_errors(json.loads(path.read_bytes())), [])

    def test_written_layouts_validate(self):
        for path in FIXTURES:
            with self.subTest(path.name):
                self.assertEqual(self.schema_errors(json.loads(cl.serialize(json.loads(path.read_bytes())))), [])
        L = load()
        cell(L, 1, 1)["rotation_deg"] = 90
        L["plugin"]["busbar"] = {"w_mm": 8}
        self.assertEqual(self.schema_errors(json.loads(cl.serialize(L))), [])

    def test_schema_refusal_is_a_checker_error(self):
        for name, change, _, _ in CASES:
            with self.subTest(name):
                L = load()
                change(L)
                if self.schema_errors(L):
                    self.assertTrue(cl.validate(L).errors, "the platform schema refuses it; the checker must too")

    def test_the_three_kinds_of_extra_field_are_refused(self):
        for where, change in (("top level", lambda L: L.__setitem__("created", "x")),
                              ("cell", lambda L: cell(L, 1, 1).__setitem__("note", "x")),
                              ("sensor", lambda L: L["sensors"][0].__setitem__("offset_mm", 1)),
                              ("position", lambda L: L["sensors"][1]["at"].__setitem__("z_mm", 3))):
            with self.subTest(where):
                L = load()
                change(L)
                self.assertTrue(self.schema_errors(L))
                self.assertTrue(cl.validate(L).errors)


@unittest.skipUnless(NODE, "Node.js not installed: JavaScript cross-checks skipped")
class JavaScriptCrossCheck(unittest.TestCase):
    """layout_core.js (the browser) and check_layout.py must agree byte for byte and code for code."""

    SCRIPT = r"""
const C = require(process.argv[1]);
const inputs = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = inputs.map(L => {
  const v = C.validate(L);
  return {
    text: C.serialize(L),
    errors: [...new Set(v.errors.map(i => i.code))].sort(),
    warnings: [...new Set(v.warnings.map(i => i.code))].sort(),
  };
});
process.stdout.write(JSON.stringify(out));
"""

    def run_js(self, layouts: list) -> list:
        p = subprocess.run([NODE, "-e", self.SCRIPT, str(EDITOR / "layout_core.js")], input=json.dumps(layouts),
                           capture_output=True, text=True, encoding="utf-8", check=True)
        return json.loads(p.stdout)

    def test_same_bytes_and_codes(self):
        layouts = [json.loads(p.read_text(encoding="utf-8")) for p in FIXTURES]
        for _, change, _, _ in CASES:
            L = load()
            change(L)
            layouts.append(L)
        odd = load()
        odd["plugin"]["note"] = "\u00ec\u0161\u00a4 \u2013 \u00e9 \U0001f50b"
        odd["sensors"].append({"id": "a\u00e9", "kind": "voltage", "at": "c1_1"})
        cell(odd, 1, 1)["rotation_deg"] = -0.0
        cell(odd, 2, 2)["x_mm"] = 39.1
        layouts.append(odd)
        js = self.run_js(layouts)
        for i, (L, j) in enumerate(zip(layouts, js)):
            with self.subTest(i):
                self.assertEqual(j["text"], cl.serialize(L))
                e, w = codes(cl.validate(L))
                self.assertEqual(j["errors"], sorted(e))
                self.assertEqual(j["warnings"], sorted(w))

    def test_same_sha256(self):
        texts = [p.read_text(encoding="utf-8") for p in FIXTURES] + ["", "abc", "\u00ec\u0161\u00a4\n" * 50]
        script = ("const C = require(process.argv[1]); const t = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
                  "process.stdout.write(JSON.stringify(t.map(C.sha256Hex)));")
        p = subprocess.run([NODE, "-e", script, str(EDITOR / "layout_core.js")], input=json.dumps(texts),
                           capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertEqual(json.loads(p.stdout), [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts])


if __name__ == "__main__":
    unittest.main()
