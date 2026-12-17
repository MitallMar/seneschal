import sys, time, shutil, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from control import run, work, forest

tag, frames, *args = sys.argv[1:]
still = "--still" in args
plan = [(s[:-1], int(s[-1])) for s in args if s != "--still"]
out = work / tag
assert tag.isalnum() and not out.exists() and plan
csvdir = Path(forest.PROJECT).parent / "Saved/Profiling/CSV"
before = set(csvdir.glob("Profile*.csv"))
src = "\n".join(
    (work / f"{k}.py").read_text(encoding="utf-8-sig")
    for k in ("qa", "state", "inventory", "tele", "sun", "select_sun", "bench")
)
print(
    run(src + f"\nbench({tag!r},{plan!r},{int(frames)},{still})\n'start'"), flush=True
)
for _ in range(620):
    if (out / "error.txt").exists():
        raise RuntimeError((out / "error.txt").read_text())
    if (out / "done").exists():
        break
    time.sleep(1)
else:
    raise TimeoutError()
time.sleep(3)
files = sorted(set(csvdir.glob("Profile*.csv")) - before)
assert len(files) == len(plan), files
for path in files:
    shutil.copyfile(path, out / path.name)
print(
    tag,
    len(files),
    run(
        src
        + "\n[guard()[:3],settings(),cv('t.OverrideFPS'),cv('r.GPUCsvStatsEnabled')]"
    ),
)
