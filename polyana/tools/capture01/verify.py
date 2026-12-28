"""Cross-engine fixture, pixel and ray tests. Does not launch an editor."""

import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

import cv2
import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera
from frame import check, sidecar

HERE = Path(__file__).resolve().parent


def probe(p, scene):
    d, a = camera.decode(p)
    check(
        d["scene"] == scene["name"]
        and d["size"] == scene["size"]
        and d["frame"] == 0
        and d["seconds"] == 0,
        "Unexpected frame",
    )
    check(
        d["objects"] == ["Marker" + str(i) for i in range(5)], "Unexpected object list"
    )
    image = a[:, :, :3].max(axis=2)
    blobs, _, stats, points = cv2.connectedComponentsWithStats(
        (image > image.max() * 0.5).astype("uint8")
    )
    check(
        blobs == 6 and min(stats[1:, 4]) > 20,
        "Missing, clipped or merged markers: " + str(p),
    )
    observed = points[1:] + 0.5
    xyz = np.array(scene["markers_m"])
    predicted = np.array([camera.screen(d, x) for x in xyz])
    dist = np.linalg.norm(predicted[:, None] - observed, axis=2)
    assignment = dist.argmin(1)
    check(len(set(assignment)) == len(xyz), "Ambiguous landmarks")
    errors = dist.min(1)
    check(errors.max() < 1.0, "Projection mismatch: " + str(p))
    rays = []
    for point, pixel in zip(xyz, predicted, strict=True):
        origin, v = camera.ray(d, pixel)
        check(np.dot(point - origin, v) > 0, "Reversed ray")
        rays.append(np.linalg.norm(np.cross(point - origin, v)))
    check(max(rays) < 1e-6, "Inconsistent ray")
    return (
        d,
        a,
        {
            "file": p.name,
            "pixel_error": errors.tolist(),
            "predicted": predicted.tolist(),
            "observed": observed[assignment].tolist(),
            "max_error": float(errors.max()),
            "ray_error_m": float(max(rays)),
            "png": d["sha256"],
            "metadata": hashlib.sha256(sidecar(p).read_bytes()).hexdigest(),
        },
    )


def run(folder):
    spec = json.loads((HERE / "board.json").read_bytes())
    summary = []
    for kind in ("perspective", "orthographic"):
        group = []
        for engine in ("blender", "unreal", "godot"):
            entries = {}
            for suffix in ("", "_repeat", "_offset", "_restored"):
                p = folder / engine / (kind + suffix + ".png")
                d, a, row = probe(p, spec)
                check(
                    d["engine"] == engine and d["projection_type"] == kind,
                    "Wrong adapter",
                )
                entries[suffix] = (d, a, row)
            d, a, main = entries[""]
            group.append((d, main))
            comparisons = {}
            for suffix in ("_repeat", "_offset", "_restored"):
                other, b, info = entries[suffix]
                delta = cv2.absdiff(a, b)
                equal = camera.compare(d, other)["same_pixel_map"]
                shift = np.linalg.norm(
                    np.asarray(info["observed"]) - main["observed"], axis=1
                ).max()
                if suffix == "_offset":
                    check(
                        not equal and shift > 10 and delta.max() > 0,
                        "No effective camera shift",
                    )
                else:
                    check(
                        equal and shift < 1 and delta.max() == 0,
                        "Repeat or restore failed",
                    )
                comparisons[suffix[1:]] = {
                    "max_pixel_delta": int(delta.max()),
                    "shift_px": float(shift),
                }
            summary.append(
                {
                    "engine": engine,
                    "version": d["engine_version"],
                    "kind": kind,
                    "frames": [e[2] for e in entries.values()],
                    "comparisons": comparisons,
                }
            )
        for (u, r), (v, s) in itertools.combinations(group, 2):
            check(camera.compare(u, v)["same_pixel_map"], "Different effective maps")
            check(
                np.abs(np.array(r["predicted"]) - s["predicted"]).max() < 0.001,
                "Cross-engine discrepancy",
            )
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--json", action="store_true")
    cli.add_argument(
        "--html",
        action="store_true",
        help="Write the offline board report in the results folder",
    )
    a = cli.parse_args()
    results = run(a.folder)
    if a.html:
        page = (HERE / "board.html").read_text(encoding="utf8")
        data = json.dumps(results, allow_nan=False).replace("<", r"\u003c")
        (a.folder / "index.html").write_text(
            page.replace("/*RESULTS*/", data), encoding="utf8"
        )
    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        for r in results:
            print(
                r["engine"],
                r["kind"],
                round(max(f["max_error"] for f in r["frames"]), 4),
                r["comparisons"],
            )
