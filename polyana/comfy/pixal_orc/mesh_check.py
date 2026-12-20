"""Topology diagnostics on packed, indexed GLB triangle meshes with split UVs."""
import json
import struct
import sys
from pathlib import Path

import numpy as np


def check(path):
    with path.open("rb") as f:
        magic, version, total, length, kind = struct.unpack("<4sIII4s", f.read(20))
        assert magic == b"glTF" and version == 2 and kind == b"JSON" and total == path.stat().st_size
        doc = json.loads(f.read(length))
        size, kind = struct.unpack("<I4s", f.read(8))
        assert kind == b"BIN\0" and f.tell() + size == total
        base = f.tell()

        def read(index, width):
            acc = doc["accessors"][index]
            view = doc["bufferViews"][acc["bufferView"]]
            dtype = np.dtype({5123: "<u2", 5125: "<u4", 5126: "<f4"}[acc["componentType"]])
            assert view.get("byteStride", width * dtype.itemsize) == width * dtype.itemsize
            f.seek(base + view.get("byteOffset", 0) + acc.get("byteOffset", 0))
            return np.fromfile(f, dtype=dtype, count=acc["count"] * width).reshape(-1, width)

        primitive, = doc["meshes"][0]["primitives"]
        assert primitive.get("mode", 4) == 4
        verts = read(primitive["attributes"]["POSITION"], 3)
        faces = read(primitive["indices"], 1).reshape(-1, 3)
        assert np.isfinite(verts).all() and faces.max() < len(verts)
        if "TEXCOORD_0" in primitive["attributes"]:
            uv = read(primitive["attributes"]["TEXCOORD_0"], 2)
            assert len(uv) == len(verts) and np.isfinite(uv).all()
    verts[verts == 0] = 0  # canonicalize negative zero for exact position comparisons
    unique, ids = np.unique(verts.view("V12").ravel(), return_inverse=True)
    tri = ids.ravel()[faces].astype(np.int64)
    v = len(unique)
    edges = np.empty((3, len(faces)), np.int64)
    for i in range(3):
        x, y = tri[:, i], tri[:, (i + 1) % 3]
        edges[i] = np.minimum(x, y) * v + np.maximum(x, y)
    keys, counts = np.unique(edges, return_counts=True)
    return dict(file=path.name, vertices=len(verts), distinct_positions=v, triangles=len(tri),
                boundary_edges=int((counts == 1).sum()), edges_over_two=int((counts > 2).sum()),
                collapsed_edges=int((keys // v == keys % v).sum()), euler=v-len(keys)+len(tri),
                attributes=list(primitive["attributes"]), images=len(doc.get("images", [])))


if __name__ == "__main__":
    for file in sys.argv[1:]:
        print(json.dumps(check(Path(file))))
