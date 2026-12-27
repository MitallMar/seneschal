"""Read the fixed HoundTurn02 experiment. No editor, export or asset changes."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import numpy as np

USTYE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(USTYE / "hound01/40-stage/source"))
from ground import read_skin

VERSION = "DI-0001@v10"
FILES = {
    "v02/Hound.glb": "6dcc79179fbeaf5274946945c52d651ec7782ead66cfe169b24f5e663748b1e2",
    "v02/motion.json": "3ae622e0a8d1835ee03305f0d985c3a2a4220189d6524b563ba392bc226c201a",
    "v02/checks.json": "0db860a42fc7b525d448b460d4d71dc9067bd2f6f686682ab2df4af2f4e29b1e",
    "50-trials/Hound02/binds.json": "adb1c1ee6d1e806768bd83c36f5aa1150761e979f79bae50fe5dca5402f03aed",
    "50-trials/Hound02/binds.bin": "4d2f652b513c175d1eceeafef9481f6ecc61d3544871cc8df320279de0af9ef1",
    "50-trials/Original/binds.json": "adb1c1ee6d1e806768bd83c36f5aa1150761e979f79bae50fe5dca5402f03aed",
    "50-trials/Original/binds.bin": "11f0a4e8cd055bf09fc4c6393688351bde76f9c83a90a6fe164ad27d1ded57c6",
    "50-trials/tracks02/Hound.bin": "4d0997155e26662356aaa2ccf60a6df584515e91ba71d02be87954e8ba63a0bc",
    "review/survey02.json": "b899d12abb412f783417d0852dc4e63105b1bd9309c7320e64517000a4ed32bb",
    "review/cross.json": "45eb2324672cdd8dac9b098cf150a13e7460a9aa35940ad53ba3037c539267ad",
    "review/cards.json": "505be65de8da3e27764fa67509840ed45af4720f5bdb9395bc6c82304e3c04a6",
    "review/confirm.json": "cb8833ec8d0c30c3e784cd6b7bb849c228acaa1884c5f678c60262421ec55cbb",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Archive:
    def __init__(self, base):
        check(__debug__, "Run without -O (imported reader uses assertions)")
        for name, sha in FILES.items():
            check(digest(base / name) == sha, f"Unexpected SHA-256: {name}")
        self.checks = read(base / "v02/checks.json")
        self.book = read(base / "v02/motion.json")
        self.survey = read(base / "review/survey02.json")
        self.cross = read(base / "review/cross.json")
        self.confirm = read(base / "review/confirm.json")
        cards = read(base / "review/cards.json")
        self.cards = {x["id"]: x for x in cards}
        self.rest = read(USTYE / "hound01/20-motion/source/rest.json")
        glb = (base / "v02/Hound.glb").read_bytes()
        model = json.loads(glb[20:20 + struct.unpack_from("<I", glb, 12)[0]])
        self.bones = [model["nodes"][j]["name"] for j in model["skins"][0]["joints"]]
        self.faces = np.fromfile(base / "50-trials/tracks02/Hound.bin", "<i4").reshape(-1, 3)
        self.meta, self.mat, self.anchors, self.vertices, self.weights = read_skin(base / "50-trials/Hound02")
        old, self.original, _, v, w = read_skin(base / "50-trials/Original")
        check(old == self.meta and np.array_equal(v, self.vertices) and np.array_equal(w, self.weights),
              "Skin or sampling changed")
        self.clips = self.meta["clips"]
        self.jumps = set(self.checks["jumps"])
        check(len(cards) == len(self.clips) == 33 and len(self.jumps) == 6, "Clip count")
        for group in (self.survey, self.cross["Hound02"], self.book["clips"], self.cards):
            check(set(group) == set(self.clips), "Missing or unexpected clip")
        check(set(self.cross["Original"]) == self.jumps, "Original coverage")
        check(self.meta["hz"] == 240 and self.book["fps"] == 60 and self.meta["samples"] == 6725,
              "Sample grid")
        offset = 0
        for start, n in sorted(self.clips.values()):
            check(start == offset, "Gap or overlap")
            offset += n
        check(offset == self.meta["samples"], "Truncated data")
        for name, (start, n) in self.clips.items():
            check(n == round(self.book["clips"][name]["duration"] * 240) + 1, name)
            if name not in self.jumps:
                sl = slice(start, start + n)
                check(np.array_equal(self.original[sl], self.mat[sl]), name + " unexpectedly changed")

    def patch(self, side):
        # Same ROI and weld as cross.py. Face IDs stay in source order.
        active = self.weights[:, self.bones.index("Carpus" + side)*4+3] > .0001
        faces = self.faces[active[self.faces].any(axis=1)]
        for _ in range(2):
            faces = self.faces[np.isin(self.faces, np.unique(faces)).any(axis=1)]
        ids, ix = np.unique(faces.ravel(), return_inverse=True)
        _, keep, mapping = np.unique(self.vertices[ids].round(5), axis=0, return_index=True, return_inverse=True)
        check(len(faces) == 572, "Patch changed")
        return ids[keep], mapping[ix].reshape(-1, 3), faces

    def chain(self, name, side, old=False):
        start, n = self.clips[name]
        sl = slice(start, start + n)
        clip = self.book["clips"][name]
        mat = (self.original if old else self.mat)[sl].reshape(n, 32, 4, 3)
        joints = [self.bones.index(key + side) for key in ("Arm", "Radius", "Carpus", "PawF")]
        pivots = [self.rest[key] for key in ("shoulder", "elbow", "wrist", "fball", "ftoe")]
        bind = np.array(pivots)[:, [0, 2, 1]] * ([1, 1, -1] if side == "L" else [-1, 1, -1])
        world = np.stack([np.r_[p, 1.] @ mat[:, joints[min(3, i)]] for i, p in enumerate(bind)], axis=1)
        # World in Godot (X,Y,Z) -> body (lateral, forward, up). Remove the parent once.
        keys = np.asarray(clip["root"]).T
        x, z, yaw = [np.interp(np.arange(n) / 240., keys[0], row)[:, None] for row in keys[1:]]
        dx, dy = world[:, :, 0] - x, z - world[:, :, 2]
        local = np.stack([dx*np.cos(yaw) + dy*np.sin(yaw), dy*np.cos(yaw) - dx*np.sin(yaw),
                          world[:, :, 1]], axis=2)
        stance = np.zeros(n, bool)
        drift = np.zeros(n)
        foot = np.r_[self.book["paw_rest"]["F" + side], 1.] @ mat[:, joints[-1]]
        if not old:
            check(np.max(np.abs(foot - self.anchors[sl, "LR".index(side)])) < .00001, "Anchor mismatch")
        for a, b in clip["contacts"]["F" + side]:
            i, j = round(a * 240), round(b * 240) + 1
            check(0 <= i < j <= n and not stance[i:j].any(), "Contact interval")
            stance[i:j] = True
            drift[i:j] = norm(foot[i:j] - foot[i]) * 1000
        return local, stance, drift


def norm(v):
    return np.linalg.norm(v, axis=-1)


def measure(points, stance):
    v = np.diff(points, axis=1)
    length = norm(v)
    check(length.min() > 0 and np.isfinite(points).all(), "Degenerate chain")
    unit = v / length[:, :, None]
    bends = np.degrees(np.arccos(np.clip((unit[:, :-1]*unit[:, 1:]).sum(axis=2), -1, 1)))
    # Signed changes via cross and dot products, independent of the survey's tilt subtraction.
    f, u = v[:, :, 1], v[:, :, 2]
    sine = f[:, :-1]*u[:, 1:] - u[:, :-1]*f[:, 1:]
    cosine = f[:, :-1]*f[:, 1:] + u[:, :-1]*u[:, 1:]
    changes = np.degrees(np.arctan2(sine, cosine))
    score = np.minimum.reduce([-changes[:, 1], changes[:, 2], bends[:, 1], bends[:, 2]])
    back = -1000*f[:, 2]
    return bends, back, score, (~stance) & (back > 30)
