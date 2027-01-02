"""Offline checks with synthetic assets, metadata and an isolated queue."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import reuse


class Lookups(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.queue = self.root / "sample.sqlite"
        c = sqlite3.connect(self.queue)
        c.execute("CREATE TABLE files (path TEXT,status TEXT)")
        c.commit()
        c.close()
        self.file = self.root / "engine"
        self.file.write_bytes(b"sample")
        self.lib = self.root / "packages"
        self.lib.mkdir()
        (self.lib/"skip.pth").write_text("import sys; sys.exit(71)\n",encoding="utf-8")
        self.package("example_lib","2.1.0+build")
        main = dict(id="sample",title="Тест ёлки",kind="tool",root="home",
                    path="engine",use="Осмотр",probe="Открыть файл",tags="пример",
                    sha256=hashlib.sha256(b"sample").hexdigest())
        py = dict(main,id="py",title="Interpreter",kind="python",
                  python="3.12.10",sites=[["home","packages"]])
        self.obj = dict(version=1,queue=str(self.queue),roots={"home":str(self.root)},items=[main,py])
        self.registry = self.root / "registry.json"
        self.write()

    def package(self,name,version):
        root = self.lib / (name+"-"+version+".dist-info")
        root.mkdir()
        (root/"METADATA").write_text(f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\n\n",encoding="utf-8")

    def write(self):
        self.registry.write_text(json.dumps(self.obj),encoding="utf-8")

    def run_query(self,mode,*terms,python=None):
        args = argparse.Namespace(registry=self.registry,mode=mode,terms=terms,
                                  python=python,verify=True,kind=None)
        return reuse.search(args)

    def test_exact_environment(self):
        matched=self.run_query("env","example-lib==2.1.0+build",python="3.12")
        self.assertEqual(matched[0]["packages"],{"example-lib":"2.1.0+build"})
        self.assertEqual(matched[0]["status"],"найден")

    def test_incompatible(self):
        self.assertFalse(self.run_query("env","example.lib==2.0"))
        self.assertFalse(self.run_query("env","example_lib","missing"))
        self.assertFalse(self.run_query("env","example_lib",python="3.1"))

    def test_ambiguous(self):
        self.package("example_lib","3.0")
        self.assertFalse(self.run_query("env","example_lib"))

    def test_invalid_request(self):
        for text in ("torch>=2","pkg==","--upgrade","file:///tmp/x"):
            with self.assertRaises(ValueError):
                self.run_query("env",text)

    def test_cyrillic(self):
        self.assertEqual([r["id"] for r in self.run_query("find","ЕЛКИ","пример")],["sample"])

    def test_closed_and_cancelled(self):
        db=sqlite3.connect(self.queue)
        try:
            for status in ("pending","deleting","cancelled"):
                db.execute("DELETE FROM files")
                db.execute("INSERT INTO files VALUES (?,?)",(str(self.file),status))
                db.commit()
                self.assertEqual(bool(self.run_query("env","example-lib")),status=="cancelled")
        finally:
            db.close()

    def test_queue_unavailable(self):
        self.obj["queue"]=str(self.root/"missing.db")
        self.write()
        self.assertEqual(self.run_query("find","ёлки")[0]["status"],"очередь неизвестна")

    def test_substitution(self):
        self.file.write_bytes(b"different")
        self.assertIn("изменилась",self.run_query("find","ёлки")[0]["status"])

    def test_added_entry(self):
        folder=self.root/"entries"
        folder.mkdir()
        extra = dict(self.obj["items"][0],id="second",title="Новая установка")
        new=folder/"second.json"
        new.write_text(json.dumps(extra),encoding="utf-8")
        self.assertEqual(len(self.run_query("find","установка")),1)
        extra["id"]="sample"
        new.write_text(json.dumps(extra),encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_query("check")

    def test_paths(self):
        self.obj["items"][0]["path"]="../outside"
        self.write()
        with self.assertRaises(ValueError):
            self.run_query("check")


if __name__=="__main__":
    unittest.main()
