"""CLI acceptance in disposable copies plus read-only checks on the pilot data."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import learn as L
import shadow as S
from similarity import Matcher
from test_learn import report

CONFIG = json.loads(S.CONFIG.read_bytes())


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src = self.root / S.CONFIG.parent.relative_to(L.ROOT)
        self.src.mkdir(parents=True)
        for f in ("shadow.py", "similarity.py", "learn.py", "catalog.json"):
            shutil.copyfile(S.CONFIG.parent / f, self.src / f)
        (self.src / "legacy.json").write_text("[]")
        self.docs = self.root / L.REPORTS
        self.docs.mkdir(parents=True)
        self.out = self.root / S.OUT
        for n in ("One", "Two"):
            (self.docs / (n + ".md")).write_bytes(
                ("Контрольный результат на сетке " + n).encode()
            )
        self.target = self.root / L.PACKAGES / L.CAPTURE
        self.target.parent.mkdir(parents=True)
        self.target.write_bytes(b"# Original\n")
        self.before = self.snapshot()

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def tearDown(self):
        for p, raw in self.before.items():
            if p.parent != self.docs:
                self.assertEqual(p.read_bytes(), raw)

    def cli(self, *args, text="", cwd=None, expect=1):
        # Empty test catalog in this checkout has no primary Anna documents.
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-X",
                "utf8",
                str(self.src / "shadow.py"),
                *args,
            ],
            cwd=cwd or self.root,
            check=False,
            input=text,
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(proc.returncode, expect, proc.stdout + proc.stderr)
        return proc.stdout

    def load(self):
        return json.loads((self.out / "review.json").read_bytes())

    def seed(self, name):
        return self.cli("record", text=report(name).split("Тема:")[0])

    def test_threads_repeat_and_read_only(self):
        self.seed("One")
        self.seed("One")
        self.assertEqual(len(self.load()["records"]), 1)
        self.assertEqual(len(list((self.out / "history").iterdir())), 1)
        before = self.snapshot()
        self.assertIn("test-One", self.cli("review", cwd=self.docs))
        self.cli("find", "anna-c1", "поза на повторе")
        self.cli("review", cwd=self.root.parent, expect=2)
        self.assertEqual(self.snapshot(), before)

    def test_parallel_records_and_exact_route(self):
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda n: self.cli("record", text=report(n)), ["One", "Two"]))
        data = self.load()
        self.assertEqual(len(data["records"]), 2)
        self.assertEqual(len(data["proposals"]), 1)
        self.assertEqual(data["pairs"], [])

    def test_invalid_input_and_unknown_scope(self):
        for invalid in (
            "",
            report("One").replace("One.md", "../Ork/One.md"),
            report("One").replace("В повторе", "Не проверено"),
            report("One").replace("Потеряна", "secret"),
        ):
            self.cli("record", text=invalid, expect=2)
        self.cli("find", "global", "поза", expect=2)
        self.assertEqual(self.before, self.snapshot())

    def test_decision_persistence_stale_source(self):
        self.seed("One")
        self.seed("Two")
        pair = self.load()["pairs"][0]["id"]
        self.cli("verdict", pair, "reject", "Независимость не подтверждена.")
        self.assertIn("Независимость не подтверждена", self.cli("review"))
        self.cli("verdict", pair, "trial", "Повторить испытание.", expect=2)
        path = self.docs / "One.md"
        path.write_bytes(path.read_bytes() + b"\n")
        self.cli("refresh")
        self.assertFalse(self.load()["pairs"])
        self.cli("verdict", pair, "defer", "Уточнить", expect=2)
        self.seed("One")
        new = self.load()["pairs"][0]
        self.assertNotEqual(pair, new["id"])
        self.assertIsNone(new["decision"])
        self.assertTrue((self.out / "decisions" / (pair + ".json")).is_file())

    def test_stale_catalog_and_misplaced_card(self):
        entry = CONFIG["objects"]["anna-c1"]["cards"]["pie"]
        name = entry["source"].split(":")[0]
        shutil.copyfile(L.ROOT / name, self.root / name)
        self.assertIn("pie", S.catalog(self.root, "anna-c1", CONFIG)[0])
        (self.root / name).write_bytes(b"Changed")
        self.assertNotIn("pie", S.catalog(self.root, "anna-c1", CONFIG)[0])
        bad = json.loads(S.CONFIG.read_bytes())
        bad["objects"]["anna-c1"]["cards"]["pie"]["source"] = "Ork/HANDOFF.md:47"
        self.assertNotIn("pie", S.catalog(L.ROOT, "anna-c1", bad)[0])

    def anchor_fixture(self):
        config = json.loads(S.CONFIG.read_bytes())
        spec = config["objects"]["anna-c1"]
        rows = [
            "# Контроль",
            "В версии F6 не добавлять кривую.",
            "Проверено 54 отсчёта.",
        ]
        path = self.docs / "One.md"
        path.write_bytes("\n".join(rows).encode())
        spec["cards"] = {
            key: dict(
                spec["cards"][key],
                source=f"polyana/anna/c1/One.md:{n}",
                sha256=L.digest(path.read_bytes()),
                line_sha256=L.digest(rows[n - 1].encode()),
            )
            for key, n in (("f6", 2), ("skin_measured", 3))
        }
        return config, path, rows

    def test_move_updates_find_and_compare_without_writes(self):
        config, path, rows = self.anchor_fixture()
        original = L.encode(config)
        path.write_bytes(("\ufeffЗаголовок\r\n\r\n" + "\r\n".join(rows)).encode())
        before = self.snapshot()
        result = S.find(self.root, "anna-c1", "AnnaElf", config, Matcher(self.root))
        hit = next(r for r in result["hits"] if r["key"] == "anna-c1/f6")
        self.assertEqual(hit["source"], "polyana/anna/c1/One.md:4")
        self.assertEqual(hit["sha256"], L.digest(path.read_bytes()))
        pair = S.compare(self.root, ["anna-c1/f6", "anna-c1/skin_measured"], config)
        self.assertEqual(pair["sources"][1]["source"], "polyana/anna/c1/One.md:5")
        self.assertEqual(original, L.encode(config))
        self.assertEqual(before, self.snapshot())
        path.write_bytes(rows[1].encode())
        cards, _ = S.catalog(self.root, "anna-c1", config)
        self.assertEqual(cards["f6"]["source"], "polyana/anna/c1/One.md:1")

    def test_duplicate_even_at_original_position(self):
        config, path, rows = self.anchor_fixture()
        path.write_bytes(("\n".join(rows) + "\n  " + rows[1] + "  ").encode())
        cards, warnings = S.catalog(self.root, "anna-c1", config)
        self.assertEqual(set(cards), {"skin_measured"})
        self.assertIn("повторяется", warnings[0])
        with self.assertRaises(ValueError):
            S.compare(self.root, ["anna-c1/f6", "anna-c1/skin_measured"], config)

    def test_edit_deletion_and_copy_in_another_file(self):
        config, path, rows = self.anchor_fixture()
        (self.docs / "Two.md").write_bytes(path.read_bytes())
        for replacement in (
            "",
            rows[1].replace("не ", ""),
            rows[1].replace("F6", "F7"),
        ):
            with self.subTest(replacement=replacement):
                path.write_bytes("\n".join([rows[0], replacement, rows[2]]).encode())
                cards, warnings = S.catalog(self.root, "anna-c1", config)
                self.assertEqual(set(cards), {"skin_measured"})
                self.assertIn("изменён или удалён", warnings[0])
        path.write_bytes("\n".join(rows).encode())
        del config["objects"]["anna-c1"]["cards"]["f6"]["line_sha256"]
        self.assertNotIn("f6", S.catalog(self.root, "anna-c1", config)[0])

    def test_lexical_fallback_guard(self):
        self.seed("One")
        self.assertEqual(self.load()["search"], "только текст")
        path = self.out / "review.json"
        path.write_bytes(L.encode(dict(self.load(), search="локальная E5 и текст")))
        before = self.snapshot()
        self.cli("refresh", expect=2)
        self.assertEqual(before, self.snapshot())

    def test_duplicates_and_opposites(self):
        a, b = [
            {
                "run": name,
                "source": name,
                "quote_hash": name,
                "source_hash": name,
                "problem": "Отсутствует контрольная поза для проверки клипа.",
                "fix": fix,
                "check": "Выполнена повторная сверка данных.",
                "rule": "",
            }
            for name, fix in (("AA", "Добавить кривую."), ("BB", "Не добавить кривую."))
        ]
        matcher = Matcher(self.root)

        def pairs(row):
            return list(S.relations([a, row], matcher, "demo"))

        self.assertIn("различаются отрицания", pairs(b)[0]["flags"])
        for k in ("run", "quote_hash", "source_hash"):
            self.assertFalse(pairs(dict(b, **{k: a[k]})))


@unittest.skipUnless(
    (L.ROOT / "outputs/experience-lab/model").is_dir()
    and (L.ROOT / "Ork/HANDOFF.md").is_file(),
    "Нужны локальные материалы пилота Анны и орка",
)
class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matcher = Matcher(L.ROOT)

    def test_real_sources(self):
        for name, n in (("anna-c1", 8), ("ork", 5)):
            cards, warnings = S.catalog(L.ROOT, name, CONFIG)
            self.assertFalse(warnings)
            self.assertEqual(len(cards), n)
        data = S.review(L.ROOT, CONFIG, self.matcher)
        self.assertIsNotNone(self.matcher.model)
        self.assertEqual(len(data["records"]), 5)
        self.assertEqual(
            [p["status"] for p in data["proposals"]], ["нет доказанного выигрыша"]
        )
        for pair in data["pairs"]:
            self.assertNotEqual(
                set(pair["sources"]), set(data["proposals"][0]["evidence"])
            )

    def test_find_within_object(self):
        for query, key in (
            ("При прогоне пропущен LOD5, что с первым кадром?", "pie"),
            ("Для замера ширины оба кончика не влезли в кадр.", "frame"),
        ):
            data = S.find(L.ROOT, "anna-c1", query, CONFIG, self.matcher)
            self.assertIn("anna-c1/" + key, [h["key"] for h in data["hits"]])
        for obj, other in (("anna-c1", "Ork/"), ("ork", "polyana/")):
            data = S.find(
                L.ROOT,
                obj,
                "UV меняется плотность текстуры у орка и Анны",
                CONFIG,
                self.matcher,
            )
            self.assertTrue(data["hits"])
            self.assertFalse(any(h["source"].startswith(other) for h in data["hits"]))

    def test_transfer_requires_explicit_review(self):
        result = S.compare(L.ROOT, ["anna-c1/anna_uv", "ork/orc_uv"], CONFIG)
        self.assertTrue(result["review_only"])
        self.assertIn("object", result["different"])
        self.assertIn("method", result["different"])
        self.assertIn(
            "Независимый повтор не засчитан",
            S.compare(L.ROOT, ["ork/fusion", "ork/retold"], CONFIG)["result"],
        )
        self.assertIn(
            "polarity",
            S.compare(L.ROOT, ["anna-c1/honey", "anna-c1/f6"], CONFIG)["different"],
        )
        with self.assertRaises(ValueError):
            S.compare(L.ROOT, ["anna-c1/honey", "ork/art"], CONFIG)


if __name__ == "__main__":
    unittest.main(verbosity=2)
