"""Серии PIE. Перед началом вывести окно полигона на передний план."""

import sys, subprocess, time, shutil, json
from client import WORK, PROJECT, Path

prof = Path(PROJECT).parent / "Saved/Profiling"


def take(mode, tag, film):
    out = WORK / (tag + mode)
    before = set(prof.rglob("*.csv"))
    command = f"start({mode!r},{tag!r},{film!r})\n'start'\n"
    subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "client.py", "take.py"],
        input=command,
        text=True,
        check=True,
    )
    for i in range(260):
        time.sleep(0.5)
        if (out / "error.txt").exists():
            raise RuntimeError((out / "error.txt").read_text())
        if (out / "frames.json").exists():
            break
    frames = json.loads((out / "frames.json").read_text())
    time.sleep(1)
    print(
        tag,
        mode,
        len(frames),
        sum(r[2] for r in frames),
        frames[90],
        frames[210],
        flush=True,
    )
    if tag.startswith("mask"):
        assert len(list(out.glob("*.png"))) == 8
    elif film:
        assert len(list(out.glob("*.png"))) == 121
    else:
        for f in sorted(set(prof.rglob("*.csv")) - before):
            print(f.name, f.stat().st_size, flush=True)
            shutil.copyfile(f, out / f.name)
        assert len(list(out.glob("*.csv"))) == 4


if __name__ == "__main__":
    for m in sys.argv[2:]:
        take(m, sys.argv[1], sys.argv[1].startswith("movie"))
