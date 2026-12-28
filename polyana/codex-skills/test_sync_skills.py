"""Disposable Git repo and private skill tree. No calls against the live profile."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "experience"))
import guide
import sync_skills as sync


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / "installed"
        self.backups = self.root / "backups"
        self.source = self.root / sync.PREFIX / "demo"
        self.source.mkdir(parents=True)
        self.target = self.home / "demo"
        self.target.mkdir(parents=True)
        self.local = self.target / "SKILL.md"
        self.local.write_bytes(b"old\r\n")
        (self.source / "SKILL.md").write_bytes(b"old\n")
        self.git("init", "-q")
        self.git("config", "user.name", "Local test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", str(self.root / "none"))
        self.git("config", "core.autocrlf", "false")
        self.old = self.commit()
        (self.source / "SKILL.md").write_bytes(b"new\n")
        extras = self.source / "stock"
        extras.mkdir()
        for f in ("index.html", "check.cjs", "numbers.txt", "viewer.gd", "icon.bin"):
            (extras / f).write_bytes(b"123\n")
        self.rev = self.commit()

    def git(self, *args):
        return sync.git(self.root, *args)

    def commit(self):
        self.git("add", "--", sync.PREFIX.as_posix())
        self.git("commit", "-qm", "demo")
        return self.git("rev-parse", "HEAD").decode().strip()

    def apply(self):
        return sync.apply(self.root, self.home, self.backups, self.rev)

    def before(self):
        self.assertEqual(self.local.read_bytes(), b"old\r\n")
        self.assertFalse((self.target / "stock").exists())

    def test_roundtrip(self):
        untouched = self.home / "personal"
        untouched.mkdir()
        (untouched / "file").write_bytes(b"private")
        plan = sync.assess(self.root, self.home)
        self.assertEqual(len(plan["changes"]), 6)
        self.assertEqual(plan["changes"][0]["previous"], self.old)
        batch = self.backups / self.apply()
        self.assertEqual(self.local.read_bytes(), b"new\n")
        self.assertIsNone(self.apply())
        self.assertEqual(sync.restore(self.root, self.home, batch), 6)
        self.before()
        self.assertEqual(sync.restore(self.root, self.home, batch), 0)
        self.assertEqual((untouched / "file").read_bytes(), b"private")

    def test_local_edit(self):
        self.local.write_bytes(b"custom")
        with self.assertRaises(ValueError):
            self.apply()
        self.assertEqual(self.local.read_bytes(), b"custom")
        self.assertFalse(self.backups.exists())

    def test_extra(self):
        (self.target / "extra.txt").write_bytes(b"extra")
        with self.assertRaises(ValueError):
            self.apply()
        self.before()

    def test_dirty_source(self):
        (self.source / "SKILL.md").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.apply()
        self.before()

    def test_external_project_link(self):
        (self.source / "SKILL.md").write_bytes(b"[test](../../../external.md)")
        self.rev = self.commit()
        with self.assertRaisesRegex(ValueError, "Ссылка не переносится"):
            self.apply()
        self.before()

    def test_wrong_revision(self):
        with self.assertRaises(ValueError):
            sync.apply(self.root, self.home, self.backups, self.old)
        self.before()

    def test_later_edit(self):
        batch = self.backups / self.apply()
        self.local.write_bytes(b"my edit")
        with self.assertRaises(ValueError):
            sync.restore(self.root, self.home, batch)
        self.assertTrue((self.target / "stock/numbers.txt").exists())
        self.assertEqual(self.local.read_bytes(), b"my edit")

    def test_backup_corruption(self):
        batch = self.backups / self.apply()
        (batch / "before/demo/SKILL.md").write_bytes(b"bad backup")
        with self.assertRaises(ValueError):
            sync.restore(self.root, self.home, batch)
        self.assertEqual(self.local.read_bytes(), b"new\n")

    def test_interrupted(self):
        real = sync.atomic

        def fail(p, *args):
            if p == self.target / "stock/numbers.txt":
                raise OSError("test failure")
            real(p, *args)

        with patch.object(sync, "atomic", fail), self.assertRaises(OSError):
            self.apply()
        self.before()

    def test_hard_link(self):
        (self.root / "linked").hardlink_to(self.local)
        with self.assertRaises(ValueError):
            self.apply()
        self.before()

    def test_weekly(self):
        self.apply()
        issues = []
        self.assertEqual(len(guide.deployed(self.root, self.home, issues)), 6)
        self.assertFalse(issues)
        self.local.write_bytes(b"new\r\n")
        (self.target / "stock/icon.bin").write_bytes(b"123\r\n")
        (self.target / "stock/check.cjs").write_bytes(b"changed")
        guide.deployed(self.root, self.home, issues)
        self.assertEqual(len(issues), 2)
        self.assertTrue(any("icon.bin" in i for i in issues))
        self.assertTrue(any("check.cjs" in i for i in issues))


if __name__ == "__main__":
    unittest.main(verbosity=2)
