"""Check the frozen DI bracer cuts, two finishes, both meshes and both sides in Blender."""

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "codex-skills/packages/equipment-workshop/scripts"
sys.dont_write_bytecode = True

BODY = "DI-0045@rig01"
REF = "DI-0107@fit02"
LEG = "DI-0108@watch01"
VARIANTS = {
    "base": ("rigid", "rigid_lod"),
    "finish": ("match", "match_lod"),
    "wide": ("wide_glb", "wide_lod"),
}
COUNTS = {
    "Bend": 482,
    "Block": 290,
    "Climb": 154,
    "Turn": 578,
    "Walk": 330,
    "Watch": 642,
}


def inputs(name):
    detail, lod = VARIANTS.get(name, VARIANTS["base"])
    request = {
        "schema": "equipment.outfit/1",
        "body": BODY + "/glb",
        "bind": BODY + "/bind",
        "pose": "source",
        "sampling": {"clips": list(COUNTS), "rest": False, "hz": 120},
        "method": "Rig01/Sleeve · Blender BVH · 120 Hz · rigid/1",
        "views": ["field16", "field32", "inventory", "back"],
        "states": ["on", "off", "transitions"],
        "items": {
            "bracer": {
                "ref": REF,
                "sides": [".L", ".R"],
                "detail": REF + "/" + detail,
                "lod": REF + "/" + lod,
                "mount": BODY + "/bind",
                "guide": REF + ("/wide_recipe" if name == "wide" else "/recipe"),
                "outer": "mesh",
                "on": ["body"],
                "weights": "none",
                "limits": "none",
                "displacement": "none",
            }
        },
    }
    if name not in VARIANTS:
        mode = "boot" if name.endswith("_boot") else "bare"
        prefix = LEG + "/orc_m_" + mode + "_"
        limits = LEG + "/limits" if name.startswith("derived_") else "none"
        request["sampling"]["clips"] = ["Climb"]
        request["items"]["greave"] = {
            "ref": LEG,
            "sides": [".L", ".R"],
            "detail": prefix + "glb",
            "lod": prefix + "lod",
            "mount": LEG + "/cast",
            "guide": prefix + "recipe",
            "outer": "mesh",
            "on": ["body"],
            "weights": "none",
            "displacement": "none",
            "limits": limits,
        }
        if mode == "boot":
            request["items"]["greave"]["on"].append("shoes")
            request["items"]["shoes"] = {
                "ref": "E19@watch01-fixture",
                "sides": [".L", ".R"],
                "detail": LEG + "/orc_m_shoes",
                "lod": LEG + "/orc_m_shoes",
                "mount": BODY + "/bind",
                "guide": LEG + "/design",
                "outer": "mesh",
                "on": ["body"],
                "weights": "none",
                "displacement": "none",
                "limits": limits,
            }
        if name.startswith("derived_"):
            request["pose"] = prefix + "pose"
    return request


def climb(rig, arm, legs, pose, cast, dest, mode_suffix):
    """Direct world-space cross-check against the shared relative-frame test."""
    import numpy as np
    from equipment.common import read, require, save
    from equipment.glb import Glb
    from equipment.rig import TAGS, Body, points
    from equipment.screen import Rigid, tree

    body = Body(rig)
    (record,) = [rec for rec in read(cast) if rec["key"] == body.name]
    require(record["source"] == body.g.sha, "wrong greave mounts")
    outputs = {}
    for mode, g in (
        ("source_" + mode_suffix, body.g),
        ("derived_" + mode_suffix, Glb(pose)),
    ):
        require(
            g.nodes == body.g.nodes
            and all(
                np.array_equal(a, b)
                for a, b in zip(body.g.skin(), g.skin(), strict=True)
            ),
            "incompatible clip",
        )
        poses = g.pose("Climb", np.arange(77) / 120) @ body.ibm
        out = outputs[mode] = {
            "pose": g.sha,
            "arm_body": [],
            "arm_leg": [],
            "controls": [],
            "pairs": 0,
            "arm_tests": 0,
            "independent": 0,
        }
        for lod, (a, b) in enumerate(zip(arm, legs, strict=True)):
            cuff, plate = Rigid(a), Rigid(b)
            identity = np.eye(4)
            out["controls"].append(cuff.contact(plate, identity, identity))
            for n, m in enumerate(poses):
                world = body.skin(m)
                for side in TAGS:
                    u = body.frame(side, m)
                    local = body.local(side, world, m)
                    lo, hi = cuff.bounds
                    tri = local[body.f]
                    mask = ((tri.max(1) >= lo) & (tri.min(1) <= hi)).all(axis=1)
                    if mask.any():
                        hits = cuff.bvh.overlap(tree(local, body.f[mask]))
                        if hits:
                            out["arm_body"].append([lod, side, n / 2, len(hits)])
                    out["arm_tests"] += 1
                    for tag in TAGS:
                        v = m[g.names["Shin" + tag]] @ np.asarray(
                            record["mounts_mm"][tag]
                        )
                        hit = cuff.contact(plate, u, v)
                        out["pairs"] += 1
                        if hit:
                            out["arm_leg"].append([lod, side, tag, n / 2, hit])
                        if hit or n in (0, 33, 34, 41, 42, 76):
                            left = tree(points(u, cuff.vertices), cuff.faces)
                            right = tree(points(v, plate.vertices), plate.faces)
                            require(
                                bool(left.overlap(right)) == bool(hit),
                                "world and local tests differ",
                            )
                            out["independent"] += 1
    save(dest, outputs)


