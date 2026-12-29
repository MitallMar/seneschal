"""Offline checks. No executable, editor, game files, local config or network required."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory
import tool_paths as paths


class Registry(unittest.TestCase):
    def setUp(self):
        self.book = paths.read(paths.BOOK)
        self.tool = self.book["tools"]["Sculta"]
        self.v = self.tool["current"]
        self.record = self.tool["versions"][self.v]
        self.pin = dict(name="Sculta", version=self.v, sha256=self.record["sha256"])

    def test_bad_paths(self):
        for path in ("../tool.exe", "/tool", "D:/tool", "D:tool", "a//b", "a/./b", "a/.. /b",
                     "a\\b", "tools/file:stream", "aux.exe", "LPT1", "x.", "x ", "//host/share"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "unsafe"):
                self.record["path"] = path
                paths.validate(self.book)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            paths.unique([("current", "old"), ("current", "new")])
        self.book["tools"]["sculta"] = self.tool
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            paths.validate(self.book)

    def test_unknown_policy(self):
        self.tool["updates"] = "install"
        with self.assertRaisesRegex(ValueError, "bad entry"):
            paths.validate(self.book)

    def test_bad_pin(self):
        self.tool["pins"]["dt"] = "999"
        with self.assertRaisesRegex(ValueError, "unknown version"):
            paths.validate(self.book)

    def test_unavailable(self):
        for name, options, reason in [
            ("Godot", {}, "no launch profile"),
            ("Sculta", {"role": "latest"}, "unknown or unavailable"),
            ("Sculta", {"passport": dict(self.pin, name="Other")}, "wrong tool"),
            ("Sculta", {"passport": dict(self.pin, version="999")}, "missing pinned"),
            ("Sculta", {"role": "di", "passport": self.pin}, "conflicting pinned"),
        ]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                paths.resolve(name, **options)

    def test_bad_override(self):
        with self.assertRaisesRegex(ValueError, "unapproved override"):
            paths.resolve("Sculta", override=paths.BOOK)

    def test_wrong_bytes(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            paths.Selection("Sculta", self.v, self.pin["sha256"], paths.BOOK).verify()

    def test_no_fallback_to_working(self):
        with self.assertRaises(FileNotFoundError):
            paths.resolve("Sculta", role="di", root=paths.BOOK.parent)
        with self.assertRaisesRegex(ValueError, "absolute"):
            paths.resolve("Sculta", root=".")

    def test_missing_profile_or_unknown_root(self):
        with patch.dict(paths.os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "ROOT"):
            paths.tool_root()

    def test_pinned_after_two_changes(self):
        # The old executable is now neither current nor previous.
        file = paths.BOOK
        self.record.update(path=file.name, sha256=paths.digest(file))
        self.pin.update(sha256=paths.digest(file))
        for i in ("1", "2"):
            self.tool["versions"][i] = dict(path=i + ".exe", sha256=i * 64)
        self.tool.update(previous="1", current="2")
        with patch.object(paths, "read", return_value=self.book):
            restored = paths.resolve("Sculta", root=file.parent, passport=self.pin)
            self.assertEqual(restored.passport(), self.pin)
            self.assertEqual(restored.path, file)
            for bad in (dict(self.pin, sha256="0" * 64), dict(self.pin, path="bad")):
                with self.assertRaisesRegex(ValueError, "passport mismatch"):
                    paths.resolve("Sculta", root=file.parent, passport=bad)

    def test_scope_and_permissions(self):
        rows = {r["name"]: r for r in inventory.inventory()}
        self.assertIn("Direct3D-V3", rows)
        self.assertNotIn("Baku", rows)
        self.assertEqual(rows["Sculta"]["mode"], "После испытаний")
        self.assertEqual(rows["Krita AI Diffusion"]["mode"], "Сверять")
        self.assertEqual(rows["Humanoit"]["mode"], "Отдельный обзор")
        self.assertEqual(rows["Rattle · Windows"]["mode"], "Отдельный обзор")
        self.assertTrue(all(r["mode"] == "Сверять" for r in rows.values()
                            if r.get("channel", "").startswith("weight:")))

    def test_journal(self):
        event = paths.read(inventory.HERE / "journal.json")[0]
        for case in ([event, event], [dict(event, why="")], [dict(event, source="../../../../AGENTS.md")]):
            with self.assertRaises(ValueError):
                inventory.history(case)
        row = inventory.inventory()[0]
        row["history"] = [dict(event, why="<script>test</script>")]
        html = inventory.render([row])
        self.assertIn("&lt;script&gt;test", html)
        self.assertNotIn("<script>test", html)


if __name__ == "__main__":
    unittest.main()
