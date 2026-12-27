"""Portable contract tests. No DCC, external data, queue, network or file mutations."""

import copy
import math
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "codex-skills/packages/equipment-workshop/scripts"
sys.path.insert(0, str(SCRIPTS))
from equipment.common import HERE, pairs, read
from equipment.fitting import retry
from equipment.layers import stack
from equipment.parts import STOCK, compose, lookup
from equipment.recipes import assemble, select, tools, variant


def fixture():
    return read(HERE / "bench.json")


class Families(unittest.TestCase):
    def test_svod_versions(self):
        for slug, span in (("svod", 96), ("svod2", 142)):
            _, family, r, _ = select("E31/" + slug, None)
            obj, program = assemble(family, r, False)
            self.assertEqual(obj.anchors["opening_span"], span)
            self.assertEqual(obj.anchors["grip"], [0, 0, 0])
            self.assertIn("Steel_arch =", program)

    def test_ranges(self):
        seen = set()
        for code, family, r, bounds in tools():
            self.assertNotIn(code, seen)
            seen.add(code)
            self.assertEqual(variant(r, bounds, []), r)
            for k, (lo, hi) in bounds.items():
                with self.subTest(code=code, field=k):
                    for invalid in [lo - 1, hi + 1, "nan", "inf", ""]:
                        with self.assertRaises(ValueError):
                            variant(r, bounds, [f"{k}={invalid}"])
            for bad in [["tier=1"], ["turns=7.1"], ["turns=7", "turns=8"], ["reach"]]:
                with self.assertRaises(ValueError):
                    variant(r, bounds, bad)
        self.assertEqual(len(seen), 10)

    def test_interdependent(self):
        _, _, r, bounds = select("E31/svod", None)
        for args in (["half=112", "span=148"], ["half=112", "span=132"]):
            with self.assertRaisesRegex(ValueError, "span does not fit"):
                variant(r, bounds, args)
        self.assertEqual(variant(r, bounds, ["half=112", "span=131"])["span"], 131)
        self.assertEqual(r["span"], 96)

    def test_axe_specific(self):
        _, _, r, bounds = select("E05/ples", None)
        with self.assertRaises(ValueError):
            variant(r, bounds, ["reach=396"])
        with self.assertRaises(ValueError):
            variant(r, bounds, ["drop=150"])
        self.assertEqual(variant(r, bounds, ["reach=389"])["reach"], 389)
        with self.assertRaises(ValueError):
            select("E05/../brus", None)


class Kit(unittest.TestCase):
    def test_group_integrity(self):
        entries = fixture()
        m = compose(entries, False)
        self.assertEqual(len(m.parts), 6)
        self.assertEqual(m.book["Bronze_ringlock"]["supports"], ["Wrap_belt"])
        self.assertEqual(m.book["Iron_barlock"]["supports"], ["Bronze_ringlock"])
        self.assertEqual(m.book["Bronze_ringlock"]["params"], {"width": 24, "height": 24})
        self.assertEqual(set(m.parts), set(compose(entries, True).parts))
        self.assertEqual(m.program(), compose(entries, False).program())

    def test_reuse(self):
        old = fixture()
        original = compose(old, False)
        larger = copy.deepcopy(old)
        for row in larger["surface"]["radii"]:
            for i, r in enumerate(row):
                row[i] = r + 8
        fitted = compose(larger, False)
        self.assertNotEqual(original.program(), fitted.program())
        for label in original.book:
            before, after = original.book[label], fitted.book[label]
            self.assertEqual(before["id"], after["id"])
            self.assertEqual(before["params"], after["params"])
            for a, b in zip(before["anchors"], after["anchors"]):
                self.assertAlmostEqual(math.dist(a, b), 8)
                self.assertEqual(a[2], b[2])

    def test_every_id(self):
        for key in STOCK:
            desc = lookup(key)
            input = fixture()
            group = input["groups"][0]
            args = group["params"]
            args.update(z=45, radius=3, height=2, width=17, spread=42, crest=9)
            group.update(
                id=key,
                material=desc["materials"][0],
                params={k: args[k] for k in desc["parameters"]},
            )
            input["groups"] = [group]
            for low in (False, True):
                mount = compose(input, low)
                self.assertEqual(next(iter(mount.book.values()))["id"], key)
                self.assertTrue(all(v["anchors"] for v in mount.book.values()))
        with self.assertRaises(ValueError):
            lookup("pin@2")

    def test_bad_inputs(self):
        for name, change in [
            ("extra", lambda p: p.update(source="override")),
            ("radius", lambda p: p["surface"]["radii"][0].pop()),
            ("width", lambda p: p["groups"][3]["params"].update(width=12)),
            ("nonfinite", lambda p: p["surface"]["radii"][0].__setitem__(1, float("nan"))),
            ("stations", lambda p: p["surface"].update(stations=[0, 50, 50])),
            ("thickness", lambda p: p["groups"][0]["params"].update(th=True)),
            ("extra layer", lambda p: p["surface"].update(layer=8)),
            ("arc", lambda p: p["groups"][0]["params"].update(b=180)),
            ("consumed", lambda p: p["groups"][0]["params"].update(a=1, b=2)),
            ("unknown", lambda p: p["groups"][1].update(id="rim@2")),
            ("duplicate", lambda p: p["groups"][1].update(name="seat")),
            ("expression", lambda p: p["groups"][1].update(name="x = box()")),
            ("material", lambda p: p["groups"][1].update(material="Steel")),
            ("wrong joint", lambda p: p["groups"][2].update(on="missing")),
            ("forward", lambda p: p["groups"][2].update(on="lock")),
            ("cycle", lambda p: p["groups"][0].update(on="belt")),
        ]:
            with self.subTest(name=name):
                data = fixture()
                change(data)
                with self.assertRaises(ValueError):
                    compose(data, False)
        with self.assertRaises(ValueError):
            pairs([("z", 5), ("z", 9)])


