"""Versioned stock cut from GearParts01. No DI, rig, Blender or archived code required."""

import itertools
from math import degrees

from .common import identifier, keys, numeric, require
from .mount import LEAVES, Mount

# These bounds describe the v1 adapter. They are not a guarantee of contact or fit.
BAND = {"lo": None, "hi": None, "a": [-360, 360], "b": [-360, 360], "d": [0, 50], "th": [0.1, 9.99]}
POINT = {"z": None, "a": [-360, 360], "d": [0, 50]}
METAL = ["Bronze", "Iron"]


def spec(materials, parameters, rule, anchors, **defaults):
    return {
        "materials": materials,
        "parameters": parameters,
        "defaults": defaults,
        "deformation": rule,
        "anchors": anchors,
    }


STOCK = {
    "cuff@1": spec(["Hide"], BAND, "recut_surface", "two_corners", cut=0, steps_z=3),
    "rim@1": spec(["Edge", "Iron", "Wrap"], BAND, "rebuild_edge", "two_corners", cut=0, steps_z=3),
    "strap@1": spec(
        ["Wrap", "Hide"], BAND, "refit_length_keep_section", "two_corners", cut=0, steps_z=3
    ),
    "keeper@1": spec(
        ["Iron", "Wrap"], BAND, "rebuild_loop_keep_section", "two_corners", cut=0, steps_z=3
    ),
    "stitch@1": spec(["Edge"], BAND, "follow_seam", "two_corners", cut=0, steps_z=1),
    "pin@1": spec(
        METAL,
        {**POINT, "radius": [0.5, 8], "height": [0.25, 8]},
        "rigid_radial",
        "center",
        radius=3.4,
        height=2.2,
    ),
    "clasp@1": spec(
        ["Bronze"], {**POINT, "width": [13, 20]}, "rigid_frame_24mm_with_iron_tongue", "center"
    ),
    "scute@1": spec(
        ["Horn0", "Horn1", "Horn2"],
        {
            "lo": None,
            "hi": None,
            "a": [-360, 360],
            "spread": [22.01, 70.99],
            "d": [0, 50],
            "crest": [4, 16],
        },
        "rebuild_from_trophy_sections",
        "axial_ends",
    ),
}


def lookup(key):
    require(isinstance(key, str) and key in STOCK, f"unknown part {key!r}")
    return STOCK[key]


def support(data):
    keys(data, ("stations", "radii"), ("ease",))
    rows, z = data["radii"], data["stations"]
    require(
        isinstance(rows, list) and isinstance(z, list) and 2 <= len(z) == len(rows) <= 256,
        "section count",
    )
    for t in z:
        numeric(t, "station", -2000, 2000)
    require(all(b > a for a, b in itertools.pairwise(z)), "stations must increase")
    for row in rows:
        require(isinstance(row, list) and 4 <= len(row) == len(rows[0]) <= 360, "radii grid")
        for r in row:
            numeric(r, "radius", 5, 1000)
    # Radii are the exterior already. There is no second padding term.
    return dict(data, ease=numeric(data.get("ease", 0), "ease", 0, 25), layer=0, protrusions=[])


def attach(mount, key, name, material, params):
    """Emit a single group. Returns generated node names in Sculta order."""
    identifier(name)
    info = lookup(key)
    require(material in info["materials"], f"{key} material {material!r}")
    schema = info["parameters"]
    defaults = info["defaults"]
    keys(params, set(schema) - set(defaults), defaults)
    p = {**defaults, **params}
    z = mount.p["stations"]
    for field, bounds in schema.items():
        numeric(p[field], field, *(bounds or (z[0], z[-1])))
    before = len(mount.parts)
    kind = key.split("@")[0]
    if key == "pin@1":
        mount.stud(name, p["z"], p["a"], p["d"], p["radius"], material, p["height"])
    elif key == "clasp@1":
        mount.clasp(name, **p)
    elif key == "scute@1":
        require(p["hi"] > p["lo"], "scute height")
        mount.leaf(
            name, int(material[-1]), p["lo"], p["hi"], p["a"], p["spread"], p["d"], p["crest"]
        )
    else:
        numeric(p["steps_z"], "steps_z", 1, 96, integer=True)
        numeric(p["cut"], "cut", 0, 50)
        require(
            0 < p["b"] - p["a"] < 285 and p["hi"] - p["lo"] > 2 * p["cut"],
            "invalid arc, length or corner cut",
        )
        if p["cut"]:
            for t in (p["lo"], p["hi"]):
                require(
                    degrees(2 * p["cut"] / mount.r(t, (p["a"] + p["b"]) / 2)) < p["b"] - p["a"],
                    "cut consumes band",
                )
        mount.band(kind, material, name, **p)
    nodes = list(mount.parts)[before:]
    for node in nodes:
        record = mount.book[node]
        record.update(id=key, group=name, deformation=info["deformation"], supports=[])
        if node != nodes[0]:
            record["supports"] = [nodes[0]]
            if record["part"] == "pin":
                record.update(id="pin@1", deformation=STOCK["pin@1"]["deformation"])
        if record["part"] == "scute":
            record.update(donor_sha256=LEAVES["donor"], component=LEAVES["component"])
    return nodes


def compose(recipe, low):
    keys(recipe, ("schema", "surface", "groups"))
    require(recipe["schema"] == "equipment.kit/1", "unknown kit schema")
    m = Mount(support(recipe["surface"]), low)
    groups = recipe["groups"]
    require(isinstance(groups, list) and 1 <= len(groups) <= 256, "expected 1–256 groups")
    names = {}
    for i, group in enumerate(groups):
        keys(group, ("id", "name", "material", "params"), ("on",))
        name = identifier(group["name"])
        require(name not in names, "duplicate group " + name)
        parent = group.get("on")
        require(
            (i == 0 and parent is None) or (i > 0 and isinstance(parent, str) and parent in names),
            "first group must be the root, others need an earlier support",
        )
        nodes = attach(m, group["id"], name, group["material"], group["params"])
        if parent:
            m.book[nodes[0]]["supports"] = [names[parent]]
        names[name] = nodes[0]
    return m
