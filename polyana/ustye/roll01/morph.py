"""M2 adapter: measured personal geometry, joint frames and pose observations."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
USTYE = HERE.parent
sys.path.insert(0, str(USTYE / "creatures01"))
from forge.gltf import GLB, np
from forge.io_core import read, require, sha, sources, write
from kinetic import Skin, act, centre, mat, norm, rv, tr, transforms

__all__ = [
    "GLB",
    "HERE",
    "LEGS",
    "LOCKS",
    "PROFILE",
    "USTYE",
    "WORK",
    "Body",
    "np",
    "read",
    "require",
    "sha",
    "tag",
    "write",
]

WORK = Path("C:/Polyana/_work/Ustye/Roll01")
PROFILE = read(HERE / "body.json")
LOCKS = read(USTYE / "workshop/kinematics/borzye/inputs.json")["catalog"]
LEGS = ("FL", "FR", "HL", "HR")


def inputs(work, kind):
    ref = PROFILE["forms"][kind]["id"]
    slots = LOCKS[ref]
    files = sources({ref: slots})
    folder = work / "input" / kind
    folder.mkdir(exist_ok=True, parents=True)
    names = {"glb": kind + ".glb", "motion": "motion.json"}
    for role, name in names.items():
        p = files[f"{ref}/{role}"]
        q = folder / name
        if not q.exists():
            shutil.copyfile(p, q)
        require(not p.samefile(q) and sha(p) == sha(q) == slots[role], f"{kind} {role}")
    return folder


def tag(n):
    return n[:-1] if n[-1] in "LR" else n


class Body:
    def __init__(self, kind="Hound", work=WORK):
        self.kind, self.spec = kind, PROFILE["forms"][kind]
        self.path = inputs(work, kind)
        g = self.g = GLB(self.path / (kind + ".glb"))
        self.book = read(self.path / "motion.json")
        self.names = g.names
        self.id = {n: i for i, n in enumerate(self.names)}
        require(
            len(self.id) == 32 and g.names[0] == "Root" and all(j < i for i, j in enumerate(g.parent)),
            "M2 topology",
        )
        require(set(self.book["clips"]) == set(g.clips) and self.book["fps"] == 60, "clip set")
        self.par = np.maximum(0, g.parent)
        self.rest = g.forward()[0]
        self.r = self.rest[:, :3, 3]
        require(abs(self.rest @ g.bind - np.eye(4)).max() < 1.0e-5, "neutral skeleton")
        self.link = self.r - self.r[self.par]
        self.height = self.r[self.id["Pelvis"], 1]
        self.span = self.r[self.id["Pelvis"], 2] - self.r[self.id["Chest"], 2]
        self.v, j, w, self.f = g.geometry()
        self.dominant = j[np.arange(len(w)), np.argmax(w, 1)]
        self.parts = np.array([tag(n) for n in self.names])[self.dominant]
        self.skin = Skin(self.v, j, w, g.bind)
        A, B, C = self.v[self.f].transpose(1, 0, 2)
        area = norm(np.cross(B - A, C - A))
        self.area = np.bincount(self.f.ravel(), weights=area.repeat(3), minlength=len(self.v))
        masses = PROFILE["mass"] | self.spec.get("masses", {})
        self.m = np.array([masses.get(tag(n), 0) for n in self.names])
        require((self.m[1:] > 0).all(), "missing mass")
        self.local_com = np.zeros_like(self.r)
        self.proxy = []
        for i, n in enumerate(self.names[1:], 1):
            use = self.dominant == i
            pts = self.v[use] - self.r[i]
            weights = self.area[use]
            if len(pts) == 0:
                require(tag(n) == "Scap", "unmeasured segment")
                pts = np.stack([np.zeros(3), self.link[self.id["Arm" + n[-1]]]])
                weights = np.ones(2)
            center = np.average(pts, weights=weights, axis=0)
            self.local_com[i] = center
            # Area weighted PCA, outer ellipsoid for visual comparison. Not an exact hull.
            _, basis = np.linalg.eigh(((pts - center) * weights[:, None]).T @ (pts - center))
            half = np.max(abs((pts - center) @ basis), axis=0)
            self.proxy.append(
                {"bone": i, "c": center.tolist(), "basis": basis.tolist(), "half": half.tolist()}
            )
        self.chain, self.marker, self.length = {}, {}, {}
        for leg in LEGS:
            chain = PROFILE["chains"][leg[0]]
            ids = [self.id[n + leg[1]] for n in chain["joints"]]
            self.chain[leg] = ids
            require(list(self.par[ids[1:]]) == ids[:-1], "chain definition")
            self.length[leg] = norm(self.link[ids[1:]])
            self.marker[leg] = np.asarray(self.book["paw_rest"][leg]) - self.r[ids[-1]]
        self.start = self.sample("fall", [-1])
        self.end = self.sample("fall", [0])

    def sample(self, clip, frames):
        t = np.asarray(frames) / 60.0
        g = self.g.forward(clip, np.where(t < 0, self.book["clips"][clip]["duration"], t))
        p = g[..., :3, 3]
        d = mat(rv(g[..., :3, :3] @ tr(self.rest[:, :3, :3])))
        return p, d

    def mesh(self, p, d, ids=None):
        return self.skin.points(transforms(p, d, self.rest), ids)

    def center(self, p, d):
        return centre(p, d, self.m, self.local_com)

    def pads(self, p, d):
        return np.stack(
            [p[..., a[-1], :] + act(d[..., a[-1], :, :], self.marker[k]) for k, a in self.chain.items()],
            -2,
        )

    def describe(self):
        return {
            "form": self.kind,
            "id": self.spec["id"],
            "hashes": LOCKS[self.spec["id"]],
            "neutral": self.rest.tolist(),
            "parents": self.par.tolist(),
            "names": self.names,
            "dimensions": np.ptp(self.v, axis=0).tolist(),
            "mass": self.m.tolist(),
            "volumes": self.proxy,
            "lengths": {k: v.tolist() for k, v in self.length.items()},
            "paw_rest": self.book["paw_rest"],
        }
