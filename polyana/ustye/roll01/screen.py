"""Pack actual skin data and measured playback matrices into file://-safe scripts."""

import base64
import json
import shutil

from kinetic import transforms
from morph import HERE, WORK, Body, np, read, require


def pack(a, dtype="<f4"):
    return base64.b64encode(np.ascontiguousarray(a, dtype=dtype)).decode("ascii")


def script(path, name, obj):
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    path.write_text("window." + name + "=" + data + ";\n", encoding="utf-8", newline="\n")


def model(b, path):
    g = b.g
    parts = g.doc["meshes"][0]["primitives"]
    require(len(parts) in (1, 2), "M2 materials")
    keys = ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT", "JOINTS_0", "WEIGHTS_0")
    mesh = np.concatenate(
        [np.column_stack([g.array(prim["attributes"][k]) for k in keys]) for prim in parts]
    )
    require(mesh.shape == (len(b.v), 20) and b.f.max() < 65536, "viewer format")

    def image(n):
        info = g.doc["images"][g.doc["textures"][n]["source"]]
        view = g.doc["bufferViews"][info["bufferView"]]
        i = view.get("byteOffset", 0)
        return (
            "data:"
            + info["mimeType"]
            + ";base64,"
            + base64.b64encode(g.bin[i : i + view["byteLength"]]).decode()
        )

    m = g.doc["materials"][0]
    p = m["pbrMetallicRoughness"]
    images = [
        image(x["index"])
        for x in (p["baseColorTexture"], m["normalTexture"], p["metallicRoughnessTexture"])
    ]
    detail = None
    if len(parts) > 1:
        f = g.doc["materials"][parts[1]["material"]]["pbrMetallicRoughness"]
        detail = {
            "first": len(g.array(parts[0]["indices"])),
            "base": f.get("baseColorFactor", [1, 1, 1, 1])[:3],
            "mapped": "baseColorTexture" in f,
            "roughness": f["roughnessFactor"],
        }
        if detail["mapped"]:
            images.append(image(f["baseColorTexture"]["index"]))
    script(
        path,
        "modelData",
        {
            "extra": detail,
            "vertices": pack(mesh),
            "indices": pack(b.f, "<u2"),
            "textures": images,
            "form": b.describe(),
        },
    )


def data(b, sk):
    pose = sk @ b.g.bind
    c = b.local_com + b.r
    center = np.einsum("nkij,kj->nki", pose[:, :, :3, :3], c) + pose[:, :, :3, 3]
    cm = np.einsum("nki,k->ni", center, b.m / b.m.sum())
    radii = np.array([0] + [np.median(x["half"]) for x in b.proxy])
    return {
        "bones": pack(pose[:, :, :3]),
        "cm": pack(cm),
        "joints": pack(sk[:, :, :3, 3]),
        "ao": pack(
            np.concatenate([center, np.broadcast_to(radii, center.shape[:2])[..., None]], axis=-1)
        ),
    }


def quick(m, path=None):
    if path is None:
        path = WORK / "probes" / m.b.kind
    path.mkdir(parents=True, exist_ok=True)
    b = m.b
    if not (path / "model.js").exists():
        model(b, path / "model.js")
    sk = np.broadcast_to(np.eye(4), m.p.shape[:-1] + (4, 4)).copy()
    sk[:, :, :3] = transforms(m.p, m.q, b.rest)
    script(path / "keys.js", "take", dict(**data(b, sk), frames=len(m.t), height=b.height))
    shutil.copyfile(HERE / "render.js", path / "render.js")
    (path / "index.html").write_text(
        """<!doctype html><meta charset="utf-8">
<style>*{margin:0}canvas{display:block}</style><canvas id="view"></canvas>
<script src="model.js"></script><script src="keys.js"></script><script src="render.js"></script>
<script>scene=new Theatre(view);ready=scene.load(modelData,take)</script>""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    from motion import Motion

    m = Motion(Body(), read(HERE / "over.json"))
    m.solve()
    quick(m)
