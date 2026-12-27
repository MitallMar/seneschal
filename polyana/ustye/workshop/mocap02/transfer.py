"""Make one self-contained GLB with only the recovered takes. No reference curves
or embedded action metadata. The platform translation goes into Root exactly once.
"""

import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, read, write, digest, rig_at, arrayfile, HERE, C, CLIPS, norm
from pack import tracks
from engine02 import engine, VERSIONS
from evaluate import angle, apply


def decode(path):
    raw = path.read_bytes()
    magic, rev, length, size, kind = struct.unpack_from("<4sIII4s", raw)
    assert magic == b"glTF" and rev == 2 and length == len(raw) and kind == b"JSON"
    amount, kind = struct.unpack_from("<I4s", raw, 20 + size)
    assert kind == b"BIN\0" and amount + 28 + size == length
    return json.loads(raw[20 : 20 + size]), raw[28 + size :]


def export(base, mode, method, assembled=None):
    if mode not in ("pair", "trio", "budget", "small") or method not in ("edge", "plant"):
        raise ValueError("Only recovered motions")
    out = base / ("Capture" if assembled is None else "Assembly")
    model = out / "Hound/Hound.glb"
    if model.exists():
        raise FileExistsError(model)
    model.parent.mkdir(exist_ok=True, parents=True)
    (out / "QA").mkdir(exist_ok=True)
    src = base / "v11/Hound.glb"
    assert digest(src) == VERSIONS["v11"][1]
    d, bin0 = decode(src)
    rig = rig_at(base)
    assert set(d) == set(
        "asset scene scenes nodes animations materials meshes skins accessors bufferViews buffers images samplers textures".split()
    )
    assert len(d["meshes"]) == 1 and len(d["meshes"][0]["primitives"]) == 1 and len(d["skins"]) == 1
    prim = d["meshes"][0]["primitives"][0]
    assert set(prim["attributes"].values()) | {
        prim["indices"],
        d["skins"][0]["inverseBindMatrices"],
    } == set(range(8))
    # Repack the neutral asset, keeping only mesh, inverse bind matrices and embedded images.
    d["animations"] = []
    d["accessors"] = d["accessors"][:8]
    views = d["bufferViews"]
    d["bufferViews"] = []
    data = bytearray()

    def block(payload, options=None):
        data.extend(bytes((-len(data)) % 4))
        pos = len(data)
        data.extend(payload)
        view = dict(options or {})
        view.update(buffer=0, byteOffset=pos, byteLength=len(payload))
        d["bufferViews"].append(view)
        return len(d["bufferViews"]) - 1

    for target in d["accessors"] + d["images"]:
        assert "sparse" not in target
        v = views[target["bufferView"]]
        pos = v.get("byteOffset", 0)
        target["bufferView"] = block(bin0[pos : pos + v["byteLength"]], v)

    def accessor(values, kind):
        values = np.ascontiguousarray(values, dtype="<f4")
        assert np.isfinite(values).all()
        entry = dict(bufferView=block(values.tobytes()), componentType=5126, count=len(values), type=kind)
        if kind == "SCALAR":
            entry.update(min=[float(values[0])], max=[float(values[-1])])
        d["accessors"].append(entry)
        return len(d["accessors"]) - 1

    lib = read(base / "Stand/data/index.json")
    nodes = {n["name"]: i for i, n in enumerate(d["nodes"])}
    info = {}
    for ver, clip in [("v10", "run")] + [("v11", k) for k in CLIPS]:
        take = clip + ver if clip == "run" else clip
        rec = lib[ver]["cases"][mode][clip]
        tag = rec["solve"]
        srcfile = base / "sealed/solve" / mode / tag / (method + ".npz")
        solution = arrayfile(srcfile)
        assert str(solution["obs"]) == rec["id"]
        if assembled is None:
            params = tracks(rig, solution["G"], solution["P"])
        else:
            G, P = assembled[take]
            params = tracks(rig, G, P)
        path = arrayfile(base / "sealed/floor" / (tag + ".npz"))
        T = np.vstack([np.zeros(3), np.cumsum(path["delta"], axis=0)])
        if assembled is None:
            params[:, 0, :3] += T @ C.T
        motion = dict(name=take, channels=[], samplers=[])
        times = accessor(path["seconds"], "SCALAR")
        for j, bone in enumerate(rig.names):
            for attr, values in (
                ("translation", params[:, j, :3]),
                ("rotation", params[:, j, 3:]),
                ("scale", np.ones_like(params[:, j, :3])),
            ):
                target = dict(node=nodes[bone], path=attr)
                motion["channels"].append(dict(sampler=len(motion["samplers"]), target=target))
                out_id = accessor(values, "VEC4" if attr == "rotation" else "VEC3")
                motion["samplers"].append(dict(input=times, output=out_id, interpolation="LINEAR"))
        d["animations"].append(motion)
        info[take] = dict(key="/".join([ver, mode, clip, method]), keys=len(params), sha=digest(srcfile))
    d["asset"]["generator"] = "MoCap02, synthetic capture study"
    d["buffers"] = [dict(byteLength=len(data))]
    meta = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode()
    meta += b" " * ((-len(meta)) % 4)
    data.extend(bytes((-len(data)) % 4))
    with model.open("xb") as file:
        file.write(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(meta) + len(data), len(meta), b"JSON"))
        file.write(meta)
        file.write(struct.pack("<I4s", len(data), b"BIN\0"))
        file.write(data)
    assert decode(model)[0] == d
    write(out / "takes.json", dict(glb=digest(model), takes=info))
    engine.copy(base / "Stand/Hound/Hound.glb.import", model.with_suffix(".glb.import"), engine.PROFILE)
    (out / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Capture 02 · Test"\n[editor]\nrun/main_run_args="--audio-driver Dummy"\n',
        encoding="utf-8",
    )
    engine.copy(HERE / "transfer.gd", out / "QA/transfer.gd")
    print("EXPORTED", len(info), digest(model))


def verify(base, dump):
    folder = base / "Capture"
    meta = read(folder / "takes.json")
    assert meta["glb"] == digest(folder / "Hound/Hound.glb")
    cov = read(base / "trials/coverage.json")
    player = base / "logs" / cov["game"]
    ref = read(player / "skin.json")
    head = read(dump / "skin.json")
    assert head["names"] == ref["names"]
    poses = np.fromfile(dump / "skin.bin", "<f4").reshape(-1, 32, 4, 3)
    source = np.memmap(player / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)
    rig = rig_at(base)
    ix = [ref["names"].index(n) for n in rig.names[1:]]
    checks = {}
    for k, j in meta["takes"].items():
        a, n = ref["clips"][j["key"]]
        b, z = head["clips"][k]
        assert n == z == j["keys"] * 4 - 3
        s, t = source[a : a + n], poses[b : b + n]
        delta = 1000 * norm(apply(s, ix, rig.P[1:] @ C.T) - apply(t, ix, rig.P[1:] @ C.T))
        angular = angle(s[:, ix, :3], t[:, ix, :3])
        checks[k] = dict(ticks=n, mm=float(delta.max()), deg=float(angular.max()))
        print(k, checks[k], flush=True)
        assert delta.max() < 0.05 and angular.max() < 0.01
    write(base / "trials/transfer.json", dict(glb=meta["glb"], tests=checks, log=dump.name))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "export":
        export(root, *sys.argv[3:5])
    elif sys.argv[2] == "verify":
        verify(root, Path(sys.argv[3]))
    else:
        target = "Capture"
        if sys.argv[2] == "assembled":
            sys.argv.pop(2)
            target = "Assembly"
        engine.stage = lambda base, _: base / target
        engine.main()
