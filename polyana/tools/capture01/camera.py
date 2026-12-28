"""Camera geometry in a common right-handed metre frame: X right, Y forward, Z up."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import frame
from frame import check


def transform(d):
    frame.validate(d)
    m = np.eye(4)
    if d["engine"] == "blender":
        unit = d["optics"]["m_per_unit"]
        check(
            isinstance(unit, (int, float)) and unit > 0 and np.isfinite(unit),
            "Invalid scale",
        )
        m[:3, :3] /= unit
    if d["engine"] == "godot":
        m[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    if d["engine"] == "unreal":
        m[:3, :3] = [[0, 100, 0], [100, 0, 0], [0, 0, 100]]
    vp = np.asarray(d["projection"]) @ d["view"]
    if "engine_vp" in d:
        check(
            np.allclose(d["engine_vp"], vp, atol=1e-5, rtol=1e-7),
            "VP differs from engine",
        )
    return vp @ m


def screen(d, xyz):
    point = np.array(xyz, dtype=float)
    check(point.shape == (3,) and np.isfinite(point).all(), "Expected finite XYZ")
    x, y, z, w = transform(d) @ np.r_[point, 1.0]
    check(w > 1e-10, "Behind camera or on camera plane")
    check(
        (-1 if d["depth"] == "-1..1" else 0) - 1e-6 <= z / w <= 1 + 1e-6,
        "Outside depth range",
    )
    l, t, width, height = d["viewport"]
    return np.array([l + (1 + x / w) * width / 2, t + (1 - y / w) * height / 2])


def ray(d, uv):
    l, t, w, h = d["viewport"]
    x, y = uv
    check(l <= x < l + w and t <= y < t + h, "Outside viewport")
    inv = np.linalg.inv(transform(d))

    def unproject(z):
        pos = inv @ [2 * (x - l) / w - 1, 1 - 2 * (y - t) / h, z, 1]
        check(abs(pos[3]) > 1e-12, "Infinite endpoint")
        return pos[:3] / pos[3]

    # The far plane of reversed infinite perspective cannot be unprojected.
    near, mid = (1, 0.5) if d["depth"] == "1..0" else (-1, 0)
    org = unproject(near)
    v = unproject(mid) - org
    check(np.linalg.norm(v) > 1e-10, "Zero direction")
    return org, v / np.linalg.norm(v)


def decode(p):
    import cv2

    raw = p.read_bytes()
    d = frame.read(p)
    check(
        frame.hashlib.sha256(raw).hexdigest() == d["sha256"],
        "Image changed during validation",
    )
    a = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    check(a is not None and list(a.shape[:2][::-1]) == d["size"], "PNG decode failed")
    transform(d)
    return d, a


def compare(a, b):
    # Compare homogeneous screen maps. Near/far depth conventions are independent.
    def normalized(d):
        x, y, w, h = d["viewport"]
        clip = transform(d)
        screen_map = (
            np.array(
                [[w / 2, 0, 0, x + w / 2], [0, -h / 2, 0, y + h / 2], [0, 0, 0, 1]]
            )
            @ clip
        )
        return screen_map / np.linalg.norm(screen_map[2])

    return {
        "same_pixel_map": a["size"] == b["size"]
        and np.allclose(normalized(a), normalized(b), atol=0.0002, rtol=1e-6),
        "different": [
            k
            for k in (
                "scene",
                "frame",
                "seconds",
                "source",
                "engine",
                "engine_version",
                "projection_type",
                "camera",
                "view",
                "projection",
                "size",
                "viewport",
                "objects",
                "conditions",
            )
            if a[k] != b[k]
        ],
        "unknown": [
            k
            for k in ("exposure", "light", "post", "warmup", "lod")
            if a["conditions"][k] is None or b["conditions"][k] is None
        ],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("png", type=Path)
    opt = cli.add_mutually_exclusive_group()
    opt.add_argument("--point", nargs=3, type=float)
    opt.add_argument("--ray", nargs=2, type=float)
    opt.add_argument("--compare", type=Path)
    args = cli.parse_args()
    d, a = decode(args.png)
    if args.point:
        x, y = screen(d, args.point)
        l, t, w, h = d["viewport"]
        out = {
            "uv": [float(x), float(y)],
            "inside": bool(l <= x < l + w and t <= y < t + h),
        }
    elif args.ray:
        o, v = ray(d, args.ray)
        out = {"near_m": o.tolist(), "direction": v.tolist()}
    elif args.compare:
        other, b = decode(args.compare)
        out = compare(d, other)
        out["changed_pixels"] = None
        if a.shape == b.shape and a.dtype == b.dtype:
            mask = a != b
            out["changed_pixels"] = int(
                np.count_nonzero(mask.any(axis=2) if mask.ndim == 3 else mask)
            )
    else:
        out = {
            "scene": d["scene"],
            "engine": d["engine"],
            "version": d["engine_version"],
            "frame": d["frame"],
            "size": d["size"],
            "dtype": str(a.dtype),
            "conditions": d["conditions"],
        }
    print(json.dumps(out, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, np.linalg.LinAlgError) as err:
        sys.exit("Camera check failed: " + str(err))
