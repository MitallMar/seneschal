"""Common inputs. Work in the Rig01 rest frame in millimetres. No mutation of catalogue assets."""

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
from equipment.catalog import Catalog
from equipment.common import BLENDER, FROZEN_SCULTA as SCULTA, fresh, read, require, save, sha
from equipment.glb import YUP, Glb
from equipment.records import BOOK
from equipment.rig import Body, joined, points

__all__ = [
    "BLENDER",
    "CFG",
    "DESIGN",
    "GEAR",
    "HERE",
    "RIGS",
    "SCRIPTS",
    "SCULTA",
    "YUP",
    "Body",
    "Catalog",
    "Glb",
    "T",
    "fresh",
    "joined",
    "norm",
    "np",
    "points",
    "ramp",
    "read",
    "require",
    "save",
    "sha",
    "side",
    "transfer",
    "trunk",
    "unit",
    "vec",
]
DESIGN = read(HERE / "design.json")
CFG = DESIGN["construction"]
RIGS = BOOK["rig01"]
GEAR = DESIGN["pattern"]
vec = lambda *x: np.array(x, dtype=float)


def side(s):
    return ".L" if s > 0 else ".R"


def norm(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def ramp(x, a, b):
    f = np.clip((x - a) / (b - a), 0, 1)
    return f * f * (3 - 2 * f)


def T(origin, axes=np.eye(3)):
    result = np.eye(4)
    result[:3, :3] = np.array(axes).T
    result[:3, 3] = origin
    return result


def trunk(v, H):
    """Same spine ownership as Rig01. Flexible pieces use this, rigid plates use one bone."""
    t = v[:, 2] / H * 1000
    remain = np.ones(len(t))
    w = {}
    for bone, lo, hi in [("Pelvis", 572, 643), ("Spine", 651, 730), ("Ribs", 722, 791)]:
        k = ramp(t, lo, hi)
        w[bone] = remain * (1 - k)
        remain *= k
    w["Chest"] = remain
    return w


def transfer(source, root, art=None):
    d = fresh(root)
    src = Catalog(source, art)
    slots = {}

    def add(ref, slot):
        addr = ref + "/" + slot
        path = src.file(ref, slot)
        slots[addr] = {"sha256": src.inputs[addr], "path": path.relative_to(src.art).as_posix()}

    for key in ("E37", "E11", "E21", "EQ34", "E31"):
        for s in ("glb", "lod"):
            add(GEAR[key], s)
    for s in ("recipe", "wide_recipe", "rigid", "rigid_lod", "checks"):
        add(GEAR["E18"], s)
    for s in ("design", "limits", "cast", "motion"):
        add(GEAR["EQ14"], s)
    for name, ref in RIGS.items():
        for s in ("glb", "bind"):
            add(ref, s)
        for s in ("glb", "lod", "recipe"):
            add(GEAR["EQ14"], ("" if name == "human_m" else name + "_boot_") + s)
        add(GEAR["EQ14"], name + "_shoes")
        add(GEAR["EQ14"], name + "_boot_pose")
        for s in ("glb", "lod", "recipe"):
            add("DI-0107@pilot01", ("" if name == "human_m" else name + "_") + s)
    save(d / "sources.json", slots)
    print("verified DI inputs", len(slots))


if __name__ == "__main__":
    transfer(Path.cwd(), Path(sys.argv[1]))
