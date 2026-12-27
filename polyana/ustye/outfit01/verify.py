"""Independent acceptance of the exported outfits, poses, controls and saved GPU snapshots."""

import sys
from pathlib import Path

import numpy as np
from base import Glb, read, require, save, sha
from film import ORDER
from reading import Actor
from scipy.spatial import cKDTree


def retained(path):
    report = read(path / "fit.json")
    for tag in ("detail", "lod"):
        mesh = report["meshes"][tag]
        require(mesh["sha256"] == sha(path / (tag + ".glb")), "mesh changed")
        require(mesh["parts"] == sha(path / (tag + "_parts.json")), "parts changed")
    return report


def scene(path):
    dirs = path / "film19/frames"
    data = read(dirs / "observations.json")
    rows = read(dirs / "requests.json")
    require(len(data) == len(rows) == 70, "missing view")
    actor = Actor(path / "orc_m19/detail.glb")
    result = {}
    for row in rows:
        if not row.get("bake"):
            continue
        key = row["id"]
        frozen = data[key]
        frame = actor.g.pose(row["clip"], [row["frame"] / 60])[0]
        skin = frame @ actor.ibm
        errors = {}
        for name, obj in actor.items.items():
            vertices = obj.pose(skin)[np.unique(obj.f)]
            dump = dirs / (key + "_" + name.replace(".", "_") + ".bin")
            actual = np.fromfile(dump, dtype="<f4").reshape(-1, 3)[:, [0, 2, 1]] * [
                1000,
                -1000,
                1000,
            ]
            errors[name] = max(
                float(cKDTree(a).query(b)[0].max())
                for a, b in ((vertices, actual), (actual, vertices))
            )
        joints = {
            n: float(
                np.linalg.norm(
                    frame[actor.g.names[n], :3, 3]
                    - np.array(frozen[n])[[0, 2, 1]] * [1000, -1000, 1000]
                )
            )
            for n in ("Pelvis", "Hand.L", "Head", "Mantle", "ShieldHook", "MaulHook")
        }
        result[key] = {"mesh": errors, "joints": joints}
        print(
            key,
            max(errors, key=errors.get),
            round(max(errors.values()), 4),
            round(max(joints.values()), 5),
        )
    return result


def compare_motion(actor, src):
    g = actor.g
    t = np.arange(77) / 120
    original = src.pose("Climb", t)
    main = g.pose("Climb", t)[:, : len(src.nodes)]
    err = float(np.max(abs(original - main)))
    require(err < 1e-5, "base climb changed")
    gear = g.pose("ClimbGear", t)[:, : len(src.nodes)]
    drift = {}
    for name in (
        "Root",
        "Pelvis",
        "Thigh.R",
        "Thigh.L",
        "Shin.L",
        "Shin.R",
        "Foot.L",
        "Foot.R",
        "Head",
        "Hand.L",
    ):
        i = g.names[name]
        diff = np.linalg.norm((gear - main)[:, i, :3, 3], axis=1)
        if name == "Hand.L":
            drift["wrist_key_mm"] = float(diff[18:35:2].max())
            drift["wrist_support_mm"] = float(diff[18:35].max())
        drift[name] = float(diff.max())
        if name not in ("Hand.L", "Head"):
            require(drift[name] < 1e-6, name)
    require(drift["wrist_key_mm"] < 0.01 and drift["wrist_support_mm"] < 2.1, "wrist drift")
    return {"unchanged_primary": err, "drift_mm": drift}


def accept(work, output):
    results = {"figures": {}}
    renders = scene(work)
    peak = max(v for row in renders.values() for v in row["mesh"].values())
    require(peak < 0.25, "Godot differs from export")
    results["godot"] = renders
    for name in ORDER:
        folder = work / (name + "19")
        fit = retained(folder)
        data = results["figures"][name] = {}
        contacts = read(folder / ("full.json" if name == "orc_m" else "grip.json"))
        for k, r in contacts.items():
            a = Actor(folder / (k + ".glb"))
            require(a.g.sha == r.get("sha256", r.get("file")), "wrong surfaces")
            stats = a.mesh_stats()
            n = sum(s["faces"] for s in stats.values())
            require(len(stats) == 27 and n == fit["meshes"][k]["triangles"], "wrong mesh count")
            require(
                not any(s["degenerate"] for s in stats.values()),
                "degenerate faces " + name + "/" + k,
            )
            row = data[k] = {
                "sha256": a.g.sha,
                "faces": n,
                "nodes": len(stats),
                "keys": sorted(a.g.clips),
            }
            if name == "orc_m":
                src = Glb(
                    Path("C:/Polyana/Dolya/art")
                    / read(work / "sources.json")["DI-0108@watch01/orc_m_boot_pose"]["path"]
                )
                require(src.sha == fit["boot_pose"], "pose changed")
                row["compare"] = compare_motion(a, src)
                expected = {
                    "Rest": 1,
                    "Watch": 321,
                    "Walk": 165,
                    "Climb": 77,
                    "Block": 145,
                    "Bend": 241,
                    "Turn": 289,
                    "ClimbGear": 77,
                    "Grasp": 241,
                }
                require(r["coverage"] == expected and len(r["pairs"]) == 351, "missing coverage")
                hits = r["overlap"]
                row["checks"] = len(r["pairs"]) * sum(expected.values())
                row["overlap"] = {
                    pair: {
                        clip: {"samples": len(frames), "worst": max(frames, key=lambda x: x[1])}
                        for clip, frames in cases.items()
                    }
                    for pair, cases in hits.items()
                }
                row["cuff_hits"] = len(r["cuff"])
                row["contact_samples"] = sum(
                    len(times) for v in hits.values() for times in v.values()
                )
                for key in [
                    "EQ13.R/E31",
                    "EQ13.L/E11",
                    "E11/E31",
                    "Body/E16",
                    "E16/E31",
                    "E18.L/EQ14.L",
                    "EQ13.L/E18.L",
                    "EQ13.R/E18.R",
                ]:
                    require(key not in hits, "contact " + key)
                print("full", k, row["checks"], row["contact_samples"], len(hits), row["cuff_hits"])
            else:
                for clip, frames in [("Watch", 321), ("Grasp", 241)]:
                    result = r["results"][clip]
                    require(
                        result["samples"] == frames
                        and min(result["control"]) > 0
                        and not result["crossings"],
                        "grip failed " + name,
                    )
                    row[clip] = result
    for folder in ("common19", "studio19"):
        saved = read(work / folder / "master.json")
        require(
            saved == read(work / folder / "opened.json") and not saved["external"], "master changed"
        )
        results[folder] = saved
    save(output, results)
    print("OUTFIT_VERIFIED", len(results["figures"]))


if __name__ == "__main__":
    accept(*map(Path, sys.argv[1:]))
