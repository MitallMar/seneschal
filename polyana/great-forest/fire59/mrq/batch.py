import sys, time, json
from pathlib import Path

work = Path(__file__).resolve().parent
sys.path.insert(0, str(work))
from control import run

cases = {
    "Trial": {},
    "Final": dict(test=(0.65, 1.81, 1.27, 1.77, 0.135)),
    "Final4": dict(test=(0.65, 1.81, 1.27, 1.77, 0.135), samples=4),
    "FinalB": dict(test=(0.65, 1.81, 1.27, 1.77, 0.135), warm=105),
    "ControlB": dict(warm=105),
    "Control": {},
    "Dark": dict(mode="dark"),
    "Bare": dict(
        aa_on=False, overrides={"r.BloomQuality": 0, "r.EyeAdaptationQuality": 0}
    ),
    "Color": dict(test=(0.75, 1.85, 1.35, 1.33, 0.135)),
    "R": dict(test=(0.75, 1.85, 1.35, 1.55, 0.135)),
    "Detail": dict(test=(0.65, 1.62, 1.2, 1.95, 0.135)),
    "Multi": dict(samples=4),
    "NoBloom": dict(overrides={"r.BloomQuality": 0}),
}
code = "\n".join(
    (work / f"{n}.py").read_text(encoding="utf-8-sig") for n in ("qa", "state", "take")
)
for tag in sys.argv[1:]:
    d = work / tag
    assert not d.exists()
    print(tag, run(code + f"\nmovie({tag!r},**{cases[tag]!r})\n'start'"), flush=True)
    for _ in range(220):
        if (d / "done").exists():
            break
        time.sleep(1)
    else:
        raise TimeoutError(tag)
    if (d / "error.txt").exists():
        raise RuntimeError((d / "error.txt").read_text())
    assert len(list(d.glob("Fire.*.png"))) == 45
    time.sleep(1)
    print(
        tag,
        run(
            code + "\nprepare(None)\nassert settings()[0]==0 and state()[0]==0\n'clean'"
        ),
        flush=True,
    )
