"""Lossless copying of the two test sets. glTF axes, parent motion stays external."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import argparse
import hashlib
import json
import struct
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parent
USTYE = HERE.parents[2]
sys.path.insert(0, str(USTYE / "roll01"))
import kinetic as k2
sys.path.pop(0)

PIVOTS = ("K02_PivotL", "K02_PivotR")
HOUND = ("runTrot", "start", "trotRun", "run")
RATE = {"hound": 60, "crab": 30}
LABEL = {"hound": "Hound", "crab": "K02"}
TARGET = {"hound": HOUND, "crab": PIVOTS}
R01 = {"K02.glb": "34d18a5f63c1340442ae623a976f6c7f151d4d14aeb9b7cfaf016e358c7c120b",
       "route.json": "fcdf276266bba125ee33d87eecc4202ce76c902d7868e3940a27639320fc72c8"}
DI = {"hound": ("DI-0001", "v11", ("0cffcb3217aa45bac86d3187fbe9ecee967ac48c00e6090d4afb55ae3e30df94",
                                 "17d6fdde95ee441f45eeabc484d55cb47d584589e8b831164472b88234c3a03b")),
      "crab": ("DI-0005", "stride01", ("1a6577706a1e3ba0083a6d7de4d870448b81df77a6e3d8143092db58b733c4eb",
                                      "081399731b7ba3e9426ebbf2e0ab7ed4bd26683b50f44795637bea18e9e0f422",
                                      "bc789a841e163095b6eb5ee01b4bf73c68793526d9109c34b03f876d871d6e74"))}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False,
                                     default=lambda a: a.tolist()) + "\n", encoding="utf-8")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def copy_once(src, dest, sig):
    b = Path(src).read_bytes()
    if hashlib.sha256(b).hexdigest() != sig:
        raise ValueError(f"Different input: {src.name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        with dest.open("xb") as out:
            out.write(b)
    if sha(dest) != sig:
        raise ValueError(f"Refuse to replace {dest}")


def matrix(r, t):
    mat = np.zeros((*t.shape[:-1], 4, 4))
    mat[..., :3, :3] = r
    mat[..., :3, 3] = t
    mat[..., 3, 3] = 1.
    return mat


def unitq(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def sample_keys(x, sub=4, rotation=False):
    """Match glTF LINEAR translation/scale and shortest-path quaternion slerp."""
    if sub == 1:
        return x
    i, j = np.divmod(np.arange((len(x) - 1) * sub + 1), sub)
    t = (j / sub).reshape((-1,) + (1,) * (x.ndim - 1))
    a, b = x[i], x[np.minimum(i + 1, len(x) - 1)]
    if not rotation:
        return (1-t) * a + t*b
    a, b = unitq(a), unitq(b)
    dot = (a*b).sum(-1, keepdims=True)
    b = np.where(dot < 0, -b, b)
    theta = np.arccos(np.clip(abs(dot), 0, 1))
    return unitq((1-t)*np.sinc((1-t)*theta/np.pi)*a + t*np.sinc(t*theta/np.pi)*b)


def rot(q):
    return R.from_quat(q.reshape(-1, 4)).as_matrix().reshape(*q.shape[:-1], 3, 3)


def quat(a, ref):
    q = R.from_matrix(a.reshape(-1, 3, 3)).as_quat().reshape(*a.shape[:-2], 4)
    return np.where((q*ref).sum(-1, keepdims=True) < 0, -q, q)


class Asset:
    def __init__(self, path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        magic, version, length, n, typ = struct.unpack_from("<4sIII4s", raw)
        assert (magic, version, length, typ) == (b"glTF", 2, len(raw), b"JSON")
        self.doc = d = json.loads(raw[20:20+n])
        assert raw[n+24:n+28] == b"BIN\0" and len(d["buffers"]) == 1
        self.raw = raw[n+28:n+28+d["buffers"][0]["byteLength"]]
        skin, = d["skins"]
        self.joints = skin["joints"]
        self.J = len(self.joints)
        self.names = [d["nodes"][j]["name"] for j in self.joints]
        self.index = self.names.index
        self.parent = np.full(self.J, -1, int)
        for i, j in enumerate(self.joints):
            for node in d["nodes"][j].get("children", []):
                self.parent[self.joints.index(node)] = i
        assert np.all(self.parent < np.arange(self.J)) and np.all(self.parent[1:] >= 0)
        self.inv = self.array(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        self.bind = np.linalg.inv(self.inv)
        self.pr = d["meshes"][0]["primitives"][0]
        assert len(d["meshes"]) == len(d["meshes"][0]["primitives"]) == 1
        a = self.pr["attributes"]
        self.x = self.array(a["POSITION"]).astype(float)
        self.w = self.array(a["WEIGHTS_0"]).astype(float)
        self.ids = self.array(a["JOINTS_0"]).astype(int)
        self.f = self.array(self.pr["indices"]).reshape(-1, 3).astype(int)
        assert abs(self.w.sum(1)-1).max() < 1e-5
        self.w /= self.w.sum(1, keepdims=True)
        self.clips = {a["name"]: a for a in d["animations"]}
        assert len(self.clips) == len(d["animations"])

    def array(self, idx):
        a = self.doc["accessors"][idx]
        v = self.doc["bufferViews"][a["bufferView"]]
        n = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a["type"]]
        t = np.dtype({5121:"u1", 5123:"<u2", 5125:"<u4", 5126:"<f4"}[a["componentType"]])
        assert not a.get("normalized") and "sparse" not in a and v["buffer"] == 0
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.ndarray((a["count"], n), dtype=t, buffer=self.raw, offset=start,
                          strides=(v.get("byteStride", t.itemsize*n), t.itemsize))

    def channels(self, name):
        a = self.clips[name]
        for c in a["channels"]:
            key = (self.joints.index(c["target"]["node"]), c["target"]["path"])
            sampler = a["samplers"][c["sampler"]]
            assert sampler.get("interpolation", "LINEAR") in ("LINEAR", "STEP")
            yield key, sampler

    def keys(self, name, rate):
        channels = dict(self.channels(name))
        assert len(channels) == 3 * self.J
        times = max((self.array(x["input"]).ravel() for x in channels.values()), key=len)
        assert abs(times - np.arange(len(times))/rate).max() < 2e-6

        def values(i, what):
            sam = channels[i, what]
            t = self.array(sam["input"]).ravel()
            y = self.array(sam["output"]).astype(float)
            if np.array_equal(t, times) and sam.get("interpolation", "LINEAR") == "LINEAR":
                return y
            # The three inherited F03 clips abbreviate constant tracks.
            assert len(y) == 2 and np.allclose(t, times[[0, -1]], atol=2e-6)
            assert abs(y - y[0]).max() < 1e-5
            if sam.get("interpolation") == "STEP":
                return y[(times >= t[1]).astype(int)]
            return sample_keys(y, len(times)-1, what == "rotation")

        return tuple(np.stack([values(i, typ) for i in range(self.J)], 1)
                     for typ in ("rotation", "translation", "scale"))

    def global_poses(self, keys, sub=4):
        q, t, s = keys
        a = matrix(rot(sample_keys(q, sub, True)) * sample_keys(s, sub)[:, :, None, :],
                   sample_keys(t, sub))
        for i, j in enumerate(self.parent):
            if j >= 0:
                a[:, i] = a[:, j] @ a[:, i]
        return a

    def export(self, filename, replacements):
        """Append new arrays to a copy. Source buffers and inactive animations remain intact."""
        d = deepcopy(self.doc)
        raw = bytearray(self.raw)
        def block(data):
            if not np.isfinite(data).all():
                raise ValueError("Nonfinite output track")
            arr = np.ascontiguousarray(data, dtype="<f4")
            raw.extend(bytes(-len(raw) % 4))
            view = dict(buffer=0, byteLength=arr.nbytes, byteOffset=len(raw))
            entry = dict(bufferView=len(d["bufferViews"]), componentType=5126, count=len(arr),
                         type={1:"SCALAR", 3:"VEC3", 4:"VEC4"}[arr.shape[1]])
            if arr.shape[1] == 1:
                entry.update(min=[float(arr.min())], max=[float(arr.max())])
            d["bufferViews"].append(view)
            d["accessors"].append(entry)
            raw.extend(arr.tobytes())
            return len(d["accessors"])-1
        for a in d["animations"]:
            if a["name"] not in replacements:
                continue
            entry = replacements[a["name"]]
            for (j, typ), channel in zip((k for k,_ in self.channels(a["name"])), a["channels"]):
                sm = a["samplers"][channel["sampler"]]
                if (j, typ) not in entry:
                    continue
                new = entry[j, typ]
                if len(new) != len(self.array(sm["input"])):
                    sm["input"] = block((np.arange(len(new))/30.)[:, None])
                sm["output"] = block(new)
        d["buffers"][0]["byteLength"] = len(raw)
        raw.extend(bytes(-len(raw) % 4))
        blob = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode()
        blob += b" " * (-len(blob) % 4)
        head = struct.pack("<4sIII4s", b"glTF", 2, 28+len(blob)+len(raw), len(blob), b"JSON")
        with Path(filename).open("xb") as file:
            file.write(head + blob + struct.pack("<I4s", len(raw), b"BIN\0") + raw)


def prepare(work, art, archive):
    base = work / "input"
    for species, (num, rev, hashes) in DI.items():
        card = read(USTYE / "library" / "catalog" / (num + ".json"))
        files = next(i["files"] for i in card["versions"] if i["rev"] == rev)
        for slot, sig in zip(["glb", "motion", "feet"], hashes):
            f = next(v for v in files if v["slot"] == slot)
            assert f["sha256"] == sig
            source = art / f["path"]
            copy_once(source, base / ("approved" if species == "crab" else "hound") / source.name, sig)
    for name, sig in R01.items():
        copy_once(archive / name, base / "r01" / name, sig)
    early, approved = [Asset(base / x / "K02.glb") for x in ("r01", "approved")]
    for field in ("nodes", "skins", "meshes"):
        assert early.doc[field] == approved.doc[field]
    for field in ("x", "ids", "w", "f", "inv"):
        assert np.array_equal(getattr(early,field), getattr(approved,field))
    edits = {}
    meta = read(base / "approved" / "route.json")
    old = read(base / "r01" / "route.json")
    for field in ("roles","rate","parent_scale","root_rate"):
        assert old[field] == meta[field]
    for name in PIVOTS:
        edits[name] = {k: early.array(v["output"]) for k,v in early.channels(name)}
        meta["clips"][name] = old["clips"][name]
    dest = base / "crab"
    dest.mkdir(exist_ok=True)
    if not (dest / "K02.glb").exists():
        approved.export(dest / "K02.glb", edits)
    if not (dest / "route.json").exists():
        dump(dest / "route.json", meta)
    assert read(dest / "route.json") == meta
    copy_once(base / "approved" / "feet.json", dest / "feet.json", DI["crab"][2][2])
    combo = Asset(dest / "K02.glb")
    for name in combo.clips:
        donor = early if name in PIVOTS else approved
        if name not in PIVOTS:
            assert combo.clips[name] == approved.clips[name] and combo.raw.startswith(approved.raw)
        assert all(np.array_equal(a,b) for a,b in zip(combo.keys(name,30), donor.keys(name,30)))
    manifest = {f.relative_to(base).as_posix():sha(f) for f in sorted(base.glob("*/*"))}
    dump(work / "inputs.json", manifest)
    print("Validated", len(manifest), "files, including all", len(combo.clips), "carried clips")


def verify(work):
    for name, sig in read(work / "inputs.json").items():
        if sha(work / "input" / name) != sig:
            raise ValueError(f"Changed input {name}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("art", type=Path)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    prepare(args.work, args.art, args.archive)
    verify(args.work)
