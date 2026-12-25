"""Проверки экспорта на вымышленных записях, без чтения местного реестра."""
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock


def entry(num, note=""):
    key = f"00000000-{num:04x}-0000-0000-000000000000"
    return (f"### [Новая тема {num}](codex://threads/{key})\n\n"
            "- **Суть** Проба.\n- **Ключи** учёт\n- **История** Старое название." + note)


class CatalogTest(unittest.TestCase):
    def setUp(self):
        api = runpy.run_path(str(Path(__file__).with_name("search.py")))
        self.export = api["export_catalog"]
        self.read = api["read_cards"]
        self.pattern = api["PUBLIC"]
        self.file = Mock()
        self.export.__globals__["CATALOG"] = self.file

    def test_public_and_local(self):
        source = [("Тема", entry(1, "\n- **Локально** https://example.invalid/original")),
                  ("Тема", entry(2)), ("Тема", entry(3, " Только локально.")),
                  ("Без раздела", entry(4)), ("Только локально", entry(5))]
        self.assertEqual(self.export(source), 2)
        text = self.file.write_text.call_args.args[0]
        self.assertNotRegex(text, r"(?i)локально|https:|codex:|Новая тема [345]")
        self.assertIn("Старое название", text)
        cards = list(self.read(text, self.pattern))
        self.assertEqual(len(cards), 2)
        codes = [self.pattern.fullmatch(c.splitlines()[0])[2] for _, c in cards]
        self.assertEqual(len(set(codes)), 2)
        self.assertTrue(all(len(c) > 8 for c in codes))

    def test_block_sensitive_export(self):
        for item in [" https://example.invalid/", " user@example.invalid",
                     " " + "-".join("0" * n for n in (8, 4, 4, 4, 12)), " C:/private"]:
            with self.assertRaises(ValueError):
                self.export([("Тема", entry(1, item))])
        with self.assertRaises(ValueError):
            self.export([("Без раздела", entry(1))])
        self.file.write_text.assert_not_called()


if __name__ == "__main__":
    unittest.main()
