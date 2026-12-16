"""Adapt the original MRQ check to installed state. No temporary overrides."""

import sys, time, json
from pathlib import Path

work = Path(__file__).resolve().parent
sys.path.insert(0, str(work))
from control import run

code = "\n".join(
    (work / f"{n}.py").read_text(encoding="utf-8-sig")
    for n in ("qa", "state", "fixture", "update", "film")
)
for tag, warm in [("Installed", 60), ("InstalledB", 105), ("InstalledA", 60)]:
    folder = work / tag
    assert not folder.exists()
    print(
        tag,
        run(code + f"\nverify(target)\nmovie('{tag}',warm={warm})\n'start'"),
        flush=True,
    )
    for _ in range(220):
        if (folder / "done").exists():
            break
        time.sleep(1)
    else:
        raise TimeoutError(tag)
    if (folder / "error.txt").exists():
        raise RuntimeError((folder / "error.txt").read_text())
    assert len(list(folder.glob("Fire.*.png"))) == 45
    time.sleep(2)
    print(tag, run(code + "\n[verify(target),state()]"), flush=True)
    r = json.loads((folder / "render.json").read_text())
    assert abs(r["params"][1] - 1.77) < 1e-5 and abs(r["params"][2] - 0.135) < 1e-5
    rows = list(map(json.loads, (folder / "path.jsonl").read_text().splitlines()))
    assert rows and all(
        [round(v, 4) for v in x["color"]] == [0.65, 1.81, 1.27] for x in rows
    )
