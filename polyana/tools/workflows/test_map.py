"""Offline routing, reference and negative checks."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import map as routes

TEXT = (routes.HERE / "MAP.md").read_text(encoding="utf-8")


class MapTests(unittest.TestCase):
    def setUp(self):
        self.cards, self.trails = routes.read_map(TEXT)

    def test_examples(self):
        for query, want in [
            ("кузнец", "anatomy"),
            ("мокап косоходов", "mocap"),
            ("проверка видео", "video"),
            ("контроль сохранности моделей", "integrity"),
            ("контроль автономной работы DeepSeek", "autonomy"),
            ("перенос движения", "transfer"),
            ("наруч орка", "fit"),
            ("отделка крой", "recheck"),
            ("Генератор путей", "layers"),
            ("регрессия", "trial"),
            ("DI-0005", "asset"),
            ("рукоять DT-0001", "parts"),
            ("контакт лапа", "action"),
            ("камеры", "camera"),
            ("Анна морф маска", "wardrobe"),
            ("пиксель PNG", "camera"),
            ("синхронизация навыков", "sync"),
            ("весы несуществующего опыта", None),
        ]:
            with self.subTest(query=query):
                result = routes.find(self.cards, query)
                self.assertEqual(result[0]["key"] if result else None, want)

    def test_broken_metadata(self):
        for old, new in [
            ('id="sync"', 'id="fit"'),
            ("(#family)", "(#typo)"),
            ("[Семейство](#family)", "[Семейство](#game)"),
            ("Взять —", "Удалено —"),
            ("[Найти готовую деталь DT](#parts)", "[Другая задача](#parts)"),
        ]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                routes.read_map(TEXT.replace(old, new, 1))

    def test_missing_source(self):
        self.cards["asset"]["links"] = [("нет", "../../ustye/missing-document.md")]
        with self.assertRaisesRegex(ValueError, "missing-document"):
            routes.inventory(self.cards)

    def test_foreign_source(self):
        self.cards["asset"]["links"] = [("нет", "../../../../outside.md")]
        with self.assertRaisesRegex(ValueError, "outside"):
            routes.inventory(self.cards)

    def test_wrong_revision(self):
        self.cards["asset"]["links"] = [("нет", routes.PREFIX + "HEAD/README.md")]
        with self.assertRaisesRegex(ValueError, "HEAD"):
            routes.inventory(self.cards)

    def test_coverage(self):
        with (
            patch.object(routes, "git", return_value=""),
            self.assertRaises(ValueError),
        ):
            routes.inventory(self.cards)
        local = {
            k: dict(c, links=[(a, b) for a, b in c["links"] if b.startswith("../../")])
            for k, c in self.cards.items()
        }
        routes.inventory(local)
        for omit in ("ustye", "skills"):
            without = (
                "ustye/axe01/README.md"
                if omit == "ustye"
                else "skill-quality-audit/SKILL.md"
            )
            reduced = {
                k: dict(
                    c, links=[(a, b) for a, b in c["links"] if not b.endswith(without)]
                )
                for k, c in local.items()
            }
            with self.assertRaisesRegex(ValueError, "Вне карты"):
                routes.inventory(reduced)


if __name__ == "__main__":
    unittest.main(verbosity=2)
