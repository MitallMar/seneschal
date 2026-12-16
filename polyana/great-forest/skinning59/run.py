"""Run one guarded step or a sequence of checks in a dedicated Forest59 editor."""

import json, re, sys, time, shutil, subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from control import run, work, forest


def invoke(*names, tail=""):
    return run(
        "\n".join(
            (work / f"{f}.py").read_text(encoding="utf-8-sig")
            for f in ("qa", "state", *names)
        )
        + "\n"
        + tail
    )


def wait_for(folder, end):
    for _ in range(600):
        if (folder / "error.txt").exists():
            raise RuntimeError((folder / "error.txt").read_text())
        if (folder / end).exists():
            time.sleep(3)
            return
        time.sleep(1)
    raise TimeoutError(folder)


def main(task, *modes):
    if task in ("fade", "restore"):
        print(invoke(task))
        return
    if task == "defrag":
        print(invoke("defrag"))
        return
    if task == "state":
        print(invoke())
        return
    if task == "audit":
        assert json.loads(invoke())[0] == 779
        print(invoke("layers"))
        print(invoke("trees"))
        subprocess.run([sys.executable, str(work / "match.py")], check=True)
        return
    if task in ("off", "on"):
        if task == "off":
            main("audit")
        print(invoke(task))
        time.sleep(3)
        s = json.loads(invoke())
        assert s[0] == (779 if task == "on" else 0), s
        print(s)
        return
    assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", task) and modes
    dest = work / task
    dest.mkdir()
    csv = Path(forest.PROJECT).parent / "Saved/Profiling/CSV"
    for mode in modes:
        assert mode in ("pie", "pose", "film", "viewport", "hazel")
        name = "play" if mode == "pie" else mode
        fn = "movie" if mode == "film" else name
        before = set(csv.glob("Profile*.csv"))
        print(invoke("tele", name, tail=f"{fn}('{task}/{mode}')\n'start'"), flush=True)
        wait_for(dest / mode, "done" if mode == "film" else "rows.json")
        print(mode, invoke(), flush=True)
        for f in set(csv.glob("Profile*.csv")) - before:
            shutil.copyfile(f, dest / f.name)
        if mode == "film":
            assert len(list((dest / mode).glob("*.png"))) == 1364


if __name__ == "__main__":
    main(*sys.argv[1:])
