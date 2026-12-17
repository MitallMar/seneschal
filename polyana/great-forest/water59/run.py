"""One tag per new MRQ output folder."""

import sys, time, json
from pathlib import Path

work = Path(__file__).resolve().parent
sys.path.insert(0, str(work))
from control import run

code = "\n".join(
    (work / f"{n}.py").read_text(encoding="utf-8-sig")
    for n in ("qa", "state", "survey", "lake", "film")
)
for item in sys.argv[1:]:
    tag, name, *args = item.split(",")
    first, count, warm, samples, width = map(int, args)
    out = work / tag
    assert tag.isalnum() and name.isalpha() and not out.exists()
    print(
        tag,
        run(
            code
            + f"\nmovie({tag!r},{name!r},{first},{count},{warm},{samples},{width})\n'start'"
        ),
        flush=True,
    )
    for i in range(375):
        if (out / "done").exists():
            break
        time.sleep(1)
    else:
        raise TimeoutError(tag)
    if (out / "error.txt").exists():
        raise RuntimeError((out / "error.txt").read_text())
    assert (out / "done").read_text() == tag
    assert sorted(int(p.stem.split(".")[-1]) for p in out.glob("Water.*.png")) == list(
        range(first, first + count)
    )
    r = json.loads((out / "render.json").read_text())
    assert r["tag"] == tag and r["cv"] == [1, -1, 1]
    time.sleep(1)
    assert json.loads(run(code + "\n[guard_water(),params(lake(w))]")) == [
        json.loads((work / "survey.json").read_text())["initial"],
        json.loads((work / "lake.json").read_text())["current"],
    ]
    print(tag, "verified", flush=True)
