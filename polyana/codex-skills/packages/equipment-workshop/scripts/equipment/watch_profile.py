"""DI-0108@watch01 adapter. Reopen Rig01, the exported greaves and separate motions."""

import numpy as np
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.spatial.transform import Rotation

from . import guides, joints, mirror
from .common import read, require
from .glb import Glb
from .rig import TAGS, joined

REF = "DI-0108@watch01"
FRAME = "Rig01.shin-foot.ZXY.deg/1"
FRAMES = {"Bend": 120, "Block": 72, "Climb": 38, "Walk": 82, "Watch": 160, "Turn": 144}
AXES = ("knee", "outward", "pitch_load", "pitch_free", "roll")
CHAINS = {
    "leg": ("Thigh", "Shin", "Foot", "Toe"),
    "arm": ("Clavicle", "UpperArm", "Forearm", "Turn", "Hand", "Sleeve"),
}


def watch_slot(name, mode, slot):
    return slot if (name, mode) == ("human_m", "boot") else f"{name}_{mode}_{slot}"


def skin_delta(g, cast):
    """Independent surfaces. Mirrored bone axes do not imply shared skin or weights."""
    v, f, ids, weights, _ = g.skin()
    length = cast["length"]
    stations = np.linspace(0.09, 0.985, 64) * length
    hulls = []
    for side in TAGS:
        axes = np.array(cast["mounts_mm"][side])
        bones = [g.names[k + side] for k in CHAINS["leg"]]
        top = axes[2, 3] + axes[2, 2] * length
        owned = (np.isin(ids, bones) * weights).sum(1) > 0.45
        mask = owned & (v[:, 2] < top + 0.45 * length)
        local = (v - axes[:3, 3]) @ axes[:3, :3]
        hulls.append(guides.supports(local[f[mask[f].all(1)]], stations))
    return float(np.max(abs(hulls[0] - hulls[1])))


def symmetry(g, mounts, chain):
    s = mirror.plane([1, 0, 0])
    pairs = {g.names[n + ".L"]: g.names[n + ".R"] for n in CHAINS[chain]}
    rest = g.pose()[0]
    maps = mirror.calibrate(
        rest, g.parent, pairs, s, tolerance_mm=0.01, expected=s[:3, :3]
    )
    mirror.reflect_mount(s, mounts[".L"], mounts[".R"], tolerance_mm=0.001)
    # Check individual axes, then combined rotation independently via axial vectors.
    peak = wrong = 0.0
    for row in maps.values():
        m = row["local"]
        for xyz in [[0.15, 0, 0], [0, 0.15, 0], [0, 0, 0.15], [0.15, 0.16, -0.17]]:
            q = Rotation.from_rotvec(xyz).as_matrix()
            got = mirror.rotation(m, q)
            axial = Rotation.from_rotvec(mirror.vector(m, xyz, axial=True)).as_matrix()
            peak = max(peak, float(np.max(abs(got - axial))))
            wrong = max(wrong, float(np.max(abs(got - q.T))))
    require(peak < 1e-7 and wrong > 0.2, "invalid mirrored rotation control")
    return {
        "pairs": len(pairs),
        "tests": 4 * len(pairs),
        "rotation_error": peak,
        "wrong_sign": wrong,
        "head_mm": max(r["head_mm"] for r in maps.values()),
        "skin_and_phases_shared": False,
    }


def reconstruct_front(recipe, lod):
    """EQ14 only. Reconstruct the supporting meridian from the frozen fit profile."""
    p = recipe["profile"]
    a = recipe["design"]["armour"]
    rule = recipe["design"]["form"]
    length = p["length"]
    z = np.linspace(a["front"][0] * length - 6, a["front"][1] * length + 2, 171)
    c = CubicSpline(p["stations"], p["centers"])(z)
    radii = np.array(p["radii"])
    n = radii.shape[1]
    field = RectBivariateSpline(
        p["stations"],
        np.arange(-6, n + 6) * 360 / n,
        np.pad(radii, ((0, 0), (6, 6)), mode="wrap"),
    )
    knee = 6.5 * np.clip((z / length - 0.755) / 0.15, 0, 1) ** 1.6
    support = field.ev(z, np.zeros_like(z)) + knee + p["ease"] - c[:, 1]
    if lod:
        support += a["mesh_allowance"]
    line = guides.locked_line(z, support, rule["max_lean_deg"])
    expected = recipe["front_lines"]["raw_lod" if lod else "raw"]
    require(
        np.max(abs(line - expected)) < 1e-7
        and (np.polyval(line, z) >= support - 1e-8).all(),
        "front line differs from recipe",
    )
    return line.tolist()


