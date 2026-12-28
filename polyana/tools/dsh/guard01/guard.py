"""Local verification boundary for small, isolated technical jobs. No agent calls."""

import hashlib
import json
import os
import stat
from pathlib import Path


class Stop(RuntimeError):
    """Stop the run. Never send these diagnostics to the worker automatically."""


def require(condition, reason):
    if not condition:
        raise Stop(reason)


def physical(path):
    path = Path(path).absolute()
    for part in [*reversed(path.parents), path]:
        st = part.lstat()
        require(
            not stat.S_ISLNK(st.st_mode)
            and not getattr(st, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "linked path",
        )
    require(path.resolve(strict=True) == path, "indirect path")
    return path


def stamp(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_nlink


def file_bytes(p, limit):
    s = p.lstat()
    require(
        stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_size <= limit,
        "type, hardlink or size",
    )
    with p.open("rb") as f:
        require(stamp(os.fstat(f.fileno())) == stamp(s), "changed before read")
        data = f.read(limit + 1)
        require(
            len(data) == s.st_size and stamp(os.fstat(f.fileno())) == stamp(s),
            "changed during read",
        )
    require(stamp(p.lstat()) == stamp(s), "changed after read")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def scan(root, limits=None):
    """Inventory relative paths, including empty directories. Reject unreadable trees."""
    root = physical(root)
    limits = limits or {}
    files = {}
    seen = set()
    total = 0

    def visit(folder, level):
        nonlocal total
        require(level <= 16, "depth limit")
        for p in folder.iterdir():
            require(len(files) < 1024, "entry limit")
            physical(p)
            rel = p.relative_to(root).as_posix()
            require(rel.casefold() not in seen, "case collision")
            seen.add(rel.casefold())
            if stat.S_ISDIR(p.lstat().st_mode):
                require(rel not in limits, "directory in place of output")
                files[rel] = None
                visit(p, level + 1)
            else:
                data = file_bytes(p, limits.get(rel, 4_000_000))
                total += len(data)
                require(total <= 32_000_000, "total byte limit")
                files[rel] = digest(data)

    visit(root, 1)
    return files


def delta(a, b):
    return {
        "created": sorted(b.keys() - a.keys()),
        "removed": sorted(a.keys() - b.keys()),
        "modified": sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
    }


def copy_checked(src, dst, manifest):
    """Create a new tree exclusively. No in-place repair or recursive deletion."""
    physical(dst.parent)
    require(not dst.exists() and not dst.is_symlink(), "destination exists")
    dst.mkdir()
    for rel, value in sorted(manifest.items()):
        p = src / rel
        physical(p)
        dest = dst / rel
        if value is None:
            dest.mkdir()
        else:
            data = file_bytes(p, 4_000_000)
            require(digest(data) == value, "changed during copy")
            with dest.open("xb") as f:
                f.write(data)
    require(scan(dst) == manifest, "copy mismatch")


def save(path, doc):
    raw = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    with path.open("x", encoding="utf-8") as fp:
        fp.write(raw + "\n")


def separate(*paths):
    roots = [p.resolve() for p in paths]
    for i, p in enumerate(roots):
        for other in roots[:i]:
            require(
                not (p.is_relative_to(other) or other.is_relative_to(p)),
                "overlapping roots",
            )


class Boundary:
    def __init__(self, source, worker, vault, *, create, edit):
        self.source, self.worker, self.vault = map(physical, [source, worker, vault])
        separate(self.source, self.worker, self.vault)
        self.create = dict(create)
        self.edit = dict(edit)
        self.limits = {**create, **edit}
        require(
            self.limits and len(self.limits) == len(create) + len(edit),
            "conflicting rules",
        )
        for key, size in self.limits.items():
            parts = key.split("/")
            require(
                all(
                    part
                    and part not in {".", ".."}
                    and not part.endswith((".", " "))
                    and not any(c in part for c in "\\:")
                    for part in parts
                ),
                "invalid output path",
            )
            require(type(size) is int and 0 < size <= 4_000_000, "invalid byte limit")
        require(
            len({k.casefold() for k in self.limits}) == len(self.limits),
            "output collision",
        )
        self.original = scan(self.source)
        self.initial = scan(self.worker, self.limits)
        require(
            not {k.casefold() for k in self.initial} & {k.casefold() for k in create},
            "output already exists",
        )
        require(all(self.initial.get(k) for k in edit), "missing edit input")
        for rel in create:
            parent = Path(rel).parent.as_posix()
            require(
                parent == "."
                or (parent in self.initial and self.initial[parent] is None),
                "missing parent",
            )
        copy_checked(self.worker, self.vault / "base", self.initial)
        copy_checked(self.source, self.vault / "source", self.original)
        self.manifest = {
            "source": self.original,
            "worker": self.initial,
            "create": create,
            "edit": edit,
        }
        save(self.vault / "manifest.json", self.manifest)
        self.seal = digest((self.vault / "manifest.json").read_bytes())
        self.history = {}
        self.last = self.initial
        self.checkpoint()

    def checkpoint(self):
        require(
            digest(file_bytes(physical(self.vault / "manifest.json"), 4_000_000))
            == self.seal,
            "manifest drift",
        )
        require(
            scan(self.vault / "base") == self.initial
            and scan(self.vault / "source") == self.original,
            "backup drift",
        )
        require(scan(self.source) == self.original, "source drift")
        for path, files in self.history.items():
            require(scan(path) == files, "review drift")
        require(
            scan(self.worker, self.limits) == self.last, "worker drift between turns"
        )

    def collect(self, turn):
        after = scan(self.worker, self.limits)
        diff = delta(self.initial, after)
        save(
            self.vault / f"diff-{turn}.json",
            {"base": diff, "previous": delta(self.last, after)},
        )
        require(
            not diff["removed"]
            and set(diff["modified"]) <= self.edit.keys()
            and set(diff["created"]) <= self.create.keys(),
            "unplanned change",
        )
        self.last = after
        self.checkpoint()
        # Preserve partial attempts too. Incomplete results cannot enter the judge.
        complete = self.limits.keys() <= after.keys()
        chosen = {k: after[k] for k in self.limits if k in after}
        for k in list(chosen):
            for parent in Path(k).parents:
                if parent != Path("."):
                    chosen[parent.as_posix()] = None
        stage = self.vault / f"review-{turn}"
        copy_checked(self.worker, stage, chosen)
        self.history[stage] = chosen
        self.checkpoint()
        return stage if complete else None

    def recover(self, destination):
        """Recreate the original worker in a new location, retaining failed evidence."""
        destination = Path(destination).absolute()
        separate(self.source, self.worker, self.vault, destination)
        require(scan(self.vault / "base") == self.initial, "backup drift")
        copy_checked(self.vault / "base", destination, self.initial)
        require(scan(destination) == self.initial, "recovery mismatch")
