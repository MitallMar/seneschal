"""Проверки на искусственных ответах. В сеть не обращаются."""
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import nodes


class Versions(unittest.TestCase):
    def result(self, base, current, project="demo/repo", channel="release"):
        return check.compare(project, channel, base,
                             dict(draft=False, prerelease=False, tag_name=current, addon=current))[1]

    def test_numeric(self):
        self.assertEqual(self.result("v1.9.9", "v1.10.0"), "есть новее")
        self.assertEqual(self.result("1.2.0", "v1.2.0"), "совпадает")
        self.assertEqual(self.result("1.9", "1.5"), "проверить метку")
        self.assertEqual(self.result("1.1-beta", "1.2"), "проверить метку")
        self.assertEqual(self.result("1.1-beta", "1.1-beta"), "совпадает")
        self.assertEqual(self.result("2026.12.11", "2026.12.28.1", "hybridindie/godot-mcp"), "есть новее")
        self.assertEqual(self.result("2.3", "2.12", "ahujasid/blender-mcp", "blender-addon"),
                         "новее в исходниках")

    def test_release(self):
        for state in (dict(draft=True, prerelease=False), dict(draft=False, prerelease=True)):
            with self.assertRaises(ValueError):
                check.compare("demo/repo", "release", "1.1", dict(state, tag_name="1.2"))

    def test_source_of_node(self):
        data = dict(id="ComfyUI-Example", repository="https://github.com/Test/Tool.git",
                    latest_version={"version": "1.2"})
        channel = "node:ComfyUI-Example"
        self.assertTrue(check.address("Test/Tool", channel).endswith("/ComfyUI-Example"))
        self.assertEqual(check.compare("Test/Tool", channel, "1.1", data)[1], "есть новее")
        with self.assertRaises(ValueError):
            check.compare("Test/Else", channel, "1.1", data)
        with self.assertRaises(ValueError):
            check.compare("Test/Tool", "node:Other", "1.1", data)

    def test_extract_metadata(self):
        config = ('[project]\nname="Example"\nversion="1.2"\n'
                  'dependencies=["tool @ https://github.com/other/dependency"]\n'
                  '[project.urls]\nRepository="https://github.com/owner/example"')
        with patch.object(Path, "is_dir", return_value=False), patch.object(Path, "read_text", return_value=config):
            self.assertEqual(nodes.entry(Path("X")), ["X","owner/example","node:Example","1.2",""])

    def test_commit_is_not_release(self):
        sha = "a"*40
        self.assertEqual(check.compare("a/b", "5.9", sha, {"sha": "c"*40})[1], "другая ревизия")
        self.assertEqual(check.compare("a/b", "HEAD", sha, {"sha": sha})[1], "совпадает")
        self.assertTrue(check.address("a/b", "5.9").endswith("commits/5.9"))

    def test_only_selected_weights(self):
        rows = [["A","a/b","weight:models/a.bin","a"*64,""],
                ["B","a/b","weight:models/b.bin","b"*64,""]]
        source = {"id":"a/b","siblings":[{"rfilename":"models/a.bin","lfs":{"sha256":"a"*64}},
                                         {"rfilename":"models/b.bin","lfs":{"sha256":"c"*64}}]}
        calls = []
        def read(url):
            calls.append(url)
            return source
        self.assertEqual([x["status"] for x in check.check(rows, read)], ["совпадает", "файл изменился"])
        self.assertEqual(len(calls), 1)

    def test_error_is_unknown(self):
        for fn in (lambda url: {}, lambda url: (_ for _ in ()).throw(TimeoutError())):
            self.assertEqual(check.check([["A","a/b","release","1.1",""]], fn)[0]["status"], "нет подтверждения")

    def test_reject_unsafe_source(self):
        for source in ("a/b/c", "../b", "a/b?key", "https://example.com/demo/repo"):
            with self.assertRaises(ValueError):
                check.validate([["A",source,"release","1.0",""]])

    def test_catalog(self):
        data = check.validate(json.loads(check.CATALOG.read_text(encoding="utf-8")))
        self.assertTrue(all(not note or (check.CATALOG.parents[2] / note).is_file()
                            for _, _, _, _, note in data))
        self.assertEqual(len([r for r in data if r[1].startswith("Comfy-Org/Wan-")]), 5)


if __name__ == "__main__":
    unittest.main()
