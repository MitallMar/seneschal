"""Смещение уголков губ и век относительно глаз. Координаты UE в см."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

out = Path(sys.argv[-1]) / "results/ue"
data = json.loads((out / "bones.json").read_text())


def delta(coords, name):
    x = np.array(coords["FACIAL_L_Eye"])
    y = np.array(coords["FACIAL_R_Eye"])
    return np.array(coords[name]) - (x + y) * 0.5


ref = data["neutral"]["positions"]
stats = {}
for pose in ["neutral", "smile", "blink"]:
    seq = data[pose]
    pts = seq["positions"]
    im = np.asarray(Image.open(out / (pose + ".png")).convert("RGB"))
    assert im.shape == (1080, 1080, 3) and np.std(im) > 10
    move = {b: float(np.linalg.norm(delta(pts, b) - delta(ref, b)) * 10) for b in ref}

    def lid_rotation(p):
        roll, pitch, yaw = data[p]["rotations"]["FACIAL_L_EyelidUpperA"]
        return Rotation.from_euler("xyz", [-roll, -pitch, yaw], degrees=True)

    angle = np.rad2deg((lid_rotation(pose) * lid_rotation("neutral").inv()).magnitude())
    stats[pose] = {
        "sample_seconds": seq["time"],
        "movement_mm": move,
        "lid_angle_deg": float(angle),
    }
print(stats)
(out / "movement.json").write_text(json.dumps(stats, indent=2))
assert stats["smile"]["movement_mm"]["FACIAL_L_LipCorner"] > 1
# The eyelid pivots near the centre of the eye. Record both movement and rotation.
assert stats["blink"]["lid_angle_deg"] > 15
