"""Inventory selected files or trees under a root. Never modifies project files."""

import argparse
import hashlib
import json
import stat
from pathlib import Path


def inventory(root, paths, original=None):
    if not root.is_dir() or not paths:
        raise ValueError("Empty selection or invalid root")
    result = {}

    def visit(path):
        info = path.lstat()
        if (
            path.is_symlink()
            or getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"Linked path: {path}")
        if path.is_dir():
            for child in sorted(path.iterdir()):
                visit(child)
        elif path.is_file():
            rel = path.relative_to(root)
            if (
                original
                and (original / rel).is_file()
                and (original / rel).samefile(path)
            ):
                raise ValueError(f"Shared source file: {rel}")
            if info.st_nlink != 1:
                raise ValueError(f"Hard linked file: {rel}")
            with path.open("rb") as f:
                result[rel.as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
            if path.stat().st_mtime_ns != info.st_mtime_ns:
                raise ValueError(f"Changed during read: {path}")
        else:
            raise ValueError(f"Not a regular file: {path}")

    for name in paths:
        part = Path(name)
        if part.anchor or ".." in part.parts:
            raise ValueError(name)
        path = root / part
        for parent in path.parents:
            if parent == root or path == root:
                break
            if (
                parent.is_symlink()
                or getattr(parent.lstat(), "st_file_attributes", 0)
                & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ValueError(f"Linked ancestor: {parent}")
        visit(path)
    if not result:
        raise ValueError("No files")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["record", "verify", "copy"])
    cli.add_argument("root", type=Path)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("paths", nargs="*")
    a = cli.parse_args()
    root = a.root.resolve(strict=True)
    file = a.manifest.resolve()
    if file.is_relative_to(root):
        cli.error("Use an external manifest")
    if a.mode == "record":
        files = inventory(root, a.paths)
        with file.open("x", encoding="utf-8") as f:
            json.dump(
                {"source": str(root), "paths": a.paths, "sha256": files},
                f,
                indent=2,
                ensure_ascii=False,
            )
        print("recorded", len(files))
    else:
        if a.paths:
            cli.error("Use manifest selection")
        data = json.loads(file.read_text(encoding="utf-8-sig"))
        source = Path(data["source"]).resolve(strict=True)
        if a.mode == "verify" and not source.samefile(root):
            cli.error("Use verify only on original")
        if a.mode == "copy" and (
            root.is_relative_to(source) or source.is_relative_to(root)
        ):
            cli.error("Need independent directories")
        old = data["sha256"]
        new = inventory(root, data["paths"], source if a.mode == "copy" else None)
        diff = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
        print(json.dumps({"files": len(new), "differences": diff}, ensure_ascii=False))
        raise SystemExit(int(bool(diff)))
