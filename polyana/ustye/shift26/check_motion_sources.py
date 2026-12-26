"""Read public glTF metadata in memory, without exporting or altering project assets.

The clip buffers use EXT_meshopt_compression. This survey reads the glTF JSON
and time-accessor bounds only. It never interprets the compressed samples.
"""
import concurrent.futures
import json
import math
import struct
import urllib.request

REV = "342da14956893dab0d2a4687588c2ce09f423e01"
ART = "5f5b23426cca0de00093cd6ac81797cf95644278"
ASSET_ROOT = "static/assets/fox/"
BASE = "https://raw.githubusercontent.com/Mesh2Motion/mesh2motion-app/" + REV + "/"


def read_public(url):
    with urllib.request.urlopen(url, timeout=30) as resp:
        return resp.read()


def paths(repo, rev, prefix, suffix):
    url = f"https://api.github.com/repos/Mesh2Motion/{repo}/git/trees/{rev}?recursive=1"
    tree = json.loads(read_public(url))
    assert tree["sha"] == rev and not tree.get("truncated")
    return sorted(
        row["path"][len(prefix):-len(suffix)]
        for row in tree["tree"]
        if row["type"] == "blob" and row["path"].startswith(prefix)
        and row["path"].endswith(suffix)
    )


def header(raw):
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("Invalid GLB envelope")
    if 20 + length > len(raw):
        raise ValueError("Truncated JSON")
    return json.loads(raw[20:20+length])


def load(name):
    return header(read_public(BASE + ASSET_ROOT + name + ".glb"))


def skeleton(doc):
    skin, = doc["skins"]
    nodes = doc["nodes"]
    names = {i: nodes[i]["name"] for i in skin["joints"]}
    assert len(set(names.values())) == len(names)
    edges = {
        name: sorted(names[k] for k in nodes[i].get("children", []) if k in names)
        for i, name in names.items()
    }
    transforms = {
        name: [nodes[i].get(t) for t in ("translation", "rotation", "scale", "matrix")]
        for i, name in names.items()
    }
    return edges, transforms


def measure(name, reference):
    doc = load("animations/" + name)
    assert skeleton(doc) == reference, name
    anim, = doc["animations"]
    targets, start, end = set(), math.inf, -math.inf
    for channel in anim["channels"]:
        item = anim["samplers"][channel["sampler"]]
        t = doc["accessors"][item["input"]]
        v = doc["accessors"][item["output"]]
        assert item.get("interpolation", "LINEAR") in ("LINEAR", "STEP")
        assert t["type"] == "SCALAR" and t["componentType"] == 5126
        assert t["count"] == v["count"] and t["count"] > 0
        start, end = min(start, t["min"][0]), max(end, t["max"][0])
        target = channel["target"]
        targets.add((doc["nodes"][target["node"]]["name"], target["path"]))
    expected = {(j, p) for j in reference[0] for p in ("rotation", "translation", "scale")}
    assert targets == expected and len(anim["channels"]) == len(targets)
    assert end > start and "EXT_meshopt_compression" in doc.get("extensionsRequired", [])
    return name, len(targets), round(end - start, 4)


def main():
    clips = paths("mesh2motion-app", REV, ASSET_ROOT + "animations/", ".glb")
    source = paths("mesh2motion-assets", ART, "rigs/fox/animation-fox-", ".blend")
    assert clips == source and len(clips) == 21
    ref = skeleton(load("model"))
    assert len(ref[0]) == 53 and skeleton(load("skeleton")) == ref
    dog = skeleton(load("variations/dog"))
    assert ref[0] == dog[0]
    changed = sum(
        abs(math.hypot(*(ref[1][name][0] or [0]*3)) -
            math.hypot(*(dog[1][name][0] or [0]*3))) > 1e-4
        for name in ref[0]
    )
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda name: measure(name, ref), clips))
    print(json.dumps({"clips": results, "joints": len(ref[0]),
                      "dog_local_translation_length_differences": changed}, indent=2))


if __name__ == "__main__":
    main()