def blender():
    (
        scripts,
        folder,
        rig,
        cast,
        pose,
        leg,
        leg_lod,
        boot_pose,
        boot,
        boot_lod,
        *files,
    ) = sys.argv[sys.argv.index("--") + 1 :]
    sys.path.insert(0, scripts)
    from equipment.screen import inspect

    names = [name for pair in VARIANTS.values() for name in pair]
    inspect(
        Path(rig),
        [],
        Path(folder) / "hits.json",
        rate=2,
        exports=dict(zip(names, map(Path, files), strict=True)),
    )
    climb(
        rig, files[:2], [leg, leg_lod], pose, cast, Path(folder) / "climb.json", "kit"
    )
    climb(
        rig,
        files[:2],
        [boot, boot_lod],
        boot_pose,
        cast,
        Path(folder) / "boot.json",
        "boot",
    )
    print("BRACER_CONTACTS_DONE")


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--scripts", type=Path, default=SCRIPTS)
    p.add_argument("--art", type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.scripts.resolve()))
    from equipment.catalog import Catalog
    from equipment.common import BLENDER, fresh, read, require, save, sha
    from equipment.outfit import build, capture, recheck

    c = Catalog(HERE.parents[2], args.art)
    rig = c.file(BODY, "glb").parent
    require(
        rig / "body.glb" == c.file(BODY, "glb")
        and rig / "bind.json" == c.file(BODY, "bind"),
        "unexpected Rig01 layout",
    )
    files = [c.file(REF, slot) for pair in VARIANTS.values() for slot in pair]
    out = fresh(args.out)
    snapshots = {}
    for name in (*VARIANTS, "source_kit", "derived_kit", "source_boot", "derived_boot"):
        request = inputs(name)
        save(out / (name + ".json"), request)
        snapshots[name] = capture(request, c)
    cmd = [
        BLENDER,
        "-b",
        "-t",
        "2",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "--python",
        Path(__file__).resolve(),
        "--",
        args.scripts.resolve(),
        out,
        rig,
        c.file(LEG, "cast"),
        c.file(LEG, "orc_m_bare_pose"),
        c.file(LEG, "orc_m_bare_glb"),
        c.file(LEG, "orc_m_bare_lod"),
        c.file(LEG, "orc_m_boot_pose"),
        c.file(LEG, "orc_m_boot_glb"),
        c.file(LEG, "orc_m_boot_lod"),
        *files,
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=900, check=False)
    (out / "blender.out").write_bytes(result.stdout)
    (out / "blender.err").write_bytes(result.stderr)
    require(
        result.returncode == 0
        and b"BRACER_CONTACTS_DONE" in result.stdout
        and not result.stderr,
        "see blender.out and blender.err",
    )
    report = read(out / "hits.json")
    require(
        report["source"] == c.inputs[BODY + "/glb"]
        and report["rate"] == 2
        and report["skip"] == 1,
        "wrong body or step",
    )
    require(
        report["results"].keys() == {k for pair in VARIANTS.values() for k in pair},
        "missing exports",
    )
    for slot, row in report["results"].items():
        pair = row["pair"]
        require(
            row["byclip"] == COUNTS
            and row["cases"] == sum(COUNTS.values())
            and len(row["control"]) == 2
            and min(row["control"]) > 0
            and not row["fail"]
            and pair["cases"] == sum(COUNTS.values()) // 2
            and not pair["fail"]
            and pair["control"] > 0,
            "unexpected coverage, control or intersection " + slot,
        )
    for name, snapshot in snapshots.items():
        require(snapshot == capture(inputs(name), c), "inputs changed during test")
    cases = read(out / "climb.json") | read(out / "boot.json")
    require(cases.keys() == snapshots.keys() - VARIANTS.keys(), "missing Climb tests")
    for mode, row in cases.items():
        require(
            row["pose"] == snapshots[mode]["pose"]["file"]
            and row["pairs"] == 616
            and row["arm_tests"] == 308
            and row["independent"] >= 48
            and len(row["controls"]) == 2
            and all(row["controls"]),
            "invalid climb coverage",
        )
        print(mode, len(row["arm_body"]), len(row["arm_leg"]), row["independent"])
    save(
        out / "sources.json",
        {
            "inputs": c.inputs,
            "screen": sha(args.scripts / "equipment/screen.py"),
            "exit": result.returncode,
        },
    )
    baseline = build(snapshots["base"])["checks"]
    evidence = {
        k: {
            "key": v["key"],
            "result": "pass",
            "proof": "hits.json",
            "sha256": sha(out / "hits.json"),
        }
        for k, v in baseline.items()
        if k.startswith("contact/")
    }
    save(out / "evidence.json", evidence)
    changes = {
        name: recheck(snapshots["base"], snap, evidence, c, out)
        for name, snap in snapshots.items()
    }
    require(
        set(changes["finish"]["reuse"]) == set(evidence)
        and not changes["wide"]["reuse"]
        and not changes["derived_kit"]["reuse"]
        and "contact/bracer/greave" in changes["derived_kit"]["repeat"],
        "incorrect reuse of contact checks",
    )
    save(out / "changes.json", changes)
    print(
        "E18_OK",
        len(files),
        sum(COUNTS.values()) * len(files),
        changes["finish"]["reuse"],
        out,
    )


if __name__ == "__main__":
    if "--" in sys.argv:
        blender()
    else:
        run()
