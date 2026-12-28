"""Paired image and camera metadata. Standard library only, including inside DCCs."""

import hashlib
import json
import math
import struct
from pathlib import Path

SCHEMA = "seneshal.frame/1"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(file):
    with Path(file).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def png_size(file):
    with Path(file).open("rb") as stream:
        b = stream.read(24)
    check(len(b) == 24 and b[:16] == b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR", "Expected PNG")
    return list(struct.unpack(">II", b[16:]))


def validate(d):
    check(
        d["schema"] == SCHEMA and d["engine"] in ("blender", "godot", "unreal"),
        "Schema or engine",
    )
    ue = d["engine"] == "unreal"
    check(
        d["depth"] == ("1..0" if ue else "-1..1")
        and d["camera_space"] == ("right/up/forward" if ue else "right/up/back"),
        "Unexpected camera convention",
    )
    check(
        d["world"]
        == {
            "blender": "XYZ m_per_unit in optics",
            "godot": "XYZ m",
            "unreal": "XYZ cm",
        }[d["engine"]],
        "Unexpected world convention",
    )
    check(d["projection_type"] in ("perspective", "orthographic"), "Lens")
    for k in ("view", "projection"):
        rows = d[k]
        check(
            len(rows) == 4
            and all(
                len(r) == 4
                and all(type(v) in (float, int) and math.isfinite(v) for v in r)
                for r in rows
            ),
            k,
        )
        a = [list(r) for r in rows]
        for j in range(4):
            i = max(range(j, 4), key=lambda i: abs(a[i][j]))
            a[i], a[j] = a[j], a[i]
            check(abs(a[j][j]) > 1e-14, "Degenerate matrix")
            for i in range(j + 1, 4):
                t = a[i][j] / a[j][j]
                a[i] = [x - t * y for x, y in zip(a[i], a[j])]
    check(
        all(abs(a - b) < 1e-6 for a, b in zip(d["view"][3], [0, 0, 0, 1])),
        "View must be affine",
    )
    check(
        (abs(d["projection"][3][3]) < 1e-6) == (d["projection_type"] == "perspective"),
        "Projection type mismatch",
    )
    w, h = d["size"]
    x, y, vw, vh = d["viewport"]
    check(
        all(type(n) is int for n in [w, h, x, y, vw, vh])
        and 0 <= x < x + vw <= w
        and 0 <= y < y + vh <= h,
        "Viewport outside image",
    )
    for key in (
        "engine_version",
        "scene",
        "source",
        "camera",
        "take",
        "image",
        "sha256",
        "world",
        "camera_space",
        "depth",
    ):
        check(isinstance(d[key], str) and d[key].strip(), key)
    check(
        type(d["frame"]) is int
        and type(d["seconds"]) in (float, int)
        and math.isfinite(d["seconds"]),
        "Time",
    )
    check(
        isinstance(d["conditions"], dict)
        and {"light", "exposure", "post", "warmup", "lod"} <= d["conditions"].keys(),
        "Capture conditions",
    )
    check(
        isinstance(d["objects"], list)
        and all(isinstance(s, str) for s in d["objects"]),
        "Object IDs",
    )
    return d


def header(
    engine,
    version,
    kind,
    view,
    projection,
    scene,
    source,
    camera,
    take,
    frame,
    seconds,
    size,
    conditions,
    objects,
    viewport=None,
):
    ue = engine == "unreal"
    return {
        "schema": SCHEMA,
        "engine": engine,
        "engine_version": version,
        "projection_type": kind,
        "view": view,
        "projection": projection,
        "world": {
            "blender": "XYZ m_per_unit in optics",
            "godot": "XYZ m",
            "unreal": "XYZ cm",
        }[engine],
        "camera_space": "right/up/forward" if ue else "right/up/back",
        "depth": "1..0" if ue else "-1..1",
        "scene": scene,
        "source": source,
        "camera": camera,
        "take": take,
        "frame": frame,
        "seconds": seconds,
        "size": size,
        "viewport": viewport or [0, 0, *size],
        "conditions": conditions,
        "objects": objects,
    }


def sidecar(p):
    return Path(str(p) + ".frame.json")


def save(p, metadata):
    p = Path(p)
    check(png_size(p) == metadata["size"], "PNG resolution does not match")
    packet = validate(dict(metadata, image=p.name, sha256=digest(p)))
    raw = json.dumps(packet, ensure_ascii=False, allow_nan=False, indent=2)
    with sidecar(p).open("x", encoding="utf-8") as f:
        f.write(raw + "\n")
    return packet


def read(p):
    p = Path(p)
    d = validate(json.loads(sidecar(p).read_text(encoding="utf-8-sig")))
    check(
        (d["image"], d["size"], d["sha256"]) == (p.name, png_size(p), digest(p)),
        "Image changed or wrong sidecar",
    )
    return d
