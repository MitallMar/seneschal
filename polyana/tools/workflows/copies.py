"""Compare Git blobs and long Python functions without importing laboratory code."""

import ast
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXTENSIONS = {".py", ".gd", ".js", ".ps1", ".gdshader"}


def zone(path):
    parts = path.split("/")
    return (
        parts[3]
        if path.startswith("polyana/codex-skills/packages/")
        else "/".join(parts[1:3])
    )


def distinct(groups):
    return [paths for paths in groups.values() if len({zone(p) for p in paths}) > 1]


def inspect(revision):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)

    sha = (
        git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}")
        .decode()
        .strip()
    )
    blobs = defaultdict(list)
    functions = defaultdict(list)
    sources = {}
    for entry in git("ls-tree", "-rz", sha, "polyana").split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)
        path = raw.decode()
        if Path(path).suffix not in EXTENSIONS:
            continue
        oid = meta.split()[2].decode()
        blobs[oid].append(path)
        if path.endswith(".py") and path.startswith(
            (
                "polyana/ustye/",
                "polyana/codex-skills/packages/",
                "polyana/tools/capture01/",
            )
        ):
            sources[path] = oid
    print(sha, sum(map(len, blobs.values())), "files")
    for group in distinct(blobs):
        print("BLOB", *group)
    print("BLOB groups", len(distinct(blobs)))
    # Batch over committed sources only. Keep the Git process independent of worktree edits.
    batch = subprocess.check_output(
        ["git", "cat-file", "--batch"],
        cwd=ROOT,
        input="".join(oid + "\n" for oid in sources.values()).encode(),
    )
    pos = 0
    for path, oid in sources.items():
        end = batch.index(b"\n", pos)
        actual, kind, size = batch[pos:end].split()
        if actual.decode() != oid or kind != b"blob":
            raise ValueError(path)
        pos = end + 1
        tree = ast.parse(
            batch[pos : pos + int(size)].decode("utf-8-sig"), filename=path
        )
        pos += int(size) + 1
        for f in ast.walk(tree):
            if isinstance(f, ast.FunctionDef) and f.end_lineno - f.lineno >= 14:
                functions[ast.dump(f)].append(path + ":" + str(f.lineno))
    counts = Counter()
    for group in distinct(functions):
        counts[tuple(sorted({zone(p) for p in group}))] += 1
        if "--all" in sys.argv:
            print("AST", *group)
    print(len(sources), "Python files", sum(counts.values()), "AST groups")
    for keys, n in counts.most_common():
        print(n, *keys)


if __name__ == "__main__":
    inspect(next((s for s in sys.argv[1:] if s != "--all"), "HEAD"))
