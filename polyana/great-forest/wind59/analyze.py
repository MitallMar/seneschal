"""Сверка положения камеры, активности окна и медиан GPU в перекрёстной серии."""

from control import work
import csv, statistics, json, sys


def csv_rows(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def analyze(tag):
    out = work / tag
    info = json.loads((out / "setup.json").read_text())
    print(info)
    cols = ["GPUTime", "FrameTime", "GameThreadTime"]
    if info["per_pass"]:
        cols += [
            "GPU/" + k
            for k in (
                "ShadowDepths",
                "Basepass",
                "NaniteVisBuffer",
                "NaniteBasePass",
                "ShadowProjection",
                "Unaccounted",
            )
        ]
    print("block mode active", *cols)
    poses = {}
    valid = {}
    for i, ((m, v), p) in enumerate(
        zip(info["plan"], sorted(out.glob("Profile*.csv")), strict=True)
    ):
        section = json.loads((out / f"part{i:02}.json").read_text())[63:157]
        active = sum(r[2] for r in section)
        assert len(section) == 94
        for r in section:
            pose = tuple(round(x, 3) for x in r[3:11])
            assert poses.setdefault(v, pose) == pose, (
                i,
                pose,
            )
        rows = csv_rows(p)[:90]
        assert len(rows) == 90
        medians = [statistics.median(float(r[c]) for r in rows) for c in cols]
        if active == len(section):
            valid.setdefault((v, m), []).append(medians)
        print(
            i,
            m + str(v),
            active if active == 94 else "EXCLUDE" + str(active),
            *(round(x, 3) for x in medians),
        )
    print(poses)
    print("view mode blocks", *cols)
    for (v, m), observations in sorted(valid.items()):
        print(
            v,
            m,
            len(observations),
            *(
                round(statistics.mean(col), 4)
                for col in zip(*observations, strict=True)
            ),
        )


if __name__ == "__main__":
    for t in sys.argv[1:]:
        analyze(t)
