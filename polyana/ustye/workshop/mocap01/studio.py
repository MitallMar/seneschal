"""Calibrated virtual cameras, observation-only interchange. No solve may access truth here."""

import hashlib
import json
import numpy as np
from scipy.spatial.transform import Rotation
from types import SimpleNamespace

VENDOR = "2b94937fb532942ad8c54958d4263fcbf87d44da"
CORE = ["alert", "strike", "run", "trot", "leapLeft90", "leapLeft180", "walk", "leapLeft360"]
# Base runs cover all 33 clips. All other conditions cover CORE only.
TESTS = [
    "clean",
    "side_top",
    "three",
    "noise1",
    "noise3",
    "noise3x3",
    "one_hidden",
    "blind",
    "lag",
    "sync",
    "swap",
    "world",
    "tagged",
    "noise3tag",
]
CAMERAS = {
    "front": [[-1, 0, 0], [0, 0, -1]],
    "side": [[0, 1, 0], [0, 0, -1]],
    "top": [[0, 1, 0], [1, 0, 0]],
}
FOCUS = {
    "alert": 25,
    "strike": 11,
    "run": 22,
    "trot": 26,
    "leapLeft90": 17,
    "leapLeft180": 22,
    "leapLeft360": 31,
    "walk": 32,
}
C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])  # Blender to game


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, indent=1, default=lambda x: x.tolist()),
        encoding="utf-8",
    )


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def norm(x):
    return np.linalg.norm(x, axis=-1)


def mv(a, b):
    return (a @ b[..., None])[..., 0]


def tr(a):
    return a.swapaxes(-1, -2)


def pose_path(clip, n):
    keys = np.asarray(clip["root"])
    t = np.linspace(0, keys[-1, 0], n)
    x, z, yaw = [np.interp(t, keys[:, 0], vals) for vals in keys[:, 1:].T]
    return Rotation.from_euler("z", yaw[:, None]).as_matrix(), np.stack([x, -z, 0 * x], -1)


class Rig:
    def __init__(self, base):
        fixture = base / "fixture"
        self.alias = read(fixture / "aliases.json")
        raw = read(fixture / "rig/rig.json")["bones"]
        self.names = list(self.alias)
        labels = list(self.alias.values())
        assert len(labels) == 32 and labels == [b["name"] for b in raw]
        self.parent = np.array([labels.index(b["parent"]) if b["parent"] else -1 for b in raw])
        assert all(self.parent < np.arange(len(raw)))
        self.index = self.names.index
        rest = np.array([b["rest"] for b in raw])
        self.G = rest[:, :3, :3]
        self.P = rest[:, :3, 3]
        self.length = np.array([b["length"] for b in raw])
        self.links = self.G[:, :, 1] * self.length[:, None]
        self.child = {j: list(np.flatnonzero(self.parent == j)) for j in range(len(raw))}
        self.order = {v: k for k, v in self.alias.items()}

    def markers(self, kps):
        self.kps = kps
        self.labels = [k[0] for k in kps]
        self.bone = np.array([self.index(self.order[k[1]]) for k in kps])
        offset = []
        for j, (_, _, f) in zip(self.bone, kps):
            offset.append(self.links[j] * f if np.isscalar(f) else np.array(f) - self.P[j])
        self.offset = np.array(offset)
        self.u = mv(tr(self.G[self.bone]), self.offset)
        assert np.array_equal(self.bone[:31], np.arange(1, 32)) and norm(self.offset[:31]).max() == 0
        return self

    def points(self, G, P):
        return P[:, self.bone] + mv(G[:, self.bone], self.u)

    def truth(self, base, name, world=False):
        with np.load(base / "truth" / f"{name}.npz") as raw:
            assert raw["names"].tolist() == self.names
            G, P = raw["G"], raw["P"]
        if world:
            clip = read(base / "original/motion.json")["clips"][name]
            R, xyz = pose_path(clip, len(G))
            G[:, 1:] = R[:, None] @ G[:, 1:]
            P[:, 1:] = mv(R[:, None], P[:, 1:]) + xyz[:, None]
        return G, P


def cases(base):
    names = sorted(p.stem for p in (base / "truth").glob("*.npz"))
    assert len(names) == 33 and set(CORE) <= set(names)
    return [
        (clip, mode)
        for mode in TESTS
        for clip in (CORE + [n for n in names if n not in CORE] if mode == "clean" else CORE)
    ]


