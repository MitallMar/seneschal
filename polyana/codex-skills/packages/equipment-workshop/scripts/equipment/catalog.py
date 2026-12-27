"""Read-only adapter to the project DI catalogue. Archives supply data only."""

import sys
import zipfile
from pathlib import Path

from .common import read, require, sha


def project(path=None):
    roots = (
        [Path(path).resolve()]
        if path
        else [Path.cwd(), *Path.cwd().parents, *Path(__file__).resolve().parents]
    )
    for root in roots:
        lib = root / "polyana/ustye/library"
        if (lib / "registry.py").is_file() and (lib / "catalog").is_dir():
            return root
    raise ValueError("use --repo to locate the Seneschal project")


class Catalog:
    def __init__(self, repo=None, art=None):
        self.root = project(repo)
        directory = self.root / "polyana/ustye/library"
        sys.path.insert(0, str(directory))
        try:
            import registry
        finally:
            sys.path.pop(0)
        require(
            Path(registry.__file__).resolve() == directory / "registry.py",
            "unexpected registry module",
        )
        self.registry = registry
        self.cards = registry.read_catalog(directory / "catalog")
        self.art = (art or registry.DEFAULT_ART).resolve()
        self.pending = registry.pending(self.art)
        self.inputs = {}

    def resolve(self, ref):
        card, version = self.registry.resolve(self.cards, ref)
        return card["id"] + "@" + version["rev"], version

    def file(self, ref, key):
        ref, v = self.resolve(ref)
        slot = self.registry.slot(v, key)
        rel = slot["path"]
        require(rel.casefold() not in self.pending, "pending cleanup: " + ref + "/" + key)
        path = self.registry.local_file(self.art, rel)
        require(sha(path) == slot["sha256"], "SHA-256 mismatch: " + ref + "/" + key)
        self.inputs[ref + "/" + key] = slot["sha256"]
        return path

    def data(self, ref, member):
        # Never unpack paths or execute the archived scripts.
        require(
            member in {"trophy02/horn.npz", "data/horn.npz", "data/pattern.json"},
            "unsupported archive member",
        )
        with zipfile.ZipFile(self.file(ref, "code")) as archive:
            require(archive.namelist().count(member) == 1, "missing or duplicate member " + member)
            return archive.read(member)

    def rig(self, ref):
        ref, _ = self.resolve(ref if "@" in ref else ref + "@rig01")
        require(ref in {f"DI-{i:04d}@rig01" for i in range(43, 49)}, "expected DI-0043–0048@rig01")
        bind = read(self.file(ref, "bind"))
        require(bind["fps"] == 60, "unexpected fps")
        return ref, bind

    def copy(self, ref, slot, dest):
        src = self.file(ref, slot)
        with dest.open("xb") as f:
            f.write(src.read_bytes())
        require(sha(dest) == sha(src), "copy differs from " + ref + "/" + slot)
