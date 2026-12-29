"""Inventory a completed run and package only the builder, inputs and receipts."""

import hashlib
import zipfile
from pathlib import PurePosixPath, PureWindowsPath

from .common import HERE, read, require, sha
from .tooling import directory, load


def sources(repo=None):
    for name in ("tool_paths.py", "tools.json"):
        yield "versions/" + name, directory(repo) / name
    for path in [
        HERE.parent / "workshop.py",
        *sorted(HERE.glob("*.py")),
        *sorted(HERE.glob("*.json")),
        *sorted(HERE.glob("*.gd")),
        HERE / "gallery.html",
    ]:
        yield path.relative_to(HERE.parent).as_posix(), path


def revision(files=None, *, repo=None):
    """Generator identity. The mutable DI and tool registries are data.

    sources() still includes the exact ledger for a self-contained snapshot. Callers
    selecting DI data validate their own slots. Archived packs keep their original code.
    """
    digest = hashlib.sha256()
    for name, file in (sources(repo) if files is None else files):
        if name in ("equipment/items.json", "versions/tools.json"):
            continue
        digest.update((name + " " + sha(file) + "\n").encode())
    return digest.hexdigest()


def verify(root):
    root = root.resolve(strict=True)
    data = read(root / "report.json")
    require(data["files"], "empty manifest")
    for name, digest in data["files"].items():
        rel = PurePosixPath(name)
        require(
            not PureWindowsPath(name).anchor
            and ":" not in name
            and "\\" not in name
            and rel.as_posix() == name
            and ".." not in rel.parts,
            "unsafe file in manifest",
        )
        f = root / rel
        require(
            f.resolve(strict=True).is_relative_to(root) and f.is_file() and sha(f) == digest,
            "changed file " + name,
        )
    if "tool" in data:
        require("tool.json" in data["files"] and read(root / "tool.json") == data["tool"],
                "inconsistent tool passport")
    return data


def pack(root, destination, *, repo=None):
    summary = verify(root)
    require(summary["source_sha256"] == revision(repo=repo), "builder changed since this run")
    resolver = load(directory(repo))
    passport = summary["tool"]
    versions = resolver.validate(resolver.read(resolver.BOOK))["Sculta"]["versions"]
    require(passport["name"] == "Sculta" and passport["version"] in versions
            and versions[passport["version"]]["sha256"] == passport["sha256"],
            "unknown compiler in report")
    require(destination.suffix == ".zip", "expected .zip destination")
    files = dict(sources(repo))
    files["run/report.json"] = root / "report.json"
    for name in summary["files"]:
        if PurePosixPath(name).name in ("recipe.json", "input.json", "parts.json", "tool.json"):
            files["run/" + name] = root / name
    with zipfile.ZipFile(destination, "x") as archive:
        for name, path in sorted(files.items()):
            record = zipfile.ZipInfo(name)
            archive.writestr(record, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(destination) as archive:
        require(
            set(archive.namelist()) == set(files) and not archive.testzip(),
            "archive verification failed",
        )
        for name, path in files.items():
            require(archive.read(name) == path.read_bytes(), "archive entry mismatch " + name)
    return {"members": len(files), "sha256": sha(destination)}
