from control import run, work, Path, forest
import time, sys, shutil


def paired(tag, order, passes):
    out = work / tag
    prof = Path(forest.PROJECT).parent / "Saved/Profiling/CSV"
    before = set(prof.glob("Profile*.csv"))
    plan = [(m, int(v)) for m, v in order.split(",")]
    assert not out.exists() and (plan[-1][0] == "A" or tag.startswith("m"))
    src = "".join(
        Path(n + ".py").read_text(encoding="utf-8-sig") + "\n"
        for n in ("route", "rings", "pair")
    )
    print(run(src + f"compare({tag!r},{plan!r},{passes!r})\n'start'"), flush=True)
    for i in range(610):
        if (out / "error.txt").exists():
            raise RuntimeError((out / "error.txt").read_text())
        if (out / "frames.json").exists():
            break
        time.sleep(1)
    assert (out / "frames.json").exists()
    time.sleep(2)
    files = sorted(set(prof.glob("Profile*.csv")) - before)
    assert len(files) == len(plan)
    for f in files:
        shutil.copyfile(f, out / f.name)
    print(tag, len(files))


if __name__ == "__main__":
    paired(sys.argv[1], sys.argv[2], "--plain" not in sys.argv)
