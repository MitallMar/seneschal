"""Read local GLB 2 assets without calling an importer or resolving external URLs."""
from __future__ import annotations
import hashlib
import json
import math
import struct
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def at(items, key):
    require(type(key) is int and 0 <= key < len(items), f"Недействительный индекс {key}")
    return items[key]


def inspect_glb(path: Path):
    size = path.stat().st_size
    with path.open("rb") as stream:
        magic, version, length, n, typ = struct.unpack("<4sIII4s", stream.read(20))
        require((magic, version, length, typ) == (b"glTF", 2, size, b"JSON"), "Повреждён заголовок GLB 2")
        require(0 < n <= min(size - 28, 64 << 20) and not n % 4, "Размер JSON")
        doc = json.loads(stream.read(n))
        require(doc["asset"]["version"] == "2.0", "Ожидается glTF 2.0")
        nb, tag = struct.unpack("<I4s", stream.read(8))
        require(nb == size - n - 28 and tag == b"BIN\0" and not nb % 4, "Неполный буфер GLB")
        buffers = doc["buffers"]
        require(buffers and 0 <= nb - buffers[0]["byteLength"] <= 3, "Размер буфера GLB")
        require(all("uri" not in b for b in buffers + doc.get("images", [])), "Для библиотеки нужен автономный GLB без URI")
        # A meshopt fallback may have a second, virtual buffer. Geometry is
        # inventoried from accessor counts. It is not decompressed here.
        for b in buffers[1:]:
            require(b.get("extensions", {}).get("EXT_meshopt_compression", {}).get("fallback"), "Внешний буфер")
        views = doc.get("bufferViews", [])
        for view in views:
            extent = at(buffers, view["buffer"])["byteLength"]
            start, span = view.get("byteOffset", 0), view["byteLength"]
            require(0 <= start < start + span <= extent, "Выход за границы буфера")
        for image in doc.get("images", []):
            at(views, image["bufferView"])
        nodes = doc["nodes"]
        acc = doc["accessors"]
        def array(i):
            a = at(acc, i)
            require(type(a["count"]) is int and a["count"] > 0, "Пустой accessor")
            if "bufferView" in a:
                at(views, a["bufferView"])
            return a

        def samples(index):
            a = array(index)
            require(a.get("componentType") == 5126 and "sparse" not in a, "Поддерживаются обычные float32 ключи")
            width = {"SCALAR":1, "VEC3":3, "VEC4":4, "MAT4":16}[a["type"]]*4
            view = at(views, a["bufferView"])
            stride, start = view.get("byteStride", width), a.get("byteOffset", 0)
            end = start+(a["count"]-1)*stride+width
            require(view["buffer"] == 0 and stride >= width and start >= 0 and end <= view["byteLength"], "Повреждены данные ключей")
            require("EXT_meshopt_compression" not in view.get("extensions", {}), "Ключи требуют декодера")
            stream.seek(28+n+view.get("byteOffset", 0)+start)
            data = stream.read(end-start)
            if stride != width:
                data = b"".join(data[i:i+width] for i in range(0, len(data), stride))
            require(len(data) == width*a["count"], "Короткая дорожка")
            return data

        cache = {}
        def key_info(i):
            if i not in cache:
                a = array(i)
                data = samples(i)
                t = [x[0] for x in struct.iter_unpack("<f", data)] if a["type"] == "SCALAR" else None
                cache[i] = (hashlib.sha256(data).hexdigest(), t)
            return cache[i]

        parents = {}
        for i, node in enumerate(nodes):
            for child in node.get("children", []):
                at(nodes, child)
                require(child not in parents, "Двойной родитель")
                parents[child] = i
        def lineage(i):
            chain = []
            while i is not None:
                require(i not in chain, "Цикл узлов")
                chain.append(i)
                i = parents.get(i)
            return chain
        for i in range(len(nodes)):
            lineage(i)
        def label(i):
            return at(nodes, i).get("name") or f"node-{i}"
        def matrix(i):
            nd = nodes[i]
            return nd.get("matrix", [nd.get("translation",[0,0,0]), nd.get("rotation",[0,0,0,1]), nd.get("scale",[1,1,1])])

        metrics = {}
        skins = doc.get("skins", [])
        mesh_ids = []
        tris = vertices = morphs = 0
        for i, node in enumerate(nodes):
            if "skin" in node:
                at(skins, node["skin"])
            if "mesh" not in node:
                continue
            mesh_ids.append(node["mesh"])
            mesh = at(doc["meshes"], node["mesh"])
            morphs += max((len(p.get("targets", [])) for p in mesh["primitives"]), default=0)
            for primitive in mesh["primitives"]:
                require(primitive.get("mode", 4) == 4, "Поддерживаются треугольники")
                pos = primitive["attributes"]["POSITION"]
                vertices += array(pos)["count"]
                count = array(primitive.get("indices", pos))["count"]
                require(count % 3 == 0, "Число индексов не кратно трём")
                tris += count//3
        require(tris > 0, "Нет поверхности")
        metrics.update(triangles=tris, vertices=vertices, meshes=len(mesh_ids), images=len(doc.get("images", [])),
                       materials=len(doc.get("materials", [])), morphs=morphs,
                       extensions=sorted(doc.get("extensionsRequired", [])))
        rigs = []
        for skin in skins:
            joints = skin["joints"]
            require(len(joints) > 0 and len(set(joints)) == len(joints), "Пустые или повторные суставы")
            unique = len({label(i) for i in joints}) == len(joints)
            hierarchy, bind = [], []
            if "inverseBindMatrices" in skin:
                inverse = skin["inverseBindMatrices"]
                require(array(inverse)["count"] == len(joints) and array(inverse)["type"] == "MAT4", "Число обратных матриц")
                values = samples(inverse)
            else:
                values = bytes(64*len(joints))
            for ix, joint in enumerate(joints):
                name = label(joint)
                chain = lineage(joint)
                parent = next((p for p in chain[1:] if p in joints), None)
                hierarchy.append([name, label(parent) if parent is not None else ""])
                bind.append([name, [matrix(p) for p in chain], values[64*ix:64*(ix+1)].hex()])
            rigs.append(dict(bones=len(joints), unique=unique, layout=fingerprint(sorted(hierarchy)),
                             bind=fingerprint(sorted(bind, key=lambda x:x[0])), roots=sorted([name for name, parent in hierarchy if not parent])))
        metrics["rigs"] = rigs
        clips = {}
        for anim in doc.get("animations", []):
            name = anim.get("name")
            require(name and name not in clips and anim["channels"], "Клип без имени или имя повторяется")
            paths = []
            t0, t1, key_count = math.inf, -math.inf, 0
            for channel in anim["channels"]:
                sampler = at(anim["samplers"],channel["sampler"])
                target = channel["target"]
                path_key = [label(i) for i in reversed(lineage(target["node"]))]
                inputs, outputs = sampler["input"], sampler["output"]
                ts_hash, ts = key_info(inputs)
                require(ts and all(math.isfinite(x) and x >= 0 for x in ts) and all(t>s for s,t in zip(ts, ts[1:])), "Неверная ось времени")
                interpolation = sampler.get("interpolation", "LINEAR")
                if target["path"] != "weights":
                    require(array(outputs)["count"] == len(ts)*(3 if interpolation=="CUBICSPLINE" else 1), "Число значений дорожки")
                paths.append([path_key,target["path"],interpolation,ts_hash,key_info(outputs)[0]])
                t0, t1, key_count = min(t0, ts[0]), max(t1, ts[-1]), key_count+len(ts)
            clips[name] = dict(seconds=round(t1-t0,6), tracks=len(paths), keys=key_count, digest=fingerprint(sorted(paths)))
        metrics["clips"] = clips
        return metrics
