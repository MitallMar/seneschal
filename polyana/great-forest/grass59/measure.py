import csv, json, sys
import numpy as np
from prepare import work


def read(f):
    with f.open(encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def stats(folder):
    frames = json.loads((folder / "frames.json").read_text())
    assert len(frames) == 856 and all(r[2] for r in frames), (
        folder,
        sum(r[2] for r in frames),
    )
    assert np.allclose(np.diff([r[1] for r in frames]), 1 / 30, atol=1e-5)
    for i, (p, v) in enumerate(
        zip(
            sorted(folder.glob("Profile*.csv")),
            sorted(folder.glob("VSM*.csv")),
            strict=True,
        )
    ):
        segment = frames[130 + i * 430 : 406 + i * 430]
        assert len({tuple(r[3:]) for r in segment}) == 1
        gpu = np.array([float(r["GPUTime"]) for r in read(p)[:180]])
        vs = read(v)
        assert len(gpu) == 180 and len(vs) == 70
        print(
            folder.name,
            ["close", "wide"][i],
            np.round(np.percentile(gpu, [5, 50, 95]), 3),
            "overflow",
            sum(int(r["OVERFLOW_FLAGS"]) & 1 for r in vs),
            "non-nanite",
            round(np.mean([int(r["NON_NANITE_INSTANCES_DRAWN"]) for r in vs])),
            "triangles",
            round(np.mean([int(r["NANITE_TRIANGLES"]) for r in vs])),
        )
        yield gpu


if __name__ == "__main__":
    for m in ["Base", "Nano", "Area"]:
        batches = [
            list(stats(work / (tag + m)))
            for tag in sys.argv[1:]
            if (work / (tag + m) / "frames.json").exists()
        ]
        if batches:
            print(m, "median", np.median(np.hstack(batches), axis=1))
