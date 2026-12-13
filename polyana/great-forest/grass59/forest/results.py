"""Сверка серии с первой контрольной. Числа GPU в миллисекундах."""

import sys, json, csv, statistics
from backup import work


def csv_rows(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def read(tag):
    out = work / tag
    rows = json.loads((out / "frames.json").read_text())
    meta = json.loads((out / "meta.json").read_text())
    n = 1 if tag.startswith("play") else 3
    size = len(rows) // n
    assert size in (340, 385)
    data = []
    for i, (p, v) in enumerate(
        zip(
            sorted(out.glob("Profile*.csv")),
            sorted(out.glob("VSMStats*.csv")),
            strict=True,
        )
    ):
        section = rows[i * size : (i + 1) * size]
        sample = section[115:321]
        poses = {tuple(round(x, 4) for x in r[3:]) for r in sample}
        assert len(poses) == 1, (tag, i, len(poses))
        gpu = [float(r["GPUTime"]) for r in csv_rows(p)[:120]]
        flags = csv_rows(v)
        assert len(flags) == 60 and len(gpu) == 120
        entry = dict(
            pose=poses.pop(),
            active=sum(r[2] for r in sample),
            n=len(sample),
            time=round(sample[10][1], 4),
            median=round(statistics.median(gpu), 3),
            p95=round(statistics.quantiles(gpu, n=20, method="inclusive")[-1], 3),
            overflow=sum(int(r["OVERFLOW_FLAGS"]) & 1 for r in flags),
            drawn=round(
                statistics.mean(int(r["NON_NANITE_INSTANCES_DRAWN"]) for r in flags)
            ),
        )
        print(tag, i, entry)
        data.append(entry)
    assert len(data) == n
    return meta, rows, data


if __name__ == "__main__":
    ref = None
    for tag in sys.argv[1:]:
        meta, rows, data = read(tag)
        if tag != "after2":
            assert all(r["active"] == r["n"] for r in data)
        else:
            print("after2 used for images only, excluded from GPU summary")
        key = (
            [meta[n] for n in ("counts", "groups", "wpo", "version", "cvars")],
            [(d["pose"], d["time"]) for d in data],
        )
        if ref is None:
            ref = key
        assert ref == key
        if len(rows) == 1155 and (work / tag / "000.png").exists():
            for i in range(3):
                for j in range(45):
                    k = i * 385 + 333 + j
                    assert abs(rows[k][1] - (k + 3) / 30) < 1e-4, (k, rows[k])
                    assert tuple(round(x, 4) for x in rows[k][3:]) == data[i]["pose"]
                    assert (
                        work / tag / ("%03d.png" % (i * 45 + j))
                    ).stat().st_size > 100000
