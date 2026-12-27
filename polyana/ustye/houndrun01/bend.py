"""One side only. Solve ArmR -> RadiusR -> CarpusR -> PawFR on the 60 Hz keys."""

from pathlib import Path
import copy, json, os, struct, sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial.transform import Rotation as Rot

HERE = Path(__file__).parent.resolve()
U = HERE.parent
sys.path.insert(0, str(U / "workshop/kinematics/pilot"))
from motion import Archive, measure, norm, digest, read

BONES = ("ArmR", "RadiusR", "CarpusR", "PawFR")
CLIPS = ("run", "start", "stop", "trotRun", "runTrot")
TO_GAME = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])


def unit(v):
    assert norm(v).min() > 1e-8
    return v / norm(v)[..., None]


def rot(axis, angle):
    return Rot.from_rotvec(axis * np.asarray(angle)[..., None])


def swing(a, b):
    v = np.cross(unit(a), unit(b))
    d = (unit(a) * unit(b)).sum(axis=-1)
    return Rot.from_quat(np.column_stack((v, 1.0 + d))).as_matrix()


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def curve(t, keys):
    x, y = np.array(keys).T
    return PchipInterpolator(x, y)(np.clip(t, x[0], x[-1]))


def blend(a, b, t):
    return a + (b - a) * t


def phase(name, length):
    f = np.arange(length, dtype=float)
    if name == "run":
        return np.where(f < 15, f + 34, f), np.ones_like(f)
    if name in ("start", "trotRun"):
        off = f[-1] - 34
        release = 25 if name == "start" else 21
        return f - off, smooth((f - release) / 6)
    return f + 34, 1 - smooth((f - 9) / 6)