class Fit(unittest.TestCase):
    def test_second_belt_only(self):
        p = {"belt_z": [55, 176]}
        hit = {"parts": {"Wrap_belt1": 93}, "axial": [150, 178]}
        self.assertFalse(retry(p, []))
        self.assertFalse(retry(p, [hit, dict(hit, parts={"Wrap_belt1": 1, "Hide_body": 4})]))
        self.assertEqual(p["belt_z"], [55, 176])
        self.assertTrue(retry(p, [hit]))
        self.assertEqual(p["belt_z"], [55, 127])

    def test_layers(self):
        req = {
            "body": "fixture",
            "surface": {"stations": [0, 50], "radii": [[40] * 4, [50] * 4]},
            "layers": [],
        }
        base = stack(req)
        req["layers"] = [{"kind": k, "id": k} for k in ("underwear", "shirt", "trousers")]
        self.assertEqual(base["surface_key"], stack(req)["surface_key"])
        block = {
            "id": "coat",
            "kind": "armour",
            "includes": ["padding", "underarmour", "lining"],
            "outer": [[48, 48, None, None], [58, 58, None, None]],
        }
        req["layers"].append(block)
        self.assertEqual(stack(req)["surface"]["radii"][0], [48, 48, 40, 40])
        req["layers"].append(
            {"id": "belt", "kind": "gear", "outer": [[52, None, 44, None], [None] * 4]}
        )
        res = stack(req)
        self.assertEqual(res["surface"]["radii"][0], [52, 48, 44, 40])
        self.assertEqual(res["owners"][0], ["belt", "coat", "belt", "body"])
        self.assertEqual(
            res["motion_pairs_pending"], [["body", "coat"], ["body", "belt"], ["coat", "belt"]]
        )
        self.assertNotEqual(res["surface_key"], base["surface_key"])
        req["layers"] = [dict(block, id="E13", includes=[])]
        self.assertEqual(stack(req)["owners"][0][0], "E13")

    def test_double_counting(self):
        for layer in [
            {"kind": "shirt", "outer": [[41] * 4, [51] * 4]},
            {"kind": "underarmour"},
            {"kind": "armour", "thickness": 7},
            {"kind": "armour", "outer": [[39] * 4, [50] * 4]},
        ]:
            req = {
                "body": "fixture",
                "surface": {"stations": [0, 50], "radii": [[40] * 4, [50] * 4]},
                "layers": [dict(layer, id="x")],
            }
            with self.assertRaises(ValueError):
                stack(req)


if __name__ == "__main__":
    unittest.main()
