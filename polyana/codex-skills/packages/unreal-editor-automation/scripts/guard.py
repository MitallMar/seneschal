"""Call require_copy from the UE worker before loading or mutating assets."""

import re
import stat
from pathlib import Path


def separate(source, project):
    a, b = Path(source), Path(project)
    for p in (a, b):
        if not p.is_absolute() or not p.is_file() or p.suffix.lower() != ".uproject":
            raise ValueError(f"Expected absolute .uproject file: {p}")
    a, b = a.resolve(strict=True), b.resolve(strict=True)
    if (
        a.samefile(b)
        or a.parent.is_relative_to(b.parent)
        or b.parent.is_relative_to(a.parent)
    ):
        raise ValueError("Source and destination must be separate projects")
    if len(list(b.parent.glob("*.uproject"))) != 1:
        raise ValueError("Ambiguous target directory")
    return b


def require_copy(source, project, version, prefix, packages):
    import unreal as u

    target = separate(source, project)
    actual = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve(
        strict=True
    )
    engine = u.SystemLibrary.get_engine_version()
    if (
        not actual.samefile(target.parent)
        or not re.fullmatch(r"[0-9]+\.[0-9]+", version)
        or not engine.startswith(version + ".")
    ):
        raise RuntimeError(f"Wrong project or engine: {actual} {engine}")
    valid = r"/Game(?:/[\w-]+)+"
    if (
        not re.fullmatch(valid, prefix)
        or not isinstance(packages, (list, tuple))
        or not packages
    ):
        raise ValueError("Use a scoped /Game/subfolder and explicit packages")
    for package in packages:
        if not re.fullmatch(valid, package) or not package.startswith(prefix + "/"):
            raise ValueError(f"Outside approved scope: {package}")
        file = actual / "Content" / (package[6:] + ".uasset")
        for p in (file, *file.parents):
            if p == actual:
                break
            if p.is_symlink():
                raise RuntimeError(f"Symbolic link: {p}")
            if p.exists():
                info = p.stat()
                if getattr(
                    info, "st_file_attributes", 0
                ) & stat.FILE_ATTRIBUTE_REPARSE_POINT or (
                    p.is_file() and info.st_nlink != 1
                ):
                    raise RuntimeError(f"Linked path: {p}")
        if not file.resolve().is_relative_to(actual):
            raise RuntimeError(f"Escaped project: {file}")
    return str(target), engine, list(packages)
