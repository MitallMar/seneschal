"""Decode each delivered frame and compare designated moments with reference playback samples."""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from morph import require


def verify(movie, stills, n, fall):
    video = cv2.VideoCapture(str(movie))
    assert video.isOpened()
    fps = video.get(cv2.CAP_PROP_FPS)
    require(fps == 60, "film fps")
    frames = {}
    offset = 0
    shots = [(21, 0, 4), (10, fall - 48, 2), (21, 0, 4)]
    for j, (pause, start, step) in enumerate(shots):
        for k, r in enumerate([0, 0.28, 0.46, 0.54, 0.67, 0.75, 0.9, 1]):
            tick = math.floor(r * n + 0.5)
            if tick >= start and (tick - start) % step == 0:
                frames[offset + pause + (tick - start) // step] = stills / f"{8 * j + k:02d}.jpg"
        offset += pause + math.ceil((n - start) / step) + 32
    changes = []
    errors = {}
    next_frame = 0
    prev = None
    while True:
        valid, bgr = video.read()
        if not valid:
            break
        require(bgr.shape == (1080, 1920, 3), "size")
        small = cv2.resize(bgr, (240, 135), interpolation=cv2.INTER_AREA).astype(float)
        if prev is not None:
            changes.append(float(abs(small[16:-16] - prev[16:-16]).mean()))
        prev = small
        if next_frame in frames:
            ref = cv2.imdecode(np.fromfile(frames[next_frame], dtype=np.uint8), 1)
            errors[next_frame] = round(float(cv2.absdiff(ref, bgr).mean()), 3)
        next_frame += 1
    video.release()
    require(next_frame == offset and len(errors) == len(frames), "decode length")
    require(
        max(errors.values()) < 4 and np.count_nonzero(np.array(changes) > 0.03) > n * 0.8,
        "motion mismatch",
    )
    return {
        "frames": offset,
        "checked": len(errors),
        "changed": sum(x > 0.03 for x in changes),
        "mean_error_max": max(errors.values()),
    }


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])))
