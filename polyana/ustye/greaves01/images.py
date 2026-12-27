"""Independent Godot check. Compare actual baked boot vertices and both shin anchors."""

import sys
from pathlib import Path

import numpy as np
from base import Body, legs, points, read, require, save
from equipment.compare import changed_pixels
from equipment.glb import YUP, Glb
from equipment.rig import groups
from PIL import Image, ImageChops
from room import TITLES
from scipy.spatial import cKDTree


def check(root):
    frames = root / "frames"
    rows = read(frames / "requests.json")
    seen = read(frames / "observations.json")
    require(len(rows) == len(seen) == 486, "missing shots")
    vertex = []
    mount = []
    diff = {}
    camera = {}
    tested = 0
    for i, name in enumerate(TITLES):
        path = root / "room" / name
        for shoes in (True, False):
            for src in (True, False):
                key = "body" if src else "boot_motion" if shoes else "bare_motion"
                body = Body(path)
                body.g = Glb(path / (key + ".glb"))
                pair = legs(body)
                for row in rows:
                    if (row["person"], row["shoes"], row["source"]) != (i, shoes, src):
                        continue
                    ident = row["id"]
                    data = seen[ident]
                    require(
                        data["name"] == name and abs(row["frame"] - data["frame"]) < 0.001,
                        "wrong pose",
                    )
                    with Image.open(frames / (ident + ".png")) as im:
                        require(
                            im.size == (1280, 800)
                            and any(t[1] - t[0] > 12 for t in im.convert("RGB").getextrema()),
                            "empty image " + ident,
                        )
                    if row["view"] in (0, 1, 4, 5, 6, 7, 8, 9):
                        camkey = (i, row["view"], row["clip"], row["frame"])
                        camera.setdefault(camkey, set()).add((data["camera"], data["size"]))
                    if (
                        row["worn"]
                        and row["clip"] == "Watch"
                        and row["frame"] == 0
                        and row["view"] in (5, 6)
                    ):
                        before = frames / (ident + ".png")
                        after = frames / (ident[:-3] + "0" + ident[-2:] + ".png")
                        with Image.open(before) as a, Image.open(after) as b:
                            diff[ident] = changed_pixels(
                                ImageChops.difference(a.convert("RGB"), b.convert("RGB")), 12
                            )
                    if not row["bake"]:
                        continue
                    P = body.g.pose(row["clip"], [row["frame"] / 60])[0] @ body.ibm
                    for j, leg in enumerate(pair):
                        pos = np.array(data["sockets"][j]) @ YUP.T * 1000
                        mount.append(float(np.linalg.norm(pos - leg.frame(P)[:3, 3])))
                    boot = Glb(path / "boots.glb")
                    v, _f, ids, weights, _ibm = boot.skin()
                    xyz = np.zeros_like(v)
                    for index, vertices, wt in groups(ids, weights):
                        xyz[vertices] += points(P[index], v[vertices]) * wt[:, None]
                    actual = (
                        np.fromfile(frames / (ident + ".bin"), "<f4").reshape(-1, 3) @ YUP.T * 1000
                    )
                    error = max(
                        cKDTree(xyz).query(actual)[0].max(), cKDTree(actual).query(xyz)[0].max()
                    )
                    vertex.append(float(error))
                    tested += len(actual)
    require(max(map(len, camera.values())) == 1, "camera mismatch")
    require(len(vertex) == 36 and max(vertex) < 0.25 and max(mount) < 0.1, "pose discrepancy")
    result = {
        "images": len(rows),
        "boot_poses": len(vertex),
        "boot_vertices": tested,
        "peak_boot_mm": max(vertex),
        "peak_mount_mm": max(mount),
        "changed_pixels": diff,
        "camera_groups": len(camera),
    }
    print("IMAGES", tested, max(vertex), max(mount), len(camera))
    save(root / "views.json", result)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
