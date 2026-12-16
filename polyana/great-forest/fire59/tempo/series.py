import sys, json, time
from pathlib import Path

work = Path(__file__).resolve().parent
sys.path.insert(0, str(work))
from control import run

code = "\n".join(
    (work / f"{n}.py").read_text(encoding="utf-8-sig")
    for n in ("qa", "state", "fixture", "update", "tempo")
)
rates = {
    "Normal": 1.0,
    "Slow": 0.625,
    "Warm": 0.55,
    "Calm": 0.55,
    "Gentle": 2 / 3,
    "Lower": 1 / 1.75,
}
for tag in sys.argv[1:]:
    d = work / tag
    rate = rates[tag]
    assert not d.exists()
    handles = 3 if tag == "Warm" else 68
    print(
        tag,
        run(code + f"\nmovie('{tag}',rate={rate},handles={handles})\n'start'"),
        flush=True,
    )
    for _ in range(220):
        if (d / "done").exists():
            break
        time.sleep(1)
    else:
        raise TimeoutError(tag)
    if (d / "error.txt").exists():
        raise RuntimeError((d / "error.txt").read_text())
    time.sleep(2)
    print(tag, run(code + "\n[verify(target),settings(),state()[0]]"), flush=True)
    files = sorted(d.glob("Fire.*.png"))
    assert len(files) == 45 + 2 * handles, (len(files), files[:1], files[-1:])
    rows = list(map(json.loads, (d / "path.jsonl").read_text().splitlines()))
    assert rows and all(
        abs(x["rate"] - rate) < 1e-5
        and x["spark_rate"] == x["world"] == 1
        and x["fl"]
        and x["light"]
        for x in rows
    )
    print(tag, files[0].name, files[-1].name, len(rows), flush=True)
