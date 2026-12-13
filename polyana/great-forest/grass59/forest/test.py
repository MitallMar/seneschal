import sys, time, json, shutil
from control import run, work, Path, forest


def test(tag, area, film):
    out = work / tag
    prof = Path(forest.PROJECT).parent / "Saved/Profiling"
    files = set(prof.rglob("*.csv"))
    assert not out.exists()
    src = "".join(
        Path(n + ".py").read_text(encoding="utf-8-sig") + "\n"
        for n in ("models", "route")
    )
    print(run(src + f"begin({tag!r},{area!r},{film!r})\n'start'"), flush=True)
    for i in range(225):
        if (out / "error.txt").exists():
            raise RuntimeError((out / "error.txt").read_text())
        if (out / "frames.json").exists():
            break
        time.sleep(1)
    rows = json.loads((out / "frames.json").read_text())
    time.sleep(2)
    for f in sorted(set(prof.rglob("*.csv")) - files):
        if f.name.startswith(("Profile(", "VSMStats(")):
            shutil.copyfile(f, out / f.name)
    print(
        tag, len(rows), sum(r[2] for r in rows), rows[125], len(list(out.glob("*.png")))
    )
    if area and tag == "after1":
        logs = sorted(out.glob("VSMStats*.csv"))
        assert len(logs) in (4, 5)
        assert len(logs[0].read_text().splitlines()) >= 101
        return
    assert len(list(out.glob("*.csv"))) == (2 if tag.startswith("play") else 6)
    if film:
        assert len(list(out.glob("*.png"))) == (45 if tag.startswith("play") else 135)


if __name__ == "__main__":
    test(sys.argv[1], sys.argv[2] == "area", "--stats" not in sys.argv)
