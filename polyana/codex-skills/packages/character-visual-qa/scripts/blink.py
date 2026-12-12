"""Check paired eye-material passes, without assuming the number of eyes."""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np


def check(root, profile):
    width, height = profile["size"]
    cutoff = profile["delta_gt"]
    eyes = profile["eyes"]
    if not eyes or not 0 <= cutoff < 255:
        raise ValueError("Missing regions or invalid threshold")
    rows = []
    for eye, data in eyes.items():
        x, y, w, h = data["xywh"]
        if min(x, y) < 0 or min(w, h) < 1 or x + w > width or y + h > height:
            raise ValueError(f"{eye}: invalid ROI")
        opened, closed = data["open"], data["closed"]
        if not opened or not closed or set(opened) & set(closed):
            raise ValueError(f"{eye}: need disjoint open and closed frames")
        if not 0 <= data["max_closed"] < data["min_open"] <= w * h:
            raise ValueError("Invalid control thresholds")
        counts = {}
        for frame in opened + closed:
            if type(frame) is not int or frame < 0 or frame in counts:
                raise ValueError("Expected distinct nonnegative frame numbers")
            pair = []
            for key in ("visible", "hidden"):
                path = (root / profile[key].format(frame=frame)).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    raise ValueError(f"Bad input {path}")
                im = cv.imdecode(np.fromfile(path, dtype=np.uint8), cv.IMREAD_COLOR)
                if im is None or im.shape[:2] != (height, width):
                    raise ValueError(f"Wrong size or decode error {path}")
                pair.append(im[y : y + h, x : x + w])
            counts[frame] = int(
                np.count_nonzero(cv.absdiff(*pair).max(axis=2) > cutoff)
            )
        bad_control = [f for f in opened if counts[f] < data["min_open"]]
        leaks = [f for f in closed if counts[f] > data["max_closed"]]
        rows.append(
            {
                "eye": eye,
                "counts": counts,
                "invalid_open": bad_control,
                "over_limit": leaks,
                "status": "inconclusive"
                if bad_control
                else "fail"
                if leaks
                else "pass",
            }
        )
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("profile", type=Path)
    cli.add_argument("frames", type=Path)
    a = cli.parse_args()
    rows = check(
        a.frames.resolve(strict=True),
        json.loads(a.profile.read_text(encoding="utf-8-sig")),
    )
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    raise SystemExit(
        2
        if any(r["invalid_open"] for r in rows)
        else int(any(r["over_limit"] for r in rows))
    )
