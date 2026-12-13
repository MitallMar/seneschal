"""До запуска леса. Исходные пакеты и карта на диске только для чтения."""

from pathlib import Path
import hashlib, json, shutil, sys

work = Path("C:/Polyana/_work/GrassMain59_1312")
content = Path("C:/Polyana/Unreal/Forest59_1212/Content")
lab = Path("C:/Polyana/_work/Grass59_1312")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snapshot():
    known = json.loads((lab / "packages.json").read_text())
    for name, h in known.items():
        assert sha(content / (name + ".uasset")) == h, name
    assert len(known) == 33
    paths = [k + ".uasset" for k in known] + ["Polyana/Maps/L_TerrainTest.umap"]
    work.mkdir()
    original = {}
    for rel in paths:
        f = content / rel
        dest = work / "backup" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
        assert not dest.samefile(f) and sha(f) == sha(dest)
        original[rel] = sha(f)
    (work / "original.json").write_text(json.dumps(original, indent=2))
    print("verified", len(original), original[paths[-1]])


def compare():
    old = json.loads((work / "original.json").read_text())
    assert all(sha(work / "backup" / p) == v for p, v in old.items())
    changed = [p for p, v in old.items() if sha(content / p) != v]
    if (work / "cells.json").exists():
        cells = json.loads((work / "cells.json").read_text())
        assert len(cells) == 100 and all(
            sha(content / rel) == h for rel, h in cells.items()
        )
        print("checked", len(cells), "PCG packages")
    print("changed", len(changed), [Path(p).stem for p in changed])
    assert set(Path(p).stem for p in changed) <= {
        "SM_tefocd1r_Var" + k for k in "ACDEH"
    } | {"MI_tefocd1r", "MI_tefocd1r_Billboard"}


if __name__ == "__main__":
    {"snapshot": snapshot, "compare": compare}[sys.argv[1]]()
