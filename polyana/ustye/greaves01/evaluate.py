"""Reopen the delivered GLBs, measure limbs and verify coverage without rerunning the solver."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from base import RECIPE, Body, legs, read, require, save, sha, unit
from limits import JOINTS, LIMITS, chain_metrics, envelope, phase_bounds
from room import TITLES

EXPECTED = {
    "Rest": 1,
    "Bend": 241,
    "Block": 145,
    "Climb": 77,
    "Walk": 165,
    "Watch": 321,
    "Turn": 289,
}


def dot(a, b):
    return np.sum(a * b, axis=-1)


def upper(body, world, side):
    skin = world @ body.ibm
    rest = body.g.pose()[0]
    idx = body.g.names

    def p(k):
        return rest[idx[k + side], :3, 3]

    def mat(k):
        return skin[:, idx[k + side], :3, :3]

    def across(v, axis):
        return unit(v - dot(v, axis)[..., None] * axis)

    d = unit(p("Hand") - p("Forearm"))
    radial = across(p("Index1") - p("Pinky1"), d)
    palmar = np.cross(d, radial) * (1 if side == ".L" else -1)
    # Bespoke Rig01 Turn bone. Only report twist relative to the bind pose.
    turn = mat("Forearm").transpose(0, 2, 1) @ mat("Turn")
    r = turn @ radial
    pronation = np.degrees(np.arctan2(r @ palmar, r @ radial))
    mix = mat("Turn").transpose(0, 2, 1) @ mat("Hand")
    hand = mix @ d
    flex = np.degrees(np.arctan2(hand @ palmar, hand @ d))
    ulnar = np.degrees(-np.arcsin(np.clip(hand @ radial, -1, 1)))
    return {"forearm": -pronation, "wrist_flexion": flex, "wrist_deviation": ulnar}


def measure(src, b, mode):
    profile = envelope(*({"source": [], "bare": ["EQ14"], "boot": ["EQ14", "E19"]}[mode]))
    peaks = Counter()
    counts = Counter()
    angles = {}
    for clip in b.g.clips:
        t, fields = chain_metrics(b, clip, 2)
        original = src.g.pose(clip, t)
        fitted = b.g.pose(clip, t)
        angles[clip] = {}
        if clip in ("Bend", "Watch", "Turn", "Walk"):
            require(np.array_equal(original, fitted), "unexpected change in " + clip)
        if clip == "Climb":
            joint = b.g.names["Hand.L"]
            alt = (fitted - original)[18:35:2, joint, :3, 3]
            peaks["hand_mm"] = float(np.linalg.norm(alt, axis=1).max())
        if clip in LIMITS["contacts"]:
            shift = (fitted - original)[:, b.g.names["Pelvis"], :3, 3]
            peaks[clip + "_pelvis_mm"] = float(np.linalg.norm(shift, axis=1).max())
            peaks[clip + "_lift_mm"] = float(shift[:, 2].max())
        for leg in legs(b):
            tag = leg.tag
            m = fields[tag]
            m.update(upper(b, fitted, tag))
            c = angles[clip][tag] = {}
            if clip in LIMITS["contacts"]:
                start, end = LIMITS["contacts"][clip][tag]
                ix = (t * 60 >= start - 0.001) & (t * 60 <= end + 0.001)
                if clip == "Climb" and tag == ".L":
                    ix |= t * 60 <= 2.0
                diff = (fitted - original)[:, leg.bones[2], :3, 3]
                err = np.linalg.norm(diff, axis=1)
                peaks["ankle_key_mm"] = max(
                    peaks["ankle_key_mm"], float(err[ix & (np.arange(len(t)) % 2 == 0)].max())
                )
                peaks["ankle_all_mm"] = max(peaks["ankle_all_mm"], float(err[ix].max()))
                bounds = np.stack([phase_bounds(profile, clip, tag, u) for u in t * 60])
            else:
                bounds = np.broadcast_to(
                    np.array([profile["outward"], profile["pitch_load"], profile["roll"]]).T,
                    (len(t), 2, 3),
                )
            for key, vals in m.items():
                lo, hi = bounds[:, :, JOINTS.index(key)].T if key in JOINTS else profile[key]
                error = np.abs(np.clip(vals, lo, hi) - vals)
                counts[key] += int((error > 0.1).sum())
                peaks[key] = max(peaks[key], float(error.max()))
                c[key] = {
                    "min": round(float(vals.min()), 3),
                    "max": round(float(vals.max()), 3),
                    "min_frame": float(vals.argmin() / 2),
                    "max_frame": float(vals.argmax() / 2),
                    "outside": int((error > 0.1).sum()),
                }
    return {
        "ranges": angles,
        "peak": {k: round(v, 5) for k, v in peaks.items()},
        "outside": dict(counts),
    }


def totals(gear, poses, checks, mode):
    folder = checks / mode
    doc = read(folder / "hits.json")
    require(
        doc["samples"] == EXPECTED and doc["final"] and doc["rate"] == 2,
        "missing clip, rest or LOD",
    )
    require(doc["boot"] == sha(gear / "boots.glb"), "boot changed")
    result = Counter()
    fail = Counter()
    by_side = Counter()
    states = ["bare", "boot"] if mode == "source" else [mode]
    require(set(doc["tests"]) == {k + s for k in states for s in ["", "_lod"]}, "coverage changed")
    for name, row in doc["tests"].items():
        k, _, s = name.partition("_")
        model = gear / k / "coat" / ("steel_lod.glb" if s else "steel.glb")
        require(sha(model) == row["mesh"], "mesh changed " + str(model))
        require(
            row["pair"] == 1239
            and row["body"] == 2478
            and row["shoe"] == (2478 if k == "boot" else 0),
            "missing tests",
        )
        require(min(p["n"] for p in row["controls"]) > 0, "invalid negative control")
        for cat in ("body", "shoe", "pair"):
            result[cat] += row[cat]
        for hit in row["fail"]:
            fail[hit["clip"] + "." + hit["kind"]] += 1
            by_side[hit["side"]] += 1
    boot = {}
    if mode != "bare":
        shoe = read(folder / "shoe.json")
        require(shoe["cases"] == 1239, "incomplete boot test")
        boot = {k: len(v) for k, v in shoe["fail"].items()}
    require(mode == "source" or not fail and not boot, "failed clearance " + str(folder))
    return {
        "cases": dict(result),
        "hits": dict(fail),
        "sides": dict(by_side),
        "shoe_failures": boot,
    }


def audit(work, out, suits="g08", poses="poses05", checks="checks05"):
    summary = {}
    for name in TITLES:
        origin = Body(work / "input" / name)
        source = work / suits / name
        fitted = work / poses / name
        tests = work / checks / name
        mirror = read(fitted / "mirror.json")
        applied = read(fitted / "applied.json")
        require(applied["source"] == origin.g.sha, "input changed")
        row = summary[name] = {
            "knee": applied["ceiling"],
            "section": mirror["sampled_sections_max_mm"],
            "mirror": mirror["tests"],
            "wrong_sign": mirror["wrong_sign"],
        }
        for k in ["bare", "boot"]:
            recipe = read(source / k / "recipe.json")
            require(recipe["design"] == RECIPE, "different cut")
            require(
                recipe["profile"]["boot"] == (sha(source / "boots.glb") if k == "boot" else None),
                "boot profile",
            )
            require(
                all(
                    not v["loose"] and not v["self_intersection"] and not v["degenerate"]
                    for v in read(source / k / "geometry.json").values()
                ),
                "geometry failure",
            )
            require(
                max(g for v in read(source / k / "links.json").values() for g in v.values()) <= 0.1,
                "broken joint",
            )
            require(read(source / k / "reopen.json")["packed"] == 12, "unpacked maps")
            row[k + "_tris"] = [v["triangles"] for v in recipe["checks"].values()]
        for mode in ["source", "bare", "boot"]:
            pose = origin if mode == "source" else Body(fitted / mode)
            require(read(tests / mode / "hits.json")["source"] == pose.g.sha, "wrong pose")
            require(
                np.array_equal(origin.v, pose.v)
                and np.array_equal(origin.f, pose.f)
                and np.array_equal(origin.weights, pose.weights)
                and np.array_equal(origin.ibm, pose.ibm),
                "rig changed",
            )
            row[mode] = totals(source, fitted, tests, mode)
            row[mode]["motion"] = measure(origin, pose, mode)
        print(
            name, row["knee"], row["source"]["hits"], row["boot"]["motion"]["outside"], flush=True
        )
    save(out, summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    opt = p.parse_args()
    audit(opt.work, opt.out)
