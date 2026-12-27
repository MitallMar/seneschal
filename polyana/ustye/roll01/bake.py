"""Append new motions. Source buffers, images, rig and original clips stay intact."""

from copy import deepcopy

from kinetic import Y, act, norm, rv, tr, transforms
from morph import GLB, LEGS, np, read, require, sha, write
from scipy.spatial.transform import Rotation


def seconds(f):
    return round(int(f) / 60, 8)


def rows(t, p):
    return np.column_stack([t, p]).round(8).tolist()


def keyframes(m):
    b = m.b
    p = m.p.copy()
    p[:, 1:, 0] -= m.route[:, None, 0]
    p[:, 1:, 2] -= m.route[:, None, 1]
    require(np.max(abs(p[:, 0])) < 1.0e-6, "root travel")
    fk = np.broadcast_to(np.eye(4), p.shape[:-1] + (4, 4)).copy()
    fk[:, :, :3] = transforms(p, m.q, b.rest)
    local = np.linalg.inv(fk[:, b.par]) @ fk
    local[:, 0] = b.rest[0]
    return local


def append(g, doc, buf, m):
    def accessor(data, kind):
        values = np.ascontiguousarray(data, dtype="<f4")
        require(np.isfinite(values).all(), "output floats")
        buf.extend(bytes(-len(buf) % 4))
        item = {
            "bufferView": len(doc["bufferViews"]),
            "componentType": 5126,
            "count": len(values),
            "type": kind,
        }
        if kind == "SCALAR":
            item.update(min=[float(values.min())], max=[float(values.max())])
        doc["accessors"].append(item)
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(buf), "byteLength": values.nbytes})
        buf.extend(values.tobytes())
        return len(doc["accessors"]) - 1

    key = m.s["name"]
    require(key not in [c["name"] for c in doc["animations"]], "duplicate action")
    output = {"name": key, "channels": [], "samplers": []}
    time = accessor(np.arange(m.count) / 60, "SCALAR")
    local = keyframes(m)
    for i, node in enumerate(g.ids):
        rot = Rotation.from_matrix(local[:, i, :3, :3]).as_quat()
        # Keep non-unit rest scaling above export roundoff. Otherwise the
        # first and last transform can jump at a join even with identical axes.
        scale = np.array(g.nodes[node].get("scale", [1.0, 1.0, 1.0]), float)
        if np.max(abs(scale - 1)) < 2.0e-6:
            scale = np.ones(3)
        # Choose consistent signs for the entire track, including crossings of w=0.
        rot[1:] *= np.cumprod(np.where((rot[1:] * rot[:-1]).sum(1) < 0, -1.0, 1.0))[:, None]
        for field, value, kind in [
            ("translation", local[:, i, :3, 3], "VEC3"),
            ("rotation", rot, "VEC4"),
            ("scale", np.broadcast_to(scale, (len(rot), 3)), "VEC3"),
        ]:
            output["channels"].append(
                {"sampler": len(output["samplers"]), "target": {"node": node, "path": field}}
            )
            output["samplers"].append(
                {"input": time, "output": accessor(value, kind), "interpolation": "LINEAR"}
            )
    doc["animations"].append(output)
    doc["buffers"][0]["byteLength"] = len(buf)


def metadata(m):
    b = m.b
    ts = np.arange(m.count) / 60
    end = seconds(m.count - 1)
    pads = b.pads(m.p, m.q)
    steps = m.s["support"]["steps"]

    def first(x):
        return seconds(np.searchsorted(m.t, x - 1.0e-8))

    def last(x):
        return seconds(np.searchsorted(m.t, x + 1.0e-8) - 1)

    edges = {}
    for leg, e in m.s["support"]["edges"].items():
        edges[leg] = {
            "vertex": m.measure["edge"][leg],
            "window": [first(e["times"][1]), last(e["times"][2])],
        }
    root = np.column_stack([m.route, np.zeros(m.count)])
    meta = {
        "duration": end,
        "loop": False,
        "states": [m.s["from"], m.s["to"]],
        "root": rows(ts, root),
        "contacts": {k: [[first(steps[k]["times"][1]), end]] for k in LEGS},
        "edges": edges,
        "paws": {k: rows(ts, pads[:, i]) for i, k in enumerate(LEGS)},
        "events": [{"t": first(x), "name": label} for x, label in m.s["phases"]],
    }
    for name in ["fang", "fangR", "chin"]:
        j = b.id["Jaw" if name == "chin" else "Head"]
        rest = b.book[name + "_rest"]
        meta[name] = rows(ts, m.p[:, j] + act(m.q[:, j], rest - b.r[j]))
    return meta


def world(g, book, clip, rate=240):
    meta = book["clips"][clip]
    time = np.arange(round(meta["duration"] * rate) + 1) / rate
    local = g.forward(clip, time)
    route = np.array(meta["root"])
    x, z, yaw = [np.interp(time, route[:, 0], col) for col in route[:, 1:].T]
    root = np.broadcast_to(np.eye(4), (len(time), 4, 4)).copy()
    root[:, :3, :3] = Y(np.rad2deg(yaw))
    root[:, 0, 3] = x
    root[:, 2, 3] = z
    return root[:, None] @ local


def immutable(b, g, book, names):
    n = len(b.g.clips)
    require(
        set(g.clips) == set(b.g.clips) | set(names) and set(g.clips) == set(book["clips"]),
        "protected clips",
    )
    require(g.bin[: len(b.g.bin)] == b.g.bin, "original binary")
    for k, data in b.g.doc.items():
        new = g.doc[k]
        if k in ["animations", "accessors", "bufferViews"]:
            new = new[: len(data)]
        if k == "buffers":
            continue
        require(new == data, "original " + k)
    src = deepcopy(book)
    for k in names:
        del src["clips"][k]
    require(src == b.book, "original motion data")
    return n


def export(folder, b, motions, cuts=()):
    folder.mkdir(exist_ok=False, parents=True)
    doc = deepcopy(b.g.doc)
    book = deepcopy(b.book)
    buf = bytearray(b.g.bin)
    for m in motions:
        require(
            m.b is b and np.max(np.abs(list(m.measure["debt"].values()))) < 1.0e-6, "unreachable goal"
        )
        append(b.g, doc, buf, m)
        book["clips"][m.s["name"]] = metadata(m)
    for cut in cuts:
        cut.append(b, doc, buf, book)
    path = folder / (b.kind + ".glb")
    meta = folder / "motion.json"
    b.g.save(path, doc=doc, binary=buf)
    write(meta, book)
    g = GLB(path)
    book = read(meta)
    count = immutable(b, g, book, [m.s["name"] for m in motions] + [cut.name for cut in cuts])
    checks = {"preserved": count, "sha256": {p.name: sha(p) for p in (path, meta)}, "actions": {}}
    for m in motions:
        clip = m.s["name"]
        sk = world(g, book, clip)
        dev = norm(sk[::4, 1:, :3, 3] - m.p[:, 1:]).max() * 1000
        turn = norm(rv(tr(m.q[:, 1:] @ b.rest[1:, :3, :3]) @ sk[::4, 1:, :3, :3])).max()
        require(dev < 0.02 and turn < 0.002, "export readback")
        checks["actions"][clip] = {
            "keys": m.count,
            "samples": len(sk),
            "mm": float(dev),
            "deg": float(turn),
        }
    write(folder / "body.json", b.describe())
    write(folder / "export.json", checks)
    return checks
