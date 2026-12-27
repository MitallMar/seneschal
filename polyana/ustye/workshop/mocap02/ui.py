"""Runtime data for offline inspection, separate from fitting and the privileged vault."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, arrayfile, write, read, rig_at
import json
import cv2


def compact(p, val):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(
            val, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=lambda x: x.tolist()
        ),
        encoding="utf-8",
    )


def plot(p):
    seq = arrayfile(p)
    return dict(
        angle=np.round(seq["wrist"], 3),
        reach=np.round(seq["reach"], 2),
        flags=seq["flags"],
        pairs=seq["pairs"],
        err=np.round(seq["centres"].max(1), 2),
        wrist_mm=np.round(seq["centres"][:, [12, 17]], 2),
        drift=np.round(seq["drift"].max(1), 2),
        arms=np.round(seq["arms"][:, :, [0, 1, 2, 3], :].reshape(len(seq["arms"]), -1), 5),
    )


def sheet(root, ver, clip, lib):
    m = root / "measure" / ver / clip
    out = root / "Stand/data" / ver
    tag = lib["cases"]["pair"][clip]["tag"]
    charts = {"ref": plot(m / "ref.npz")}
    for mode, cases in lib["cases"].items():
        charts[mode] = {method: plot(m / mode / (method + ".npz")) for method in cases[clip]["offset"]}
    compact(out / (clip + ".json"), charts)
    folder = root / "sealed"
    for size in (448, 365):
        name = tag + "_" + str(size) + ".npz"
        images = arrayfile(folder / "film" / name)["bgr"]
        inp = arrayfile(folder / "sync" / name)
        source = arrayfile(root / "vault/sealed" / name)
        cut = read(root / "network/cut.json")["choice"]["cut"]
        meta = []
        filename = clip + "_" + str(size)
        with (out / (filename + ".dat")).open("wb") as file:
            for i, frame in enumerate(images):
                row = []
                for j, img in enumerate(frame):
                    ok, buf = cv2.imencode(".png", img)
                    assert ok
                    true = source["visible"][i, j]
                    seen = inp["conf"][i, j, :56] >= cut
                    u = np.where(seen[:, None], inp["uv"][i, j, :56], inp["uv"][i, j, 56:])
                    row.append(
                        dict(
                            start=file.tell(),
                            bytes=int(buf.size),
                            seen=seen.astype(int),
                            vis=true.astype(int),
                            uv=np.round(u, 2),
                            truth=np.round(source["uv"][i, j], 2),
                        )
                    )
                    file.write(buf.tobytes())
                meta.append(row)
        compact(out / (filename + ".json"), meta)
    return len(images)


def main(root):
    lib = read(root / "Stand/data/index.json")
    stats = read(root / "trials/run.json")
    write(
        root / "Stand/data/flags.json",
        {k: {"v10": v["phase10"]["flag"], "v11": v["phase11"]["flag"]} for k, v in stats.items()},
    )
    rig = rig_at(root)
    from observations import ANCHORS

    write(root / "Stand/data/points.json", dict(labels=rig.labels, selected=np.isin(rig.labels, ANCHORS)))
    n = 0
    for v, rec in lib.items():
        for clip in rec["cases"]["pair"]:
            n += sheet(root, v, clip, rec)
    print("UI_OK", n, n * 6)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