def edge(path, recipe, raw=False):
    v, f, labels = joined(path)
    if raw:
        f = f[labels == "Steel_shield"]
    span = (0.225, 0.83) if raw else (0.25, 0.78)
    form = recipe["design"]["form"]
    return guides.check_edge(
        v[f],
        np.linspace(*span, 90) * recipe["profile"]["length"],
        tolerance_mm=form["tolerance_mm"],
        max_lean_deg=form["max_lean_deg"] + 0.1,
    )


def profile(data, mode):
    require(
        data["schema"] == "rig01.motion/1" and data["unit"] == "degrees", "wrong units"
    )
    body = {"frame": FRAME, "ranges": {k: data["human_trial"][k] for k in AXES}}
    # No extra stop on unlisted lower axes in these particular study presets.
    worn = {"source": (), "bare": ("EQ14",), "boot": ("EQ14", "E19")}[mode]
    return joints.envelope(
        body,
        {
            name: {
                "frame": FRAME,
                "ranges": {k: data[name].get(k, "free") for k in AXES},
            }
            for name in worn
        },
    )


def support(data, clip, side, frames):
    # The initial left support is in the original solver but absent in limits.json.
    if clip in ("Bend", "Watch", "Turn"):
        return np.ones_like(frames), False  # screen against loaded bounds only
    intervals = [data["contacts"][clip][side]]
    if clip == "Climb" and side == ".L":
        intervals.insert(0, [0, 2])
    return joints.load_weight(frames, intervals, 4), True


def foot_frame(bind, side):
    j = bind["joints"]
    y = (np.array(j["heel" + side]) - j["ball" + side]) * [1, 1, 0]
    require(np.linalg.norm(y) > 0, "missing foot direction")
    y /= np.linalg.norm(y)
    z = [0, 0, 1]
    x = np.cross(y, z) * (1 if side == ".L" else -1)
    return np.column_stack((x, y, z))


def angles(world, g, ibm, mounts, bind, side):
    thigh, shin, foot = [g.names[k + side] for k in CHAINS["leg"][:3]]
    a, b, c = (world[:, i, :3, 3] for i in (thigh, shin, foot))
    u, v = b - a, c - b
    denom = np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)
    require((denom > 0).all(), "collapsed leg")
    knee = np.degrees(np.arccos(np.clip((u * v).sum(1) / denom, -1, 1)))
    base = (world[:, shin] @ ibm[shin])[:, :3, :3] @ np.asarray(mounts[side])[:3, :3]
    toe = (world[:, foot] @ ibm[foot])[:, :3, :3] @ foot_frame(bind, side)
    euler = Rotation.from_matrix(base.swapaxes(1, 2) @ toe).as_euler(
        "ZXY", degrees=True
    )
    require(np.isfinite(euler).all() and np.isfinite(knee).all(), "non-finite motion")
    return dict(zip(("outward", "pitch", "roll"), euler.T), knee=knee)


