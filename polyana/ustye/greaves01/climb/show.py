"""Direct Godot samples of DI-0045 in the recorded EQ14 study. No retargeting."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from base import fresh, read, require, save, sha
from equipment.glb import YUP, Glb
from equipment.review import GODOT

ART = Path("C:/Polyana/Dolya/art/Greaves01/v01")
ROOM = ART / "room"


def prepare(work):
    project = fresh(work / "stage")
    avatar = fresh(project / "orc_m")
    row = next(x for x in read(ROOM / "cast.json") if x["key"] == "orc_m")
    save(project / "cast.json", [row])
    for rel in ("body.glb", "boot_motion.glb", "boots.glb", "boot/steel.glb"):
        p = ROOM / "orc_m" / rel
        dst = avatar / rel
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(p, dst)
        require(sha(p) == sha(dst), rel)
    shutil.copyfile(ROOM / "stage.gd", project / "stage.gd")
    (project / "project.godot").write_text(
        """config_version=5
[application]
config/name="EQ14 Climb"
[display]
window/size/viewport_width=960
window/size/viewport_height=1080
[rendering]
renderer/rendering_method="gl_compatibility"
anti_aliasing/quality/msaa_3d=2
""",
        encoding="utf-8",
    )
    return project


def plan(test):
    rows = []
    for mode, start, end, slow, az, el, size, focus in [
        ("full", 0, 38, 8, 72, 8, 3.72, [0, 1.35, 0.635]),
        ("pelvis", 3, 34, 10, 87, 6, 2.50, [0, 1.53, 0.61]),
        ("wrist", 8, 25, 16, 74, 7, 0.99, [0.40, 1.308, 0.915]),
    ]:
        samples = (np.arange((end - start) * slow // 2 + 1) / (slow // 2) + start).tolist()
        if test:
            samples = {
                "full": [0, 15, 21, 38],
                "pelvis": [4, 21, 33],
                "wrist": [10, 17, 21, 23, 25],
            }[mode]
        for frame in samples:
            rows.append(
                {
                    "mode": mode,
                    "frame": frame,
                    "slow": slow,
                    "az": az,
                    "el": el,
                    "size": size,
                    "focus": focus,
                    "id": len(rows),
                }
            )
    for f in ("body.glb", "boot_motion.glb"):
        glb = Glb(ROOM / "orc_m" / f)
        require(abs(glb.duration("Climb") * 60 - 38) < 0.001, f)
        poses = glb.pose("Climb", np.array([r["frame"] for r in rows]) / 60)
        for k, key in (("hips", "Pelvis"), ("hands", "Hand.L")):
            coords = poses[:, glb.names[key], :3, 3] @ YUP * 0.001
            for r, pt in zip(rows, coords):
                r.setdefault(k, []).append(pt.tolist())
    return rows


def render(work, output, test):
    project = prepare(work) if not (work / "stage").exists() else work / "stage"
    shutil.copyfile(HERE / "compare.gd", project / "compare.gd")
    rows = plan(test)
    save(fresh(output) / "plan.json", rows)
    cmd = [
        GODOT,
        "--audio-driver",
        "Dummy",
        "--windowed",
        "--resolution",
        "960x1080",
        "--position",
        "-32000,-32000",
        "--disable-vsync",
        "--path",
        project,
        "--script",
        "res://compare.gd",
        "--quit-after",
        "4000",
        "--",
        output.resolve(),
    ]
    log = output / "godot.log"
    with log.open("xb") as file:
        p = subprocess.run(
            cmd,
            stdout=file,
            stderr=subprocess.STDOUT,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=600,
        )
    lines = log.read_text("utf8", errors="replace")
    require(
        not p.returncode and f"CLIMB_OK {2 * len(rows)}" in lines and "ERROR:" not in lines,
        lines[:600],
    )
    verify(output, rows)


def verify(output, rows):
    data = read(output / "poses.json")
    peak = 0.0
    for i, r in enumerate(rows):
        a, b = data[i], data[len(rows) + i]
        require(a["cam"] == b["cam"] and a["field"] == b["field"], "camera mismatch")
        for j, q in enumerate([a, b]):
            require(
                abs(q["frame"] - r["frame"]) < 0.0002 and q["side"] == j and q["key"] == i,
                "phase mismatch",
            )
            for part, track in [("hip", "hips"), ("wrist", "hands")]:
                peak = max(peak, 1000 * np.linalg.norm(np.array(q[part]) - r[track][j]))
    print(len(rows), "pairs, peak error (mm)", round(peak, 4), flush=True)
    require(peak < 0.25, "socket error")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("run")
    p.add_argument("--probe", action="store_true")
    args = p.parse_args()
    render(args.work, args.work / args.run, args.probe)
