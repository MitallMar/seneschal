"""Offline checks for scoped lookup, evidence identity and safe weekly snapshots."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import guide as G
import learn as L
from test_learn import report


class GuideTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_scoped_lookup_no_semantic_call_or_writes(self):
        with (
            patch.object(G.S, "Matcher", side_effect=AssertionError),
            patch.object(G, "git", side_effect=AssertionError),
            patch.object(G.S, "catalog", return_value=({}, [])) as cat,
        ):
            self.assertEqual(
                G.lookup(self.root, "ork", "неизвестно", {} | {"objects": {"ork": {}}}),
                ([], []),
            )
        self.assertEqual(cat.call_count, 1)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_rare_term_and_duplicates(self):
        rows = [
            ("а", "Остановка времени", 0),
            ("б", "Остановка героя", 0),
            ("card · ref:1", "Обновление WalkStable", 1),
            ("journal · ref:1", "Данные WalkStable", 1),
        ]
        got = list(G.rank("остановка WalkStable", rows))
        self.assertEqual(got[0][0], "card · ref:1")
        self.assertNotIn("journal · ref:1", [r[0] for r in got])

    def test_bounded_and_irrelevant(self):
        rows = [(str(n), "x " * 300 + "камера задержка " + str(n), 0) for n in range(5)]
        rows.append(("other", "только камера", 1))
        got = list(G.rank("камера задержка", rows))
        self.assertEqual(len(got), 2)
        self.assertTrue(all(len(x[1]) < 295 and "задержка" in x[1] for x in got))
        self.assertEqual(list(G.rank("зерно", rows)), [])
        with self.assertRaises(ValueError):
            list(G.rank("a" * 201, rows))

    def test_renamed_event_deduplicates_before_writing(self):
        folder = self.root / L.REPORTS
        folder.mkdir(parents=True)
        (folder / "Test1.md").write_text(
            "Итог контрольной серии Test1", encoding="utf-8"
        )
        L.record(self.root, report("Test1"))
        L.record(self.root, report("Test1").replace("test-Test1", "alias"))
        self.assertEqual(len(list((self.root / L.OUT / "inbox").glob("*.md"))), 1)
        self.assertEqual(len(L.extract(self.root)[0]), 1)

    def test_ustye_only_indexes_project_reports(self):
        tree = (b"100644 blob ab 12\tustye/SCHOOL.md\0"
                b"100644 blob cd 12\tdolya-lab/CHECKS.md\0"
                b"100644 blob aa 12\tdolya-action/README.md\0"
                b"100644 blob bb 12\tcombat-lab/vigil/REPORT.md\0"
                b"100644 blob cc 12\tdolya-art/tripo02/README.md\0"
                b"100644 blob dd 12\tdolya-ux/ASSEMBLY.md\0"
                b"100644 blob de 12\tstress05/auto/README.md\0"
                b"100644 blob df 12\tpolyana/ustye/REVIEW-20.md\0"
                b"100644 blob ed 12\tpolyana/unrelated.md\0"
                b"100644 blob ee 12\tdolya-action-old/debug.md\0"
                b"100644 blob ef 12\tdocs/ARCHITECTURE.md\0"
                b"100644 blob ff 12\tdolya/secret.md\0")
        expected = set(G.USTYE_PATHS) | {"codex/anna-c1"}
        with patch.object(G, "git", side_effect=[b"a", tree] * len(expected)):
            docs, refs, _ = G.documents(self.root, "ustye", [])
        self.assertEqual(set(refs), expected)
        self.assertEqual(docs, {"codex/ustye:ustye/SCHOOL.md": "ab",
                                "codex/dolya-iskatelya:dolya-action/README.md": "aa",
                                "codex/u19-combat:combat-lab/vigil/REPORT.md": "bb",
                                "codex/dolya-iskatelya:dolya-art/tripo02/README.md": "cc",
                                "codex/dolya-iskatelya:dolya-ux/ASSEMBLY.md": "dd",
                                "codex/cavern05-box:stress05/auto/README.md": "de",
                                "codex/anna-c1:polyana/ustye/REVIEW-20.md": "df",
                                "codex/dolya-iskatelya:dolya-lab/CHECKS.md": "cd"})

    def test_build_numbers_are_not_word_stems(self):
        rows = [("a", "Dolya/Cavern11.exe", 0), ("b", "DolyaAction01.exe", 0)]
        self.assertEqual(list(G.rank("DolyaAction01", rows)), [("b", rows[1][1])])
        self.assertEqual(list(G.rank("Cavern14", rows)), [])
        self.assertTrue(list(G.rank("карточка", [("c", "карточки", 0)])))

    def test_sampling_no_checkout_and_no_symlinks(self):
        doc = b"camera proof"
        tree = (
            b"100644 blob ab 12\tpolyana/tools/bench59/x.md\0"
            b"120000 blob cd 8\tpolyana/tools/bench59/y.md\0"
            b"100644 blob aa 1\tother.md\0"
        )
        with patch.object(
            G, "git", side_effect=[b"rev", tree, b"ab blob 12\n" + doc + b"\n"]
        ) as calls:
            docs, refs, local = G.documents(self.root, "bench59", [])
            entries = list(G.blobs(self.root, docs, local))
        self.assertEqual(
            entries, [("unreal-blender:polyana/tools/bench59/x.md", "camera proof")]
        )
        self.assertEqual(list(refs), ["unreal-blender"])
        self.assertEqual(
            [x.args[1] for x in calls.call_args_list],
            ["rev-parse", "ls-tree", "cat-file"],
        )

    def test_missing_ref_is_visible(self):
        issues = []
        with patch.object(G, "git", side_effect=OSError):
            docs, refs, _ = G.documents(self.root, "game", issues)
        self.assertTrue(issues)
        self.assertEqual((docs, refs), ({}, {}))

    def test_stale_install(self):
        path = self.root / L.PACKAGES / "demo/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("changed")
        issues = []
        G.deployed(self.root, self.root / "missing", issues)
        self.assertEqual(len(issues), 1)

    def test_line_move_not_new_or_changed(self):
        old = {"k": {"source": "p:1", "content": "same"}}
        new = {"k": {"source": "p:3", "content": "same"}}
        self.assertFalse(any(G.changes(old, new).values()))
        new["k"]["content"] = "changed"
        self.assertEqual(G.changes(old, new)["updated"], ["k"])

    def test_merge_and_rename_not_new_evidence(self):
        before = {"a": "original", "b": "same"}
        after = {"a": "rewrite", "branch-copy": "rewrite", "moved": "same"}
        self.assertEqual(
            G.document_changes(before, after),
            {"updated": ["a"], "added": [], "removed": []},
        )

    def test_weekly_idempotence_and_degradation(self):
        d = {
            "schema": 1,
            "lessons": {},
            "cards": {},
            "anchors": {},
            "proposals": {},
            "analogies": {},
            "method": "test",
            "warnings": [],
            "refs": {"main": "sha"},
            "docs": {"main:proof.md": "h"},
            "skills": {},
        }
        target = self.root / G.OUT / "latest.json"
        with contextlib.redirect_stdout(io.StringIO()) as text:
            G.weekly(self.root, d, False)
            self.assertFalse(target.exists())
            G.weekly(self.root, d, True)
            saved = target.read_bytes()
            G.weekly(self.root, d, True)
            G.weekly(self.root, dict(d, warnings=["missing"], docs={}), True)
            self.assertEqual(target.read_bytes(), saved)
            G.weekly(self.root, dict(d, docs={"main:proof.md": "new"}), True)
        self.assertIn("docs updated", text.getvalue())
        self.assertEqual(
            json.loads(target.read_bytes())["docs"]["main:proof.md"], "new"
        )
        self.assertEqual(len(list((target.parent / "history").glob("*.json"))), 2)


if __name__ == "__main__":
    unittest.main()
