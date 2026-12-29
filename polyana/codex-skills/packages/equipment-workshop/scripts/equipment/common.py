"""Shared file and numeric invariants. No registry or DCC dependencies."""

import hashlib
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
SUFFIXES = ("", "_lod")


def __getattr__(name):
    # Older standalone generators import these paths. Data-only commands need no installation.
    if name in ("SCULTA", "FROZEN_SCULTA"):
        from .tooling import select

        return select("current" if name == "SCULTA" else "legacy").path
    raise AttributeError(name)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def numeric(value, key, low, high, *, integer=False):
    require(
        type(value) in ((int,) if integer else (int, float))
        and low <= value <= high
        and math.isfinite(value),
        f"{key} must be {'an integer' if integer else 'finite'} in [{low}, {high}]",
    )
    return value


def identifier(name):
    require(
        isinstance(name, str) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,31}", name),
        f"invalid part name {name!r}",
    )
    return name


def keys(row, required, optional=()):
    require(isinstance(row, dict), "expected an object")
    missing = set(required) - row.keys()
    extra = row.keys() - set(required) - set(optional)
    require(not missing and not extra, f"missing {sorted(missing)}, unexpected {sorted(extra)}")


def pairs(items):
    result = dict(items)
    require(len(items) == len(result), "duplicate JSON key")
    return result


def nonfinite(value):
    raise ValueError(f"non-finite number {value}")


def read(path):
    return json.loads(
        Path(path).read_text("utf-8-sig"), object_pairs_hook=pairs, parse_constant=nonfinite
    )


def save(path, data):
    with Path(path).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False, indent=2)
        f.write("\n")


def fresh(path):
    path = Path(path).absolute()
    require(not path.exists() and not path.is_symlink(), f"output already exists: {path}")
    path.mkdir(parents=True, exist_ok=False)
    return path
