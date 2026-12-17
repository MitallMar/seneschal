from pathlib import Path
import cv2, numpy as np, csv, json, math, sys
from select_sun import visible
from read import root, read, series


def tree_data(s):
    out = []
    direction, half = s["sun"]
    for mesh, trees in sorted(s["trees"].items()):
        for local, (t, row) in enumerate(trees):
            dist, x, y, z, r, reach, pad = row
            # Independent containment test: a local box swept to z=-3 m
            # for the centre and 32 positions on the solar disc.
            az = math.atan2(direction[1], direction[0])
            elev = -math.asin(direction[2])
            for i in range(33):
                phi = i * math.pi / 16
                theta = az + math.cos(phi) * math.radians(half) * int(
                    i < 32
                ) / math.cos(elev)
                slope = elev + math.sin(phi) * math.radians(half) * int(i < 32)
                length = max(z + 300, 0) / math.tan(slope)
                along = min(length, max(0, -x * math.cos(theta) - y * math.sin(theta)))
                bound = (
                    math.hypot(x + along * math.cos(theta), y + along * math.sin(theta))
                    - r
                )
                assert dist <= bound + 0.01
            flags = [visible(row, s["sun"], m) for m in ["S40", "S75", "Views", "Arc"]]
            out.append(
                [
                    mesh,
                    local,
                    *[
                        round(i / 100, 3)
                        for i in (*t[4:7], x, y, z, r, reach, pad, dist)
                    ],
                    *map(int, flags),
                ]
            )
    assert len(out) == 1226 and len(set(tuple(r[2:5]) for r in out)) == 1226
    with (root / "trees.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            "mesh species_index x_m y_m z_m box_x_m box_y_m top_m radius_m shadow_length_m safety_m clearance_m keep40 keep75 keep_views keep_arc".split()
        )
        writer.writerows(out)
    print("counts", np.sum([r[-4:] for r in out], axis=0))
    return out


def analyze(tags):
    sun = read(root / "survey.json")
    result = {"trees": tree_data(sun), "dir": sun["sun"][0], "runs": {}}
    reference = {}
    images = {}
    for tag in tags:
        d = root / tag
        st = read(d / "setup.json")
        final = read(d / "final.json")
        assert final["cv"] == [0, -1, 1]
        assert (
            final["data"]["Far_Forest_1"][0] + final["data"]["Far_Forest_2"][0]
            == 126141
        )
        assert final["data"]["GF_WindTrees"][:3] == [200] * 3
        assert st["vars"] == read(root / "Base/setup.json")["vars"]
        run = []
        for i, m, v, size, y, ids, gpu, cam in series(tag):
            assert (
                ids == {str(st["pid"])}
                and size == (2046, 1280)
                and np.isfinite(y).all()
            )
            assert st["tests"][i] == [
                m,
                sum(
                    visible(a[1], sun["sun"], m)
                    for q in sun["trees"].values()
                    for a in q
                ),
            ]
            raw = read(d / f"{i:02}.json")
            times = np.array([r[4] for r in raw])
            assert np.max(abs(np.diff(times) - 1 / 30)) < 0.0001
            if i >= 4:
                continue
            assert v == i
            path = np.array([r[2] + [r[4]] for r in raw[35:]])
            if tag == "Again":
                reference[i] = path
            assert np.max(abs(path - reference[i])) < 0.001
            shots = []
            for n in (40, 170, 178):
                p = d / f"{i:02}_{m}_{i}_{n}.png"
                im = cv2.imread(str(p), 0)
                assert im.shape == (1280, 2046) and im.std() > 10
                if tag == "Again":
                    images[i, n] = im
                diff = cv2.absdiff(im, images[i, n])
                shots.append(
                    [
                        p.relative_to(root).as_posix(),
                        round(float(diff.mean()), 3),
                        round(100 * float((diff > 15).mean()), 3),
                    ]
                )
            run.append(
                dict(
                    mode=m,
                    gpu=round(y[0], 2),
                    shadow=round(y[1], 2),
                    frame=round(y[7], 2),
                    p95=round(y[8], 2),
                    shots=shots,
                )
            )
        result["runs"][tag] = run
        print(
            tag,
            [
                (
                    i["gpu"].item(),
                    i["shadow"].item(),
                    i["frame"].item(),
                    max(j[2] for j in i["shots"]),
                )
                for i in run
            ],
        )
    (root / "data.js").write_text(
        "const data=" + json.dumps(result) + ";\n", encoding="utf8"
    )


if __name__ == "__main__":
    analyze(sys.argv[1:])
