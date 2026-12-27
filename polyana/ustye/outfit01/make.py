"""Build the common pattern first, then a fitting against measured surfaces. No writing inside DI."""

import argparse
from pathlib import Path

import numpy as np
from base import (
    CFG,
    DESIGN,
    GEAR,
    RIGS,
    Body,
    Glb,
    T,
    fresh,
    read,
    require,
    save,
    sha,
    side,
)
from bundle import Package
from cut import Cut
from loadout import harness, mantle, placements
from measure import Last
from steel import breast, helm, pauldrons
from tailor import belt, fitted_trousers, jacket, trousers


def pattern(m, hardware, low, body=None):
    c = Cut(low, hardware)
    if body is None:
        trousers(c, m)
    else:
        fitted_trousers(c, m, body)
    for build in (jacket, breast, pauldrons, belt, helm, mantle, harness):
        build(c, m)
    return c


def make(root, out, name, art, forge="forge01", size=None):
    size = size or ("E31C" if name == "orc_m" else "E31")
    inputs = read(root / "sources.json")
    used = {}

    def asset(ref, slot):
        addr = ref + "/" + slot
        entry = inputs[addr]
        p = art / entry["path"]
        if addr not in used:
            require(sha(p) == entry["sha256"], "DI source changed " + addr)
            used[addr] = entry["sha256"]
        return p

    body = None
    pose = None
    if name != "pattern":
        ref = RIGS[name]
        path = asset(ref, "glb")
        require(
            path.name == "body.glb" and path.parent / "bind.json" == asset(ref, "bind"),
            "Rig01 layout",
        )
        body = Body(path.parent)
        pose = Glb(asset(GEAR["EQ14"], name + "_boot_pose"))
        require(
            pose.nodes == body.g.nodes
            and all(np.array_equal(a, b) for a, b in zip(pose.skin(), body.g.skin(), strict=True)),
            "incompatible motion",
        )
        (record,) = [q for q in read(asset(GEAR["EQ14"], "cast")) if q["key"] == name]
        require(record["source"] == body.g.sha, "wrong EQ14 source")
    m = Last(body)
    folder = fresh(out)
    receipt = {
        "key": name,
        "profile": m.d,
        "design": DESIGN,
        "meshes": {},
        "sources": used,
        "placement": {k: [b, t.tolist()] for k, (b, t) in placements(m).items()},
    }
    if body:
        from hold import apply_grips, grips

        solved = grips(body, size)
        receipt.update(
            {
                "body": RIGS[name],
                "battle": solved,
                "exposure": "Head and gloved hands. Body triangles under garments omitted on export only.",
                "original_pose": body.g.sha,
                "boot_pose": pose.sha,
            }
        )
    correction_values = None
    for low, tag in [(False, "detail"), (True, "lod")]:
        hardware = "hardware" + ("_lod" if low else "")
        hw = root / forge / (hardware + ".glb")
        require(sha(hw) == read(root / forge / "receipt.json")[hardware]["glb"], "wrong hardware")
        cut = pattern(m, hw, low, body)
        package = Package(low, pose)
        package.tool_size = size
        if body:
            package.wrist_relief = name == "orc_m"
            if name == "orc_m":
                from clearance import append_trial, correction

                if correction_values is None:
                    correction_values = correction(body, m, pose, cut)
                    receipt["climb_trial_rad"] = correction_values.tolist()
                append_trial(package, body, m, correction_values)
            apply_grips(package, body, solved)
            receipt["arm_clearance_deg"] = package.shoulders(body, m)
            from hold import hand_study

            hand_study(package, body, solved)
            package.anchors(body, m, solved)
            package.cover(body, m)
        package.assemble(cut.book)
        variant = "lod" if low else "glb"
        for code, (bone, tr) in placements(m).items():
            owner = {"E11": "ShieldHook", "E31": "MaulHook"}.get(code, bone)
            package.asset(code, asset(GEAR[code], variant), owner, tr)
        if body:
            shoe = asset(GEAR["E19"], name + "_shoes")
            package.asset("E19", shoe, boot=True)
            shin = asset(GEAR["EQ14"], ("" if name == "human_m" else name + "_boot_") + variant)
            for s in (-1, 1):
                tag0 = side(s)
                mount = np.array(record["mounts_mm"][tag0])
                package.asset("EQ14" + tag0, shin, "Shin" + tag0, mount)
                cuff = (
                    asset(GEAR["E18"], "rigid_lod" if low else "rigid")
                    if name == "orc_m"
                    else asset(
                        "DI-0107@pilot01", ("" if name == "human_m" else name + "_") + variant
                    )
                )
                mount = np.array(body.frame(tag0))
                mount = mount @ T([0, 0, CFG["bracer_shift_mm"]])
                package.asset("E18" + tag0, cuff, "Sleeve" + tag0, mount)
        path = folder / (tag + ".glb")
        package.write(path)
        save(folder / (tag + "_parts.json"), package.receipt)
        tris = sum(q["triangles"] for q in package.receipt.values())
        receipt["meshes"][tag] = {
            "sha256": sha(path),
            "triangles": tris,
            "bytes": path.stat().st_size,
            "nodes": list(package.receipt),
            "parts": sha(folder / (tag + "_parts.json")),
            "hardware": sha(hw),
        }
        print(name, tag, tris, path.stat().st_size, flush=True)
    save(folder / "fit.json", receipt)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("name", choices=["pattern", *RIGS])
    p.add_argument("--root", type=Path, default=Path("C:/Polyana/_work/Ustye/Outfit01"))
    p.add_argument("--art", type=Path, default=Path("C:/Polyana/Dolya/art"))
    p.add_argument("--forge", default="forge01")
    p.add_argument("--size", choices=["E31", "E31B", "E31C"])
    a = p.parse_args()
    make(a.root, a.folder, a.name, a.art, a.forge, a.size)
