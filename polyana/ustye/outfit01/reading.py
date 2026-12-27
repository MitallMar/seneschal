"""Independent reader of assembled multi-material Rig01 actors, not a reconstruction from recipes."""

import numpy as np
from base import YUP, Glb, points, require


class Surface:
    def __init__(self, g, node):
        self.name = node["name"]
        vs = []
        fs = []
        owners = []
        weights = []
        joints = np.array(g.j["skins"][node["skin"]]["joints"], dtype=int)
        start = 0
        self.spans = []
        for p in g.j["meshes"][node["mesh"]]["primitives"]:
            a = p["attributes"]
            v = g.arr(a["POSITION"]) @ YUP.T * 1000
            f = g.arr(p["indices"]).reshape(-1, 3).astype(np.int32)
            js = joints[g.arr(a["JOINTS_0"])]
            ws = g.arr(a["WEIGHTS_0"]).astype(float)
            require(
                (f >= 0).all()
                and (f < len(v)).all()
                and np.isfinite(v).all()
                and (ws >= 0).all()
                and np.allclose(ws.sum(1), 1.0, atol=0.00001),
                node["name"],
            )
            self.spans.append([start, len(v), len(f)])
            vs.append(v)
            fs.append(f + start)
            start += len(v)
            owners.append(js)
            weights.append(ws)
        self.v = np.vstack(vs)
        self.f = np.vstack(fs)
        js = np.vstack(owners)
        ws = np.vstack(weights)
        self.groups = []
        for i in np.unique(js[ws > 0]):
            r, k = np.where((js == i) & (ws > 0))
            self.groups.append((i, r, ws[r, k, None]))

    def pose(self, skin):
        if len(self.groups) == 1:
            return points(skin[self.groups[0][0]], self.v)
        out = np.zeros_like(self.v)
        for i, ids, w in self.groups:
            out[ids] += points(skin[i], self.v[ids]) * w
        return out

    def triangles(self, skin):
        return self.pose(skin)[self.f]


class Actor:
    def __init__(self, path):
        self.g = g = Glb(path)
        self.items = {n["name"]: Surface(g, n) for n in g.nodes if "mesh" in n}
        _, _, _, _, self.ibm = g.skin()

    def frames(self, clip, rate=2, times=None):
        if clip == "Rest":
            yield 0.0, self.g.pose()[0] @ self.ibm
            return
        if times is None:
            times = np.arange(round(self.g.duration(clip) * 60) * rate + 1) / rate
        world = self.g.pose(clip, np.array(times) / 60)
        yield from zip(times, world @ self.ibm)

    def mesh_stats(self):
        results = {}
        for name, obj in self.items.items():
            tri = obj.v[obj.f]
            a = np.linalg.norm(np.cross(tri[:, 0] - tri[:, 1], tri[:, 2] - tri[:, 1]), axis=1)
            results[name] = {
                "verts": len(obj.v),
                "faces": len(obj.f),
                "degenerate": int((a < 1e-6).sum()),
                "used_bones": len(obj.groups),
            }
        return results