def measure(src, g, bind, cast, data, mode):
    require(
        set(g.clips) == FRAMES.keys() and g.nodes == src.nodes, "wrong clips or rest"
    )
    skin = g.skin()
    require(
        all(np.array_equal(a, b) for a, b in zip(skin, src.skin(), strict=True)),
        "skin changed",
    )
    limits = profile(data, mode)
    outside = dict.fromkeys(("knee", "pitch", "outward", "roll"), 0)
    worst = {"ankle_mm": 0.0, "key_mm": 0.0, "pelvis_mm": 0.0, "climb_knee_deg": 0.0}
    samples = 0
    for key, end in FRAMES.items():
        require(abs(g.duration(key) * 60 - end) < 0.001, "unexpected duration")
        frames = np.arange(2 * end + 1) / 2
        world = g.pose(key, frames / 60)
        original = src.pose(key, frames / 60) if g is not src else world
        if key not in ("Block", "Climb"):
            require(np.array_equal(original, world), "unexpected change in " + key)
        delta = world[..., :3, 3] - original[..., :3, 3]
        worst["pelvis_mm"] = max(
            worst["pelvis_mm"],
            float(np.linalg.norm(delta[:, g.names["Pelvis"]], axis=1).max()),
        )
        for side in TAGS:
            weight, tracked = support(data, key, side, frames)
            values = angles(world, g, skin[-1], cast["mounts_mm"], bind, side)
            for axis, x in values.items():
                lo, hi = (
                    joints.phase_bounds(limits, "pitch_free", "pitch_load", weight).T
                    if axis == "pitch"
                    else limits["ranges"][axis]
                )
                outside[axis] += int((abs(np.clip(x, lo, hi) - x) > 0.1).sum())
            if key == "Climb":
                worst["climb_knee_deg"] = max(
                    worst["climb_knee_deg"], float(values["knee"].max())
                )
            if tracked:
                drift = np.linalg.norm(delta[:, g.names["Foot" + side]], axis=1)
                for name, mask in (
                    ("ankle_mm", weight == 1),
                    ("key_mm", (weight == 1) & (frames % 1 == 0)),
                ):
                    worst[name] = max(worst[name], float(drift[mask].max()))
            samples += len(frames)
    return {
        "ranges_deg": limits["ranges"],
        "samples_both_sides": samples,
        "outside_0.1_deg": outside,
        **worst,
    }


def inspect(catalog, body):
    ref, bind = catalog.rig(body)
    name = bind["body"]
    src = Glb(catalog.file(ref, "glb"))

    def data(slot):
        return read(catalog.file(REF, slot))

    (cast,) = [c for c in data("cast") if c["key"] == name]
    scores = data("motion")[name]
    require(
        cast["source"] == src.sha and cast["cap"] == scores["knee"],
        "wrong motion source",
    )
    limits, design, straight = data("limits"), data("design"), data("straight")
    sleeves = {k: np.array(bind["mounts_m"][k], dtype=float) for k in TAGS}
    for t in sleeves.values():
        t[:3, 3] *= 1000
    result = {
        "body": ref,
        "item": REF,
        "cap_trial_deg": cast["cap"],
        "symmetry": {
            "leg": symmetry(src, cast["mounts_mm"], "leg"),
            "arm": symmetry(src, sleeves, "arm"),
        },
        "guides": {},
        "motion": {},
        "scope": "120 Hz, lower axes only. Archived surface tests, no new collision pass or IK.",
    }
    result["skin_difference_mm"] = skin_delta(src, cast)
    require(
        abs(result["skin_difference_mm"] - scores["section"]) < 0.001,
        "unexpected side profile difference",
    )
    catalog.file(REF, name + "_shoes")
    for mode in ("source", "bare", "boot"):
        g = src
        if mode != "source":
            g = Glb(catalog.file(REF, name + "_" + mode + "_pose"))
            recipe = data(watch_slot(name, mode, "recipe"))
            boot = (
                catalog.inputs[REF + "/" + name + "_shoes"] if mode == "boot" else None
            )
            require(
                recipe["design"] == design
                and recipe["profile"]["boot"] == boot
                and recipe["profile"]["length"] == cast["length"],
                "wrong fit profile",
            )
            for lod in (False, True):
                slot = watch_slot(name, mode, "lod" if lod else "glb")
                line = reconstruct_front(recipe, lod)
                report = edge(catalog.file(REF, slot), recipe)
                key = name + "_" + mode + ("_lod" if lod else "")
                require(
                    abs(report["max_mm"] - straight[key]["final"]["max_mm"]) < 1e-6,
                    "exported guide mismatch",
                )
                result["guides"][key] = dict(report, support_line=line)
        row = measure(src, g, bind, cast, limits, mode)
        prior = scores[mode]["motion"]
        require(
            all(prior["outside"][k] == v for k, v in row["outside_0.1_deg"].items()),
            "angle counts differ from the study",
        )
        require(
            abs(row["ankle_mm"] - prior["peak"]["ankle_all_mm"]) < 1e-5,
            "support drift changed",
        )
        result["motion"][mode] = dict(
            row,
            pose=g.sha,
            archived_hits=scores[mode]["hits"],
            archived_wrist_flags={
                k: v for k, v in prior["outside"].items() if k.startswith("wrist")
            },
        )
    return result
