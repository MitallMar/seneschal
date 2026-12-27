"""Greaves01. Local +Z points from ankle to knee, X is lateral on both sides."""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = (
    HERE / "scripts"
    if (HERE / "scripts/equipment").is_dir()
    else HERE.parents[1] / "codex-skills/packages/equipment-workshop/scripts"
)
sys.path.insert(0, str(SCRIPTS))
from equipment.common import fresh, read, require, save, sha
from equipment.rig import TAGS, Body, points

__all__ = [
    "HERE",
    "RECIPE",
    "SCRIPTS",
    "TAGS",
    "Body",
    "Leg",
    "directions",
    "fresh",
    "legs",
    "np",
    "points",
    "positions",
    "ramp",
    "read",
    "require",
    "save",
    "sha",
    "transform",
    "unit",
]

RECIPE = read(HERE / "design.json")


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def directions(deg):
    a = np.deg2rad(deg)
    return np.stack((np.sin(a), -np.cos(a)), axis=-1)


def transform(x, y, z, origin):
    m = np.eye(4)
    m[:3, :3] = np.column_stack([x, y, z])
    m[:3, 3] = origin
    return m


class Leg:
    def __init__(self, body, tag):
        self.body = body
        self.tag = tag
        self.names = body.g.names
        self.bones = [self.names[k + tag] for k in ("Thigh", "Shin", "Foot", "Toe")]
        self.hip, self.knee, self.ankle, self.ball = [
            np.array(body.spec["joints"][k + tag]) for k in ("hip", "knee", "heel", "ball")
        ]
        self.sign = 1 if tag == ".L" else -1
        self.L = float(np.linalg.norm(self.knee - self.ankle))
        self.H = body.spec["height_mm"]
        self.z = unit(self.knee - self.ankle)
        # Keep the crest above the tibia, with the natural turnout of the foot.
        y = unit((self.ankle - self.ball) * [1.0, 1.0, 0.0])
        x = np.cross(y, [0.0, 0.0, 1.0])
        self.boot = transform(x * self.sign, y, [0.0, 0.0, 1.0], self.ankle * [1, 1, 0])
        x = unit(np.cross(y, self.z))
        self.mount = transform(x * self.sign, np.cross(self.z, x), self.z, self.ankle)
        self.bone = self.bones[1]
        owned = (np.isin(body.ids, self.bones) * body.weights).sum(1) > 0.45
        self.mask = owned & (body.v[:, 2] < self.knee[2] + self.L * 0.45)
        self.faces = body.f[self.mask[body.f].all(1)]

    def frame(self, pose):
        return pose[self.bone] @ self.mount

    def local(self, positions):
        return (positions - self.ankle) @ self.mount[:3, :3]

    def wedges(self, frame):
        verts = points(np.linalg.inv(frame), self.body.v)
        return verts[self.faces].reshape(-1, 3, 3)


def positions(body, rate):
    yield "Rest", 0, body.g.pose()[0] @ body.ibm
    yield from body.poses(rate)


def legs(body):
    return [Leg(body, tag) for tag in TAGS]
