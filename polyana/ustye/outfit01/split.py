"""Extract reusable worn pieces without resampling any vertex or animation accessor."""

import json
import struct
import sys
from copy import deepcopy
from pathlib import Path

from base import Glb, fresh, read, require, save, sha

ASSETS = {
    "E16": "Открытый шлем перевала",
    "E39": "Нагрудник перевала",
    "EQ18": "Плащ проводника",
    "EQ16": "Походные штаны",
    "EQ17": "Пояс искателя",
    "EQ13": "Перчатки дозорного",
    "E37": "Стёганая куртка",
    "E18": "Наручи «Гончая»",
}
EXISTING = {"E37": "DI-0052", "E18": "DI-0107"}
GROUPS = {
    "E16": ["E16"],
    "E39": ["E39", "E39.L", "E39.R"],
    "EQ18": ["EQ18", "EQ18_yoke"],
    "E37": ["E37", "E37.L", "E37.R"],
    "EQ16": ["EQ16", "EQ16.L", "EQ16.R"],
    "EQ17": ["EQ17"],
    "EQ13": ["EQ13.L", "EQ13.R"],
    "E18": ["E18.L", "E18.R"],
}


def extract(g, code, out):
    d = deepcopy(g.j)
    meshes = d["meshes"]
    d["meshes"] = []
    # Stable joint indices, no unrelated geometry. These empty nodes carry no animation.
    for j, node in enumerate(d["nodes"]):
        if "mesh" not in node:
            continue
        if node["name"] not in GROUPS[code]:
            d["nodes"][j] = {"name": "Spare" + str(j)}
            continue
        d["meshes"].append(meshes[node["mesh"]])
        node["mesh"] = len(d["meshes"]) - 1
    require(len(d["meshes"]) == len(GROUPS[code]), "missing " + code)
    data = bytearray()
    remap = {}
    for k in ("bufferViews", "accessors", "materials", "textures", "images", "samplers"):
        d[k] = []
        remap[k] = {}

    def item(name, i, handle):
        if i not in remap[name]:
            value = deepcopy(g.j[name][i])
            handle(value)
            remap[name][i] = len(d[name])
            d[name].append(value)
        return remap[name][i]

    def view(i):
        def write(v):
            data.extend(b"\0" * (-len(data) % 4))
            v["byteOffset"] = len(data)
            data.extend(g.block(i))

        return item("bufferViews", i, write)

    def use(v):
        v["bufferView"] = view(v["bufferView"])

    def acc(i):
        return item("accessors", i, use)

    def texture(t):
        t["source"] = item("images", t["source"], use)
        if "sampler" in t:
            t["sampler"] = item("samplers", t["sampler"], lambda row: None)

    def maps(m):
        for k, r in m.items():
            if k.endswith("Texture") and isinstance(r, dict):
                r["index"] = item("textures", r["index"], texture)
            elif isinstance(r, dict):
                maps(r)

    for mesh in d["meshes"]:
        for p in mesh["primitives"]:
            p["material"] = item("materials", p["material"], maps)
            p["indices"] = acc(p["indices"])
            p["attributes"] = {k: acc(v) for k, v in p["attributes"].items()}
    for clip in d["animations"]:
        for s in clip["samplers"]:
            for k in ("input", "output"):
                s[k] = acc(s[k])
    for s in d["skins"]:
        s["inverseBindMatrices"] = acc(s["inverseBindMatrices"])
    if not d["samplers"]:
        del d["samplers"]
    data.extend(b"\0" * (-len(data) % 4))
    d["buffers"][0]["byteLength"] = len(data)
    head = json.dumps(d, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    head += b" " * (-len(head) % 4)
    with out.open("xb") as file:
        file.write(
            struct.pack("<4sIII4s", b"glTF", 2, 28 + len(head) + len(data), len(head), b"JSON")
        )
        file.write(head)
        file.write(struct.pack("<I4s", len(data), b"BIN\0"))
        file.write(data)
    check = Glb(out)
    require(check.clips.keys() == g.clips.keys(), "wrong clips")
    for key in ("bufferViews",):
        for i, j in remap[key].items():
            require(g.block(i) == check.block(j), "changed buffer")
    return {
        "file": out.name,
        "sha256": sha(out),
        "groups": GROUPS[code],
        "bytes": out.stat().st_size,
    }


def split(folder, out):
    fit = read(folder / "fit.json")
    fresh(out)
    gear = {k: {} for k in ASSETS}
    for mesh in ("detail", "lod"):
        g = Glb(folder / (mesh + ".glb"))
        require(g.sha == fit["meshes"][mesh]["sha256"], "different kit")
        for code in ASSETS:
            gear[code][mesh] = extract(
                g, code, out / (code + ("_lod" if mesh == "lod" else "") + ".glb")
            )
    save(out / "items.json", gear)
    print("SPLIT_OK", len(gear) * 2)


if __name__ == "__main__":
    split(*map(Path, sys.argv[1:]))