def cameras(mode):
    names = (
        ["side", "top"]
        if mode == "side_top"
        else ["front", "side", "top"]
        if mode in ("three", "noise3x3")
        else ["front", "side"]
    )
    scale = 165.0 if mode == "world" else 280.0
    centre = np.array([0.0, 1.25 if mode == "world" else 0.0, 0.7])
    matrices = np.array([CAMERAS[n] for n in names], float) * scale
    offsets = np.array([480.0, 360.0]) - matrices @ centre
    return names, matrices, offsets


def panels(d):
    return [
        dict(
            name=name,
            retimed=True,
            cam=SimpleNamespace(type="ortho", A=a, b=b, w=960, h=720, px_per_unit=float(norm(a[0]))),
        )
        for name, a, b in zip(d["views"], d["A"], d["b"])
    ]


def project(X, A, b):
    return np.einsum("tki,vji->tvkj", X, A) + b[:, None]


def synthesize(rig, base, clip, mode):
    from video2rig.reader.sync import align

    assert mode in TESTS
    G, P = rig.truth(base, clip, mode == "world")
    X = rig.points(G, P)
    names, A, b = cameras(mode)
    uv = project(X, A, b)
    if uv.min() < 0 or np.any(uv >= [960, 720]):
        raise ValueError(f"outside cameras: {clip} {mode} {uv.min()} {uv.max((0, 1, 2))}")
    conf = np.ones(uv.shape[:-1])
    seed = int.from_bytes(hashlib.sha256(clip.encode()).digest()[:4], "little")
    i = FOCUS.get(clip, len(X) // 2)
    hit = slice(i - 3, i + 4)
    if mode.startswith("noise"):
        # Keep noise in the first two panels identical for the two/three camera test.
        rng = np.random.default_rng(seed)
        noise = rng.standard_normal((len(names), len(uv), 56, 2))
        if len(rig.kps) > 56:
            more = rng.standard_normal((len(names), len(uv), len(rig.kps) - 56, 2))
            noise = np.concatenate([noise, more], axis=2)
        uv += int(mode[5]) * noise.swapaxes(0, 1)
    if mode in ("one_hidden", "blind"):
        for label in ("Radius.L", "Carpus.L"):
            j = rig.labels.index(label)
            conf[hit, 1 if mode == "one_hidden" else slice(None), j] = 0
        uv[conf == 0] = 0
    if mode in ("lag", "sync"):
        uv[:, 0] = uv[np.minimum(np.arange(len(uv)) + 1, len(uv) - 1), 0]
    if mode == "swap":
        for name in ("Radius", "Carpus", "PawF"):
            for j, label in enumerate(rig.labels):
                if not label.startswith(name + ".L"):
                    continue
                other = rig.labels.index(label.replace(".L", ".R"))
                uv[hit, 1, [j, other]] = uv[hit, 1, [other, j]]
    record = dict(
        uv=uv,
        conf=conf,
        A=A,
        b=b,
        views=names,
        kps=json.dumps(rig.kps),
        seconds=np.arange(len(X)) / 60,
        world=mode == "world",
    )
    if mode == "sync":
        v = panels(record)
        record["uv"], record["conf"], rec = align(v, uv, conf, rig.kps, log=lambda *_: None)
        record["alignment"] = json.dumps(rec)
    return record


def load_obs(file):
    with np.load(file, allow_pickle=False) as data:
        d = {k: v for k, v in data.items()}
    uv, w = d["uv"], d["conf"]
    d["kps"] = json.loads(str(d["kps"]))
    d["views"] = d["views"].tolist()
    t, V, K = len(d["seconds"]), len(d["views"]), len(d["kps"])
    if uv.shape != (t, V, K, 2) or w.shape != (t, V, K) or t < 3 or not np.isfinite(uv).all():
        raise ValueError("Malformed observations")
    if not np.all((w >= 0) & (w <= 1)) or not np.allclose(d["seconds"], np.arange(t) / 60):
        raise ValueError("Confidence/time mismatch")
    if len(set(d["views"])) != V or np.linalg.matrix_rank(d["A"].reshape(-1, 3)) != 3:
        raise ValueError("Underdetermined camera pair")
    return d
