"""Component signatures for packed GLB 2.0 assets. Accept a narrow, explicit subset."""

import hashlib
import json
import re
import struct
from pathlib import Path

from .common import nonfinite, pairs, require


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    ).hexdigest()


def asset(source, catalog=None, base=None):
    """Pinned DI addresses or local files relative to the describing document."""
    match = re.fullmatch(r"(DI-[0-9]{4,}@[\w.-]+)/([\w.-]+)", str(source))
    if match:
        require(catalog is not None, "need DI catalogue")
        return catalog.file(*match.groups())
    require(not str(source).startswith("DI-"), "expected DI-XXXX@revision/slot")
    return (base or Path.cwd()) / source


def components(path):
    """Conservative split. Entire GLB is a visual input, including materials and UVs."""
    import numpy as np

    from .glb import Glb

    require(__debug__, "run without -O")
    with Path(path).open("rb") as stream:
        header = stream.read(20)
        require(
            len(header) == 20
            and header[:8] == b"glTF\x02\0\0\0"
            and header[16:] == b"JSON",
            "expected GLB 2.0",
        )
        length, size = struct.unpack_from("<II", header, 8)
        require(
            length == Path(path).stat().st_size and 0 < size < length - 28,
            "bad GLB lengths",
        )
        json.loads(stream.read(size), object_pairs_hook=pairs, parse_constant=nonfinite)
        require(
            stream.read(8) == struct.pack("<I4s", length - size - 28, b"BIN\0"),
            "invalid GLB binary chunk",
        )
    g = Glb(path)
    doc = g.j
    require(
        doc["asset"]["version"] == "2.0"
        and not doc.get("extensionsUsed")
        and not doc.get("extensionsRequired")
        and len(doc["buffers"]) == 1
        and len(g.b) - 3 <= doc["buffers"][0]["byteLength"] <= len(g.b),
        "unsupported extensions or buffers",
    )
    for view in doc["bufferViews"]:
        require(
            view["buffer"] == 0
            and view["byteLength"] > 0
            and view.get("byteOffset", 0) >= 0
            and view.get("byteOffset", 0) + view["byteLength"]
            <= doc["buffers"][0]["byteLength"],
            "invalid buffer view",
        )

    # Reject undeclared extensions too. A shader may change the surface.
    def check(value):
        if isinstance(value, dict):
            require("extensions" not in value, "unsupported GLB extension")
            for x in value.values():
                check(x)
        elif isinstance(value, list):
            for x in value:
                check(x)

    check(doc)

    def array(i):
        require(type(i) is int and 0 <= i < len(doc["accessors"]), "bad accessor")
        acc = doc["accessors"][i]
        require("sparse" not in acc and acc["count"] > 0, "sparse or empty accessor")
        require(
            0 <= acc["bufferView"] < len(doc["bufferViews"]),
            "invalid buffer view index",
        )
        view = doc["bufferViews"][acc["bufferView"]]
        a = g.arr(i)
        width = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[
            acc["componentType"]
        ] * a.shape[1]
        stride = view.get("byteStride", width)
        offset = acc.get("byteOffset", 0)
        require(
            offset >= 0
            and stride >= width
            and offset + (len(a) - 1) * stride + width <= view["byteLength"]
            and np.isfinite(a).all(),
            "invalid accessor values",
        )
        return a

    def signature(i):
        a = array(i)
        return [a.dtype.str, list(a.shape), hashlib.sha256(a.tobytes()).hexdigest()]

    shape, deform, finish = [], [], []
    for mesh in doc["meshes"]:
        geometry, targets, surface = [], [], []
        for p in mesh["primitives"]:
            require(p.get("mode", 4) == 4, "only triangle meshes are supported")
            attrs = p["attributes"]
            pos = array(attrs["POSITION"])
            idx = array(p["indices"])
            require(
                pos.shape[1] == 3
                and idx.shape[1] == 1
                and idx.dtype.kind == "u"
                and len(idx) % 3 == 0
                and idx.max() < len(pos),
                "invalid triangle indices",
            )
            geom = [signature(attrs["POSITION"]), signature(p["indices"])]
            geometry.append(geom)
            weights = {}
            visual = {}
            for name, acc in attrs.items():
                if name == "POSITION":
                    continue
                require(len(array(acc)) == len(pos), "unequal vertex counts")
                if name.startswith(("JOINTS_", "WEIGHTS_")):
                    weights[name] = signature(acc)
                else:
                    require(
                        name.startswith(("NORMAL", "TANGENT", "COLOR_", "TEXCOORD_")),
                        "unclassified vertex attribute",
                    )
                    visual[name] = signature(acc)
            morphs = []
            for target in p.get("targets", []):
                require(
                    all(len(array(i)) == len(pos) for i in target.values()),
                    "invalid morph",
                )
                morphs.append({k: signature(i) for k, i in target.items()})
            targets.append([weights, morphs])
            surface.append([visual, p.get("material")])
        shape.append([mesh.get("name"), geometry])
        deform.append(
            [targets, mesh.get("weights"), mesh.get("extras", {}).get("targetNames")]
        )
        finish.append(surface)
    require(
        shape and all(row[1] for row in shape) and any("mesh" in n for n in g.nodes),
        "missing mesh",
    )
    skins = []
    for s in doc.get("skins", []):
        skin = dict(s)
        if "inverseBindMatrices" in s:
            skin["inverseBindMatrices"] = signature(s["inverseBindMatrices"])
        skins.append(skin)
    clips = []
    for c in doc.get("animations", []):
        samplers = [
            dict(s, input=signature(s["input"]), output=signature(s["output"]))
            for s in c["samplers"]
        ]
        clips.append(dict(c, samplers=samplers))
    images = [
        hashlib.sha256(g.block(i["bufferView"])).hexdigest()
        for i in doc.get("images", [])
    ]
    materials = {k: doc.get(k) for k in ("materials", "textures", "samplers")}
    parts = {}
    if (
        len(g.nodes) > 1
        and all(
            "mesh" in n and n.get("name") and not n.get("children") for n in g.nodes
        )
        and len(g.names) == len(g.nodes)
    ):
        parts = {
            n["name"]: digest(
                [shape[n["mesh"]], {k: v for k, v in n.items() if k != "mesh"}]
            )
            for n in g.nodes
        }
    return {
        "file": g.sha,
        "shape": digest([doc.get("scene"), doc["scenes"], g.nodes, shape]),
        "deformation": digest([deform, skins]),
        "clips": digest(clips),
        "finish": digest([materials, images, finish]),
        "maps": images,
        "parts": parts,
        "alpha": [m.get("alphaMode", "OPAQUE") for m in doc.get("materials", [])],
    }


def compare(before, after):
    a, b = components(before), components(after)
    left, right = a.pop("parts"), b.pop("parts")
    parts = None
    if left and right:
        parts = {
            "changed": sorted(
                k for k in left.keys() | right.keys() if left.get(k) != right.get(k)
            ),
            "unchanged": sorted(
                k for k in left.keys() & right.keys() if left[k] == right[k]
            ),
        }
    changed = [
        key
        for key in ("shape", "deformation", "clips", "finish", "alpha", "maps")
        if a[key] != b[key]
    ]
    return {
        "before": a,
        "after": b,
        "changed": changed,
        "flat_parts_at_rest": parts,
        "same_packed_geometry": not set(changed).intersection(
            ("shape", "deformation", "clips")
        ),
        "scope": "Packed GLBs only. Check external weights, supports, displacement, outfit and evidence separately.",
    }