def solve(name, orig, stance, outward=9.0, reach=1.0, report=False):
    """Aim the whole leg. The wrist angle determines the effective elbow-to-pad lever."""
    p = orig.copy()
    t, w = phase(name, len(p))
    upper, elbow, wrist, ball, toe = p.transpose(1, 0, 2)
    a, b, c, d = np.median(norm(np.diff(orig, axis=1)), axis=0)
    # Continuous turn through frame 34 == 0. Keep the two planted endpoints.
    theta = curve(
        t,
        [
            (15, 25),
            (16, 24),
            (18, 18),
            (20.75, 12),
            (22, 11),
            (24, 13.5),
            (27, 20),
            (31, 26),
            (33, 23),
            (35, 16),
            (37, 12),
            (38, 12),
            (40, 13),
            (42, 12),
            (43, 12),
            (45, 21),
            (47, 26),
            (48, 27),
            (49, 25),
        ],
    )
    # Keep a little more room for loading as the body passes the fixed foot.
    if name == "run":
        theta[t == 15] = 25
    # Position is in the trunk frame, in metres. Only the free swing moves the pad.
    # Outgoing speed at contact equals minus the path speed. No discontinuity at the loop.
    keys = np.array(
        [
            [26, 0.276, 0.231],
            [28, 0.350, 0.254],
            [30, 0.475, 0.287],
            [32, 0.660, 0.314],
            [34, 0.947, 0.306],
            [35, 1.103, 0.284],
            [36, 1.212, 0.253],
            [37, 1.263, 0.224],
            [38, 1.245, 0.185],
            [39, 1.166, 0.152],
            [40, 1.046, 0.117],
            [41, 0.925, 0.087],
            [42, 0.837, 0.067],
            [43, 0.76317647, 0.061],
        ]
    )
    path = CubicSpline(keys[:, 0], keys[:, 1:], bc_type=((1, [0.032, 0.011]), (1, [-2.45 / 34, 0.0])))
    amount = smooth((t - 26) / 5) * w * reach * (t < 43) * (~stance)
    ball[:, 1:] = blend(ball[:, 1:], path(np.clip(t, 26, 43)), amount[:, None])
    # Toe rolls up from the gathered paw. At touchdown the original sole is kept flat.
    toe_pitch = curve(
        t,
        [
            (15, -20.3),
            (16, -30),
            (18, -52),
            (21, -61),
            (25, -66),
            (28, -68),
            (31, -65),
            (33, -54),
            (35, -39),
            (37, -28),
            (39, -26),
            (41, -23),
            (43, -20.305),
        ],
    )
    oldtoe = orig[:, 4] - orig[:, 3]
    pitch = np.degrees(np.arctan2(oldtoe[:, 2], oldtoe[:, 1]))
    toe_weight = w * smooth((t - 15) / 3) * np.clip(43 - t, 0, 1) * (~stance)
    if name in ("start", "trotRun"):
        # Opening the toes is delayed until the pads have cleared the floor.
        toe_weight *= smooth((ball[:, 2] - 0.077) / 0.055)
    toe[:] = ball + Rot.from_euler("x", ((toe_pitch - pitch) * toe_weight)[:, None], degrees=True).apply(
        oldtoe
    )
    # Pick a stable posterior elbow, with a small outward roll to clear the ribs.
    axis = unit(ball - upper)
    radial = unit(np.cross(axis, [1.0, 0.0, 0.0]))
    outer = unit(np.cross(radial, axis))
    current = orig[:, 1] - orig[:, 0]
    old = np.arctan2((current * outer).sum(-1), (current * radial).sum(-1))
    # Turn at the shoulder instead of rotating a planted pad away from the ground.
    roll = np.full_like(t, np.radians(outward))
    pole = radial * np.cos(old + roll)[:, None] + outer * np.sin(old + roll)[:, None]
    normal = unit(np.cross(pole, axis))
    angle = np.radians(theta)
    distal = np.sqrt(b * b + c * c + 2 * b * c * np.cos(angle))
    distance = norm(ball - upper)
    valid = (distance < a + distal) & (distance > abs(a - distal))
    if not valid.all():
        raise ValueError((name, t[~valid], distance[~valid]))
    x = (distance**2 + a * a - distal**2) / (2 * distance)
    E = upper + axis * x[:, None] + pole * np.sqrt(a * a - x * x)[:, None]
    correction = np.arctan2(c * np.sin(angle), b + c * np.cos(angle))
    W = E + b * rot(normal, correction).apply(unit(ball - E))
    # Blend back in the four transitions using the observed wrist direction, then
    # resolve the two fixed segments. This preserves bone lengths even in the fade.
    partial = (w > 0) & (w < 1)
    original_h = orig[:, 2] - orig[:, 3]
    if partial.any():
        W[partial] = ball[partial] + c * unit(blend(original_h, W - ball, w[:, None])[partial])
    u = unit(W - upper)
    direction = blend(current, E - upper, w[:, None])
    side = unit(direction - u * (direction * u).sum(-1, keepdims=True))
    l = norm(W - upper)
    assert l.max() < a + b and l.min() > abs(a - b)
    along = (a * a - b * b + l * l) / (2 * l)
    elbow[:] = upper + u * along[:, None] + side * np.sqrt(a * a - along * along)[:, None]
    wrist[:] = W
    # Open the toes with the carpus. A sharp angle toward the sole compresses
    # the 93–119 mm skin rings even when the metacarpal itself is straight.
    finger_angle = np.degrees(np.arctan2(toe[:, 2] - ball[:, 2], toe[:, 1] - ball[:, 1]))
    metacarpal = np.degrees(np.arctan2(ball[:, 2] - W[:, 2], ball[:, 1] - W[:, 1]))
    margin = curve(t, [(15, 18), (20, 21), (26, 22), (31, 21), (34, 19), (37, 19), (41, 19), (43, 16)])
    extend = metacarpal + margin - finger_angle
    extra = (extend + np.sqrt(extend**2 + 3.0**2)) * 0.5
    toe[:] = ball + Rot.from_euler("x", (extra * toe_weight)[:, None], degrees=True).apply(toe - ball)
    p[w == 0] = orig[w == 0]
    assert norm(p[:, 0] - orig[:, 0]).max() < 1e-8
    assert norm(p[stance, 3:] - orig[stance, 3:]).max() < 1e-8
    if report:
        angles = measure(p, stance)[0]
        print(
            name,
            "peak reach",
            np.round([ball[:, 1].max(), distance.max(), angles[:, 0].min()], 3),
            "wrist",
            np.round([angles[:, 1].min(), angles[:, 1].max()], 2),
            "min toe",
            round(float(toe[:, 2].min()), 3),
        )
    return p, w > 0


