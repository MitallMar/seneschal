"""Compare an unadjusted reflected swing, timed to first contact, to the actual right shoulder."""

from pathlib import Path
import json, sys, numpy as np

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from bend import Archive, TO_GAME, norm, measure

a = Archive(Path(sys.argv[1]))
ref = a.book["clips"]["run"]
L, ls, _ = a.chain("run", "L")
R, rs, _ = a.chain("run", "R")
start, length = a.clips["run"]
delay = round((ref["contacts"]["FR"][0][0] - ref["contacts"]["FL"][0][0]) * 240)
assert delay == 20
t = np.arange(length)
idx = (t - delay) % (length - 1)
S = np.diag([-1.0, 1.0, 1.0])
# Reflect the entire chain relative to the current right shoulder. Apply path once.
P = R[:, 0, None] + (L[idx] - L[idx, 0, None]) @ S
T = a.mat[start : start + length].reshape(length, 32, 4, 3)
D = T[:, a.bones.index("PawFL"), :3, :].transpose(0, 2, 1)
D = S @ TO_GAME.T @ D[idx] @ TO_GAME @ S
pad = P[:, 3] + D @ np.array([0.0, 0.0, -0.061])
assert np.max(np.abs(np.asarray(ref["root"])[:, [1, 3]])) < 1e-6
world = pad + np.column_stack(
    [np.zeros(length), -np.interp(t / 240.0, *np.array(ref["root"])[:, [0, 2]].T), np.zeros(length)]
)
hit = world[rs]
info = dict(
    delay=delay / 4,
    mirror_angle=measure(P, rs)[0][83, 1],
    max_drift_mm=float(norm(hit - hit[0]).max() * 1000),
    min_height_mm=hit[:, 2].min() * 1000,
    shoulder_mm=float(norm(L[idx, 0] @ S - R[:, 0]).max() * 1000),
)
Path(sys.argv[2]).write_text(json.dumps(info, indent=2))
print("Mirrored swing without IK", info)
