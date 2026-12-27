"""Write a standalone GLB with the original Rig01 tracks, appended gear and portable PBR."""

import json
import struct
from collections import defaultdict
from copy import deepcopy

import numpy as np
from base import YUP, Glb, T, norm, points, ramp, require, side, unit
from cut import Panel, normals
from loadout import placements
from scipy.spatial.transform import Rotation
from surfaces import material


def gltf_frame(m):
    a = np.array(m, dtype=float)
    a[..., :3, :3] = YUP.T @ m[..., :3, :3] @ YUP
    a[..., :3, 3] = m[..., :3, 3] @ YUP * 0.001
    return a


def quaternion(m):
    q = Rotation.from_matrix(m[..., :3, :3]).as_quat()
    if q.ndim > 1:
        for i in range(1, len(q)):
            if np.dot(q[i - 1], q[i]) < 0:
                q[i] *= -1
    return q


class Package:
    def __init__(self, low=False, source=None):
        self.low = low
        self.wrist_relief = False
        self.tool_size = "E31"
        self.materials = {}
        self.textures = {}
        self.receipt = {}
        self.rig = source
        if source is not None:
            self.data = bytearray(source.b)
            self.doc = deepcopy(source.j)
            self.root = source.names["Fit"]
            self.bones = {
                source.nodes[n]["name"]: i for i, n in enumerate(self.doc["skins"][0]["joints"])
            }
        else:
            self.data = bytearray()
            self.doc = {
                "asset": {"version": "2.0"},
                "buffers": [{}],
                "accessors": [],
                "bufferViews": [],
                "scenes": [{"nodes": [0], "name": "Outfit"}],
                "scene": 0,
                "nodes": [{"name": "Pattern", "children": []}],
                "meshes": [],
                "materials": [],
                "textures": [],
                "images": [],
            }
            self.root = 0
        self.doc["asset"]["generator"] = "Equipment Workshop / Outfit01"
        self.doc["scenes"][0]["name"] = "Pass Watch"

    def block(self, raw):
        self.data.extend(b"\0" * (-len(self.data) % 4))
        index = len(self.doc["bufferViews"])
        self.doc["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(self.data), "byteLength": len(raw)}
        )
        self.data.extend(raw)
        return index

    def acc(self, arr, dtype="f", bounds=False):
        a = np.ascontiguousarray(arr, dtype={"f": "<f4", "i": "<u4", "b": "u1", "s": "<u2"}[dtype])
        if a.ndim == 1:
            a = a[:, None]
        assert a.ndim == 2 and len(a) and np.isfinite(a).all()
        entry = {
            "bufferView": self.block(a.tobytes()),
            "count": len(a),
            "componentType": {"f": 5126, "i": 5125, "b": 5121, "s": 5123}[dtype],
            "type": {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[a.shape[1]],
        }
        if bounds:
            entry.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        index = len(self.doc["accessors"])
        self.doc["accessors"].append(entry)
        return index

    def texture(self, key, data, mime="image/png"):
        if key not in self.textures:
            entry = {"name": key, "mimeType": mime, "bufferView": self.block(data)}
            slot = len(self.doc["images"])
            self.doc["images"].append(entry)
            self.textures[key] = len(self.doc["textures"])
            self.doc["textures"].append({"source": slot})
        return self.textures[key]

    def swatch(self, name):
        if name not in self.materials:
            self.materials[name] = len(self.doc["materials"])
            self.doc["materials"].append(material(self.doc, name, self.low, self.texture))
        return self.materials[name]

    def source_material(self, g, index):
        key = "src_" + g.sha + "_" + str(index)
        if key not in self.materials:
            rec = deepcopy(g.j["materials"][index])

            def maps(v):
                for name, val in v.items():
                    if name.endswith("Texture") and isinstance(val, dict):
                        tex = g.j["textures"][val["index"]]
                        image = g.j["images"][tex["source"]]
                        label = key[:12] + "_" + str(tex["source"])
                        val["index"] = self.texture(
                            label, g.block(image["bufferView"]), image["mimeType"]
                        )
                    elif isinstance(val, dict):
                        maps(val)

            maps(rec)
            self.materials[key] = len(self.doc["materials"])
            self.doc["materials"].append(rec)
        return self.materials[key]

    def skin(self, n, owner):
        js = np.zeros((n, 4), dtype=np.uint8)
        ws = np.zeros((n, 4), dtype=float)
        if isinstance(owner, str):
            js[:, 0] = self.bones[owner]
            ws[:, 0] = 1
        elif isinstance(owner, tuple):
            js[:], ws[:] = owner
        else:
            values = np.broadcast_arrays(*(list(owner.values()) + [np.ones(n)]))[:-1]
            weights = np.column_stack(values)
            ids = np.argsort(-weights, axis=1)[:, :4]
            js[:, : ids.shape[1]] = np.array([self.bones[k] for k in owner])[ids]
            ws[:, : ids.shape[1]] = np.take_along_axis(weights, ids, axis=1)
        require(np.min(ws) >= -1e-6 and np.max(abs(ws.sum(1) - 1)) < 0.001, "bad skin weights")
        return js, np.maximum(ws, 0) / ws.sum(1, keepdims=True)

    def geometry(self, name, groups):
        primitives = []
        manifest = []
        for mat, panels in groups.items():
            pos = []
            normal = []
            uv = []
            col = []
            faces = []
            joints = []
            weights = []
            start = 0
            tris = 0
            for obj, n in panels:
                p, f = obj.v, obj.f
                pos.append(p)
                n = normals(p, f) if n is None else n
                require(np.isfinite(n).all(), obj.name)
                bad = norm(n) < 0.1
                if bad.any():
                    n[bad] = [0.0, 0.0, 1.0]
                normal.append(n)
                uv.append(obj.uv)
                col.append(obj.col)
                faces.append(f + start)
                if self.rig:
                    js, ws = self.skin(len(p), obj.weights)
                    joints.append(js)
                    weights.append(ws)
                manifest.append(
                    {
                        "id": obj.name,
                        "material": mat,
                        "primitive": len(primitives),
                        "face": tris,
                        "count": len(f),
                    }
                )
                start += len(p)
                tris += len(f)
            p = np.concatenate(pos)
            n = np.concatenate(normal)
            attrs = {
                "POSITION": self.acc(p @ YUP * 0.001, bounds=True),
                "NORMAL": self.acc(n @ YUP),
                "TEXCOORD_0": self.acc(np.concatenate(uv)),
            }
            rgb = np.concatenate(col)
            if np.max(abs(rgb - 1)) > 0.0001:
                attrs["COLOR_0"] = self.acc(np.clip(rgb, 0, 1))
            if self.rig:
                attrs.update(
                    JOINTS_0=self.acc(np.concatenate(joints), "b"),
                    WEIGHTS_0=self.acc(np.concatenate(weights)),
                )
            ind = np.concatenate(faces).ravel()
            primitives.append(
                {
                    "attributes": attrs,
                    "indices": self.acc(ind, "s" if len(p) < 65536 else "i"),
                    "material": mat,
                }
            )
        node = {"name": name, "mesh": len(self.doc["meshes"])}
        if self.rig:
            node["skin"] = 0
        self.doc["meshes"].append({"name": name, "primitives": primitives})
        self.doc["nodes"][self.root]["children"].append(len(self.doc["nodes"]))
        self.doc["nodes"].append(node)
        self.receipt[name] = {"parts": manifest, "triangles": sum(q["count"] for q in manifest)}

    def assemble(self, book):
        for name, panels in book.items():
            groups = defaultdict(list)
            for i, obj in enumerate(panels):
                obj.name += f".{i:03d}"
                groups[self.swatch(obj.mat)].append((obj, None))
            self.geometry(name, groups)

    def asset(self, key, path, owner=None, placement=None, boot=False):
        g = Glb(path)
        root = g.pose()[0]
        groups = defaultdict(list)
        placement = np.eye(4) if placement is None else placement
        for i, node in enumerate(g.nodes):
            if "mesh" not in node:
                continue
            for prim in g.j["meshes"][node["mesh"]]["primitives"]:
                mat = self.source_material(g, prim["material"])
                a = {k: g.arr(j) for k, j in prim["attributes"].items()}
                tr = placement @ root[i]
                local = a["POSITION"] @ YUP.T * 1000
                normal = a["NORMAL"] @ YUP.T
                if key == "E31" and self.tool_size != "E31":
                    from sizes import variant

                    local = variant(local, self.tool_size)
                if key.startswith("E18") and self.wrist_relief:
                    # Roll the lower leather edge away from the flexing palm. Keep z>=62 rigid.
                    from equipment.rig import params

                    az, _, z = params(local)
                    delta = np.maximum(62 - z, 0) * 0.734 * ramp(az, -115, -76) * ramp(az, -12, -39)
                    local[:, 2] += delta
                    normal = normal.copy()
                    normal[:, 2] *= 1 + 2.5 * ramp(delta, 0, 4)
                v = points(tr, local)
                n = unit(normal @ tr[:3, :3].T)
                f = g.arr(prim["indices"]).reshape(-1, 3).astype(np.int32)
                if np.linalg.det(tr[:3, :3]) < 0:
                    f = f[:, ::-1]
                if boot:
                    skin = g.j["skins"][0]
                    ids = np.array([self.bones[g.nodes[j]["name"]] for j in skin["joints"]])
                    owner = (ids[a["JOINTS_0"]], a["WEIGHTS_0"])
                    require(np.allclose(root[i], np.eye(4), atol=0.002), "boot transform")
                uv = a.get("TEXCOORD_0", v[:, [0, 2]] / 180)
                col = a.get("COLOR_0", np.ones_like(v))[:, :3]
                groups[mat].append((Panel(node["name"], mat, v, f, uv, col, owner), n))
        self.geometry(key, groups)

    def cover(self, b, m):
        """Duplicate the exposed head and covered hands on the copy, leave the original intact."""
        orig = self.doc["meshes"][0]["primitives"][0]
        v = b.v
        f = b.f
        centers = v[f].mean(1)
        # Keep the neck inside the collar and all original facial features.
        head = (centers[:, 2] > m.h * 0.816) & (
            (abs(centers[:, 0]) < m.sh[0] * 0.78) | (centers[:, 2] > m.h * 0.876)
        )
        # Tuck the base shirt into the reinforced stand without opening the neck.
        neck = v.copy()
        delta = neck[:, :2] - np.array([0, b.spec["joints"]["neck"][1]])
        dist = norm(delta)
        radius = m.sh[0] * 0.39
        draw = ramp(neck[:, 2], m.h * 0.88, m.h * 0.846) * np.maximum(0, dist - radius)
        neck[:, :2] -= unit(delta) * draw[:, None]
        orig["attributes"]["POSITION"] = self.acc(neck @ YUP * 0.001, bounds=True)
        orig["indices"] = self.acc(f[head].ravel(), "i")
        self.receipt["Body"] = {"triangles": int(head.sum())}
        # Only the hand and the small visible strip of lower arm remain under the fitted gear.
        for s in (-1, 1):
            tag = side(s)
            wrist = m.w * [s, 1, 1]
            arm = unit((m.w - m.e) * [s, 1, 1])
            nodes = [
                i
                for name, i in b.g.names.items()
                if name.endswith(tag)
                and name.split(".")[0]
                not in ("Toe", "Shin", "Foot", "Thigh", "Clavicle", "UpperArm")
            ]
            owned = (np.isin(b.ids, nodes) * b.weights).sum(1)
            mask = (owned[f].mean(1) > 0.55) & ((centers - wrist) @ arm > -norm(m.w - m.e) * 0.84)
            ids, faces = np.unique(f[mask].ravel(), return_inverse=True)
            joints = self.rig.arr(orig["attributes"]["JOINTS_0"])[ids]
            from trim import trim

            p, faces, joints, ws = trim(
                v[ids],
                faces.reshape(-1, 3),
                joints,
                b.weights[ids],
                arm,
                wrist @ arm - 0.755 * norm(m.w - m.e),
            )
            uv = np.stack(((p - wrist) @ arm, (p - wrist) @ np.array([0, 1, 0])), axis=-1) / 115
            back = unit(np.array(b.spec["joints"]["knuckle" + tag]) - wrist)
            t = (p - wrist) @ back / norm(np.array(b.spec["joints"]["knuckle" + tag]) - wrist)
            line = np.abs(t - 0.34)
            col = np.ones_like(p) * (0.8 + 0.15 * ramp(line, 0.02, 0.22))[:, None]
            obj = Panel("Glove" + tag, "Umber", p, faces, uv, col, (joints, ws))
            self.geometry("EQ13" + tag, {self.swatch("Umber"): [(obj, None)]})
        self.doc["materials"][0]["pbrMetallicRoughness"]["metallicFactor"] = 0.12

    def shoulders(self, b, m):
        """Clear the hip, bracer and pack in non-support motions on the working copy only."""
        profile = {}
        g = self.rig
        # The source contains dense 60 Hz rotations. Offsets act in the torso frame.
        for clip in self.doc["animations"]:
            action = clip["name"]
            degrees = {"Walk": 9.2, "Bend": 6.2, "Block": 8.0, "Watch": 4.0, "Turn": 3.6}.get(
                action
            )
            if degrees is None:
                continue
            for sign in (-1, 1):
                name = "UpperArm" + side(sign)
                i = g.names[name]
                (ch,) = [
                    ch for ch in clip["channels"] if ch["target"] == {"node": i, "path": "rotation"}
                ]
                sampler = clip["samplers"][ch["sampler"]]
                times = g.arr(sampler["input"])[:, 0]
                world = g.pose(action, times)
                pose = world @ b.ibm
                front = unit(pose[:, g.names["Chest"], :3, 1])
                factor = degrees
                if action == "Watch" and sign == -1:
                    # Move the hammer away from the head with the whole arm, never slip it in the fingers.
                    front = unit(pose[:, g.names["Chest"], :3, 2])
                    factor = -23.0
                if action == "Block":
                    frames = times * 60
                    factor = degrees * (1 - ramp(frames, 5, 21) + ramp(frames, 50, 68))
                    if sign < 0:
                        factor += 3 * (1 - ramp(frames, 4, 14)) + 6.5 * ramp(frames, 41, 50) * (
                            1 - ramp(frames, 59, 68)
                        )
                angle = np.broadcast_to(-sign * np.deg2rad(factor), times.shape)
                delta = Rotation.from_rotvec(front * angle[:, None]).as_matrix()
                local = np.linalg.inv(world[:, g.parent[i], :3, :3]) @ delta @ world[:, i, :3, :3]
                mat = np.broadcast_to(np.eye(4), (len(times), 4, 4)).copy()
                mat[:, :3, :3] = local
                q = quaternion(gltf_frame(mat))
                sampler["output"] = self.acc(q)
                profile[action + "/" + name] = float(np.max(abs(np.degrees(angle))))
        # Read back the changed tracks for the weapon sockets. Never write into the donor GLB.
        from copy import copy

        posed = copy(g)
        posed.j = self.doc
        posed.b = bytes(self.data)
        posed.clips = {c["name"]: c for c in self.doc["animations"]}
        self.rig = posed
        return profile

    def anchors(self, b, m, solved):
        """Add two carry sockets and a secondary-motion bone without rewriting any source keys."""
        g = self.rig
        bind = placements(m)
        battle = {k: ("Hand" + d["side"], np.array(d["axis_mm"])) for k, d in solved.items()}
        rest = {"Mantle": T([0, m.back(m.waist) + 55, m.waist])}
        rest.update({code: bind[code][1] for code in battle})
        parent = g.names["Root"]
        rest["Keeper"] = T(bind["E21"][1][:3, 3] + [-174, 170, 0])
        names = {"E31": "MaulHook", "E11": "ShieldHook", "Mantle": "Mantle", "Keeper": "Keeper"}
        skin = self.doc["skins"][0]
        ibm = g.arr(skin["inverseBindMatrices"]).tolist()
        root = g.pose()[0, parent]
        for key, placement in rest.items():
            name = names[key]
            self.bones[name] = len(skin["joints"])
            idx = len(self.doc["nodes"])
            skin["joints"].append(idx)
            self.doc["nodes"][parent]["children"].append(idx)
            frame = gltf_frame(np.linalg.inv(root) @ placement)
            self.doc["nodes"].append(
                {
                    "name": name,
                    "translation": frame[:3, 3].tolist(),
                    "rotation": quaternion(frame).tolist(),
                }
            )
            ibm.append(np.linalg.inv(gltf_frame(placement)).T.reshape(-1).tolist())
        skin["inverseBindMatrices"] = self.acc(ibm)
        for clip in self.doc["animations"]:
            action = clip["name"]
            frames = np.arange(round(g.duration(action) * 60) + 1)
            time = frames / 60
            world = g.pose(action, time)
            state = world @ b.ibm
            inv = np.linalg.inv(world[:, parent])
            times = self.acc(time, bounds=True)
            for code, placement in rest.items():
                if code == "Keeper":
                    local_keeper = placement.copy()
                    if action in ("Watch", "Grasp"):
                        # Keeper loops fold back against the flank of the pack when empty.
                        local_keeper[:3, :3] = Rotation.from_euler(
                            "z", 58, degrees=True
                        ).as_matrix()
                    absolute = state[:, g.names["Chest"]] @ local_keeper
                elif code == "Mantle":
                    hip = state[:, g.names["Pelvis"]]
                    stern = world[:, g.names["Chest"], :3, 3] - world[:, g.names["Pelvis"], :3, 3]
                    vel = np.gradient(world[:, g.names["Pelvis"], :3, 3], axis=0) * 0.06
                    drive = np.einsum("ni,ni->n", vel, hip[:, :3, 1])
                    lean = np.clip(1 - unit(stern)[:, 2], 0, 1)
                    target = np.clip(3.0 - drive * 1.6 + lean * 18, 1, 27)
                    from scipy.ndimage import gaussian_filter1d

                    sway = gaussian_filter1d(target, 2, mode="nearest")
                    bend = Rotation.from_euler("x", sway[:, None], degrees=True).as_matrix()
                    absolute = hip @ placement
                    absolute[:, :3, :3] = absolute[:, :3, :3] @ bend
                else:
                    socket, at = (battle if action in ("Watch", "Grasp") else bind)[code]
                    absolute = state[:, g.names[socket]] @ at
                    if action == "Grasp":
                        absolute[:, :3, 3] += np.einsum(
                            "nij,nj->ni", state[:, g.names[socket], :3, :3], self.seating[code]
                        )
                local = gltf_frame(inv @ absolute)
                for path, values in (
                    ("translation", local[:, :3, 3]),
                    ("rotation", quaternion(local)),
                ):
                    idx = skin["joints"][self.bones[names[code]]]
                    clip["channels"].append(
                        {"sampler": len(clip["samplers"]), "target": {"node": idx, "path": path}}
                    )
                    clip["samplers"].append(
                        {"input": times, "output": self.acc(values), "interpolation": "LINEAR"}
                    )

    def write(self, path):
        self.data.extend(b"\0" * (-len(self.data) % 4))
        self.doc["buffers"][0]["byteLength"] = len(self.data)
        head = json.dumps(
            self.doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode()
        head += b" " * (-len(head) % 4)
        with path.open("xb") as file:
            file.write(
                struct.pack(
                    "<4sIII4s", b"glTF", 2, 28 + len(head) + len(self.data), len(head), b"JSON"
                )
            )
            file.write(head)
            file.write(struct.pack("<I4s", len(self.data), b"BIN\0"))
            file.write(self.data)