class Patch:
    def __init__(self, src, archive):
        self.book = read(src / "motion.json")
        self.original = (src / "Hound.glb").read_bytes()
        assert (
            digest(src / "Hound.glb") == "6dcc79179fbeaf5274946945c52d651ec7782ead66cfe169b24f5e663748b1e2"
        )
        assert (
            digest(src / "motion.json")
            == "3ae622e0a8d1835ee03305f0d985c3a2a4220189d6524b563ba392bc226c201a"
        )
        size = struct.unpack_from("<I", self.original, 12)[0]
        self.start = 28 + size
        self.scene = json.loads(self.original[20 : 20 + size])
        self.archive = Archive(archive)
        self.parents = {
            self.scene["nodes"][ch]["name"]: node["name"]
            for node in self.scene["nodes"]
            for ch in node.get("children", [])
        }
        self.samples = {}
        for name in CLIPS:
            chain, s, _ = self.archive.chain(name, "R")
            self.samples[name] = (chain[::4], s[::4])

    def view(self, buf, idx):
        a = self.scene["accessors"][idx]
        b = self.scene["bufferViews"][a["bufferView"]]
        assert a["componentType"] == 5126 and "sparse" not in a and "byteStride" not in b
        off = self.start + b.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(buf, dtype="<f4", count=a["count"] * 4, offset=off).reshape(-1, 4), off

    def write(self, dst, outward=9.5, reach=1.0, report=False):
        dst.mkdir(exist_ok=True, parents=True)
        out = bytearray(self.original)
        book = copy.deepcopy(self.book)
        changed = {}
        protected = bytearray(out)
        for name, (p0, stance) in self.samples.items():
            p, moving = solve(name, p0, stance, outward, reach, report)
            action = next(a for a in self.scene["animations"] if a["name"] == name)
            channels = {
                self.scene["nodes"][x["target"]["node"]]["name"]: action["samplers"][x["sampler"]]
                for x in action["channels"]
                if x["target"]["path"] == "rotation"
            }

            def absolute(bone):
                m = Rot.from_quat(self.view(self.original, channels[bone]["output"])[0]).as_matrix()
                return absolute(self.parents[bone]) @ m if bone != "Root" else m

            parent = absolute("ScapR")
            changed[name] = {}
            for j, bone in enumerate(BONES):
                idx = channels[bone]["output"]
                assert channels[bone]["interpolation"] == "LINEAR"
                assert sum(t["output"] == idx for a in self.scene["animations"] for t in a["samplers"]) == 1
                delta = swing(p0[:, j + 1] - p0[:, j], p[:, j + 1] - p[:, j])
                goal = TO_GAME @ delta @ TO_GAME.T @ absolute(bone)
                old, off = self.view(self.original, idx)
                val = Rot.from_matrix(parent.transpose(0, 2, 1) @ goal).as_quat()
                val[(old * val).sum(1) < 0] *= -1
                track, _ = self.view(out, idx)
                track[moving] = val[moving]
                assert np.min((track[1:] * track[:-1]).sum(1)) > 0.85
                changed[name][bone] = np.flatnonzero((track != old).any(axis=1)).tolist()
                for i in changed[name][bone]:
                    a = off + 16 * i
                    protected[a : a + 16] = out[a : a + 16]
                parent = goal
            path = np.asarray(book["clips"][name]["root"])
            # Game paw anchor is a rest point at z=0, rigidly attached to PawFR.
            # Rotate its old displacement about the ball, then put the path back once.
            rest = np.r_[self.book["paw_rest"]["FR"], 1.0]
            begin, count = self.archive.clips[name]
            M = self.archive.mat[begin : begin + count : 4].reshape(len(p), 32, 4, 3)
            world = rest @ M[:, self.archive.bones.index("PawFR")]
            v0 = world @ TO_GAME - np.column_stack([path[:, 1], -path[:, 2], path[:, 1] * 0])
            turn = Rot.from_euler("z", path[:, 3:4])
            arm = turn.inv().apply(v0) - p0[:, 3]
            local = p[:, 3] + Rot.from_matrix(delta).apply(arm)
            paw = turn.apply(local) @ TO_GAME.T + np.column_stack([path[:, 1], path[:, 1] * 0, path[:, 2]])
            for i in np.flatnonzero(moving & ~stance):
                book["clips"][name]["paws"]["FR"][i][1:] = np.round(paw[i], 7).tolist()
        assert protected == out
        (dst / "Hound.glb").write_bytes(out)
        (dst / "motion.json").write_text(
            json.dumps(book, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
        (dst / "keys.json").write_text(json.dumps(changed))
        return changed


if __name__ == "__main__":
    root, archive, out = map(Path, sys.argv[1:4])
    m = Patch(root / "original", archive)
    m.write(out, *map(float, sys.argv[4:]), report=True)
