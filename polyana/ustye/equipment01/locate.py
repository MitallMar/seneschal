"""Independent world-space checks of the orc Climb contacts. No Blender or model edits."""

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "codex-skills/packages/equipment-workshop/scripts"
sys.path.insert(0, str(SCRIPTS))
from equipment.catalog import Catalog
from equipment.common import read, require, save, sha
from equipment.glb import Glb
from equipment.records import BOOK
from equipment.rig import Body, joined, points
from equipment.trace import part_labels

ARM = "DI-0107@fit02"
LEG = "DI-0108@watch01"
ORC = "DI-0045@rig01"


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def edges(a, b):
    """Segment versus triangle, no coplanar or grazing cases claimed."""
    p = b[:, 0]
    u = b[:, 1] - p
    v = b[:, 2] - p
    hits = np.zeros(len(a), dtype=bool)
    for i in range(3):
        origin = a[:, i]
        direction = a[:, (i + 1) % 3] - origin
        h = np.cross(direction, v)
        det = dot(h, u)
        valid = abs(det) > 1e-10
        inv = 1 / np.where(valid, det, 1)
        s = origin - p
        j = inv * dot(s, h)
        q = np.cross(s, u)
        k = inv * dot(q, direction)
        t = inv * dot(q, v)
        hits |= valid & (j >= 0) & (k >= 0) & (j + k <= 1) & (t >= 0) & (t <= 1)
    return hits


def crossings(a, b):
    amin, amax = a.min(1), a.max(1)
    bmin, bmax = b.min(1), b.max(1)
    near = np.flatnonzero(((bmin <= amax.max(0)) & (bmax >= amin.min(0))).all(1))
    found = []
    for j in near:
        i = np.flatnonzero(((amin <= bmax[j]) & (amax >= bmin[j])).all(1))
        if len(i):
            found.append(np.column_stack((i, np.full_like(i, j))))
    if not found:
        return np.empty((0, 2), dtype=int)
    indices = np.vstack(found)
    aa = a[indices[:, 0]]
    bb = b[indices[:, 1]]
    return indices[edges(aa, bb) | edges(bb, aa)]


def asset(c, work, arm, lod, mode):
    suffix = "_lod" if lod else ""
    if arm:
        ref, slot, recipe, dir = (
            ARM,
            "rigid" + suffix,
            "recipe",
            work / "Equipment01/accept/frozen/10",
        )
    else:
        ref = LEG
        prefix = "orc_m_" + mode + "_"
        slot = prefix + ("lod" if lod else "glb")
        recipe, dir = prefix + "recipe", work / "Greaves01/g08/orc_m" / mode
    path = c.file(ref, slot)
    raw = dir / ("raw" + suffix + ".glb")
    require(
        sha(raw) == read(c.file(ref, recipe))["checks"]["raw" + suffix]["glb"],
        "different raw mesh",
    )
    names, error = part_labels(raw, path, tolerance_mm=0.0001)
    v, f, _ = joined(path)
    return v, f, names, error


def run(work, paired, mode):
    c = Catalog(HERE.parents[2])
    suffix = "kit" if mode == "bare" else "boot"
    reports = read(paired / ("climb.json" if mode == "bare" else "boot.json"))
    sources = read(paired / "sources.json")["inputs"]
    for address, h in sources.items():
        require(sha(c.file(*address.split("/"))) == h, "input changed")
    body = Body(c.file(ORC, "glb").parent)
    (record,) = [x for x in read(c.file(LEG, "cast")) if x["key"] == "orc_m"]
    pose = Glb(c.file(LEG, "orc_m_" + mode + "_pose"))
    output = {"results": [], "max_mapping_error_mm": 0.0}
    for lod in (0, 1):
        a, f, labels, e1 = asset(c, work, True, lod, mode)
        b, k, parts, e2 = asset(c, work, False, lod, mode)
        output["max_mapping_error_mm"] = max(output["max_mapping_error_mm"], e1, e2)
        for tag, g in (("source_" + suffix, body.g), ("derived_" + suffix, pose)):
            report = reports[tag]
            require(report["pose"] == g.sha, "changed movement")
            # Include both clear neighbours around each reported event.
            frames = np.unique(
                [
                    f + offset
                    for f in [
                        12,
                        12.5,
                        16.5,
                        17,
                        17.5,
                        18,
                        *(
                            event[-2]
                            for key in ("arm_body", "arm_leg")
                            for event in report[key]
                        ),
                    ]
                    for offset in (-0.5, 0, 0.5)
                    if 0 <= f + offset <= 38
                ]
            )
            for frame, m in zip(
                frames, g.pose("Climb", frames / 60) @ body.ibm, strict=True
            ):
                cuff = points(body.frame(".L", m), a)[f]
                shin = m[g.names["Shin.L"]] @ record["mounts_mm"][".L"]
                plate = points(shin, b)[k]
                for kind, other in (
                    ("arm_leg", plate),
                    ("arm_body", body.skin(m)[body.f]),
                ):
                    hit = crossings(cuff, other)
                    expected = [
                        x for x in report[kind] if x[0] == lod and x[-2] == frame
                    ]
                    require(
                        bool(len(hit)) == bool(expected),
                        f"crossing differs {tag} {kind} {frame}",
                    )
                    if not len(hit):
                        continue
                    left, right = hit.T
                    details = {
                        "mode": tag,
                        "meshes": "lod" if lod else "detail",
                        "frame": float(frame),
                        "test": kind,
                        "side": ".L",
                        "pairs": len(hit),
                        "arm_parts": sorted(set(labels[left].tolist())),
                    }
                    if kind == "arm_leg":
                        details["leg_parts"] = sorted(set(parts[right].tolist()))
                        expected_count = expected[0][-1]["pairs"]
                    else:
                        ix = body.f[right].ravel()
                        owner = body.ids[ix, body.weights[ix].argmax(1)]
                        details["dominant_bones"] = sorted(
                            {g.nodes[j]["name"] for j in owner}
                        )
                        expected_count = expected[0][-1]
                    details["blender_pairs"] = expected_count
                    require(
                        len(hit) == expected_count, "independent pair count differs"
                    )
                    output["results"].append(details)
    require(
        len(output["results"])
        == sum(len(v["arm_body"]) + len(v["arm_leg"]) for v in reports.values()),
        "missed event",
    )
    case = BOOK["cases"]["orc_climb_arm_leg_01"]
    for state, recorded in case["states"].items():
        if state not in reports:
            continue
        actual = [
            {
                "frame": e["frame"],
                "mesh": e["meshes"],
                "side": e["side"],
                "arm_parts": e["arm_parts"],
                "other": e.get("dominant_bones", e.get("leg_parts")),
                "pairs": e["pairs"],
            }
            for e in output["results"]
            if e["mode"] == state
        ]
        require(actual == recorded["events"], "recorded events differ " + state)
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("paired", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--mode", choices=("bare", "boot"), default="bare")
    p.add_argument("--work", type=Path, default=Path("C:/Polyana/_work/Ustye"))
    args = p.parse_args()
    require(not args.out.exists(), "output exists")
    report = run(args.work, args.paired, args.mode)
    save(args.out, report)
    for row in report["results"]:
        print(row)
    print("LOCATED", len(report["results"]), report["max_mapping_error_mm"])
