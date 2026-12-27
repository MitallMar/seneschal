"""Independent consumer validation in isolated Blender and self-contained Godot."""

import argparse
import shutil
import sys
from pathlib import Path

from bake import norm, world
from forge import engine
from forge.actions import B2G
from forge.io_core import run
from morph import GLB, HERE, USTYE, WORK, Body, np, read, require, write

sys.path.insert(0, str(USTYE / "hound01/40-stage/source"))
import ground

DCC = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
GODOT = Path("C:/Deepseek/_tools/godot-4.8")


def blender(folder, b, output, clips):
    output.mkdir(parents=True)
    wall = run(
        [
            DCC,
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "4",
            "--python-exit-code",
            "1",
            "--python",
            HERE / "verify_dcc.py",
            "--",
            folder,
            b.kind,
            output,
            *clips,
        ],
        output / "verify.log",
        marker="ROLL_BLENDER_OK",
        timeout=600,
    )
    result = read(output / "reopen.json")
    g = GLB(folder / (b.kind + ".glb"))
    basis = np.eye(4)
    basis[:3, :3] = B2G
    for name in clips:
        report = result["clips"][name]
        with np.load(output / (name + ".npz"), allow_pickle=False) as data:
            order = [data["names"].tolist().index(n) for n in b.names]
            pose = basis @ data["world"][:, order] @ basis.T
            target = g.forward(name, np.arange(len(pose)) / 60) @ g.bind
            report["transform_error"] = float(abs(pose - target).max())
            require(report["transform_error"] < 0.00005, name + " Blender transform")
            require(report["minimum"] >= -5.0, name + " Blender floor")
            if name in ("recover", "spring"):
                require(report["maximum"] <= 5.0, "Blender support")
    result["seconds"] = wall
    write(output / "checked.json", result)
    return result


def godot(folder, b, output, clips, work=WORK):
    exe = engine.runtime(work, GODOT)
    output.mkdir(parents=True)
    model = folder / (b.kind + ".glb")
    version = engine.prepare(exe, output, {"Hound": model}, 60)
    # Copy the actual M2 player and existing probe. Only resource locations change.
    stage = output / "stage"
    base = USTYE / "hound01/40-stage/Stand"
    text = (base / "hound.gd").read_text("utf8")
    require(text.count("res://Hound/") >= 2, "M2 player resources")
    (stage / "hound.gd").write_text(text.replace("res://Hound/", "res://"), "utf8")
    shutil.copyfile(base / "contact.gdshader", stage / "contact.gdshader")
    shutil.copyfile(base / "QA/poses.gd", stage / "poses.gd")
    shutil.copyfile(folder / "motion.json", stage / "motion.json")
    engine.invoke(
        exe,
        output,
        "sample",
        [
            "--headless",
            "--quit-after",
            "40",
            "--script",
            "res://poses.gd",
            "--",
            output.as_posix(),
            "Hound",
            "motion",
            "4",
        ],
    )
    require("RESULT PASS samples=" in (output / "sample.out").read_text("utf8"), "capture")
    book = read(folder / "motion.json")
    data, mats, anchors, rest, dense = ground.read_skin(output)
    require(set(data["clips"]) == set(book["clips"]) and data["hz"] == 240, "Godot clip count")
    g = GLB(model)
    extra = {}
    for name in clips:
        first, n = data["clips"][name]
        w = world(g, book, name)
        require(n == len(w), "sample count")
        # Compare actual material markers, also between keys.
        paw = []
        for k, ids in b.chain.items():
            j = ids[3]
            paw.append((w[:, j] @ g.bind[j] @ np.r_[book["paw_rest"][k], 1])[:, :3])
        dev = norm(np.stack(paw, axis=1) - anchors[first : first + n, :4]) * 1000
        require(dev.max() < 0.3, f"Godot {name} subframe markers {dev.max()}")
        extra[name] = {"marker_mm": float(dev.max()), "samples": n}
        if name in ("recover", "spring"):
            low = (mats[first : first + n, :, 1] @ dense.T).min(1) * 1000
            extra[name].update(ground_max_mm=float(low.max()), ground_min_mm=float(low.min()))
            require(abs(low).max() <= 5.0, "Godot support")
            for k, edge in book["clips"][name]["edges"].items():
                near = norm(rest - b.v[edge["vertex"]])
                require(near.min() < 0.00003, "edge import")
                start, end = np.rint(np.array(edge["window"]) * 240).astype(int)
                points = dense[near.argmin()] @ mats[first + start : first + end + 1]
                err = norm(points - points[0]) * 1000
                extra[name][k] = {
                    "drift_mm": float(err.max()),
                    "height_mm": float(abs(points[:, 1]).max() * 1000),
                }
                require(err.max() < 5 and abs(points[:, 1]).max() < 0.005, "Godot rim")
    ground.analyze(output, book)
    checks = read(output / "ground.json")
    joins = checks["joins"]
    require(any(a == "fall" and c == "recover" for a, c, *_ in joins), "missing fall join")
    require(any(a == "recover" and c == "start" for a, c, *_ in joins), "missing start join")
    if "spring" in clips:
        for edge in [("fall", "spring"), ("spring", "launch"), ("launch", "run")]:
            require(any((a, c) == edge for a, c, *_ in joins), "missing " + str(edge))
    result = {
        "version": version,
        "proof": extra,
        "joins": len(joins),
        "samples": len(mats),
        "worst_join_mm": max(joins, key=lambda row: row[2]),
        "worst_join_deg": max(joins, key=lambda row: row[3]),
        "actions": len(book["clips"]),
    }
    write(output / "checked.json", result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("app", choices=["godot", "blender"])
    parser.add_argument("kind", nargs="?", default="Hound")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--clips", nargs="+", default=["fall", "recover"])
    a = parser.parse_args()
    folder = a.folder.resolve()
    print(
        (blender if a.app == "blender" else godot)(
            folder, Body(a.kind), a.out or folder / a.app, a.clips
        )
    )
