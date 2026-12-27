"""A different action from the same fall. Blend while all pads are planted.
Keep an explicit cut of the existing acceleration separate from generated motion.
"""

from copy import deepcopy

from kinetic import act, aim, fade, geodesic, hinge, mix, smooth_bound, tr, unit
from morph import HERE, LEGS, np, read, require
from motion import Motion


def connect(m, clip, key, length):
    """Match the outgoing velocity. Rebuild children, including sliding sockets.
    Each pad remains at the fixed point shared with the outgoing action.
    """
    b = m.b
    a = b.book["clips"][clip]
    require(key < length < m.count and key >= 2, "outgoing blend")
    count = m.s["connect"]["ease"]
    require(count > length, "transition length")
    ids = np.maximum(0, np.arange(key - count + 1, key + 1))
    stable = {leg: next((z for x, z in a["contacts"][leg] if x == 0), -1) for leg in LEGS}
    require(min(stable.values()) >= key / 60, "outgoing clip no longer planted")
    sl = slice(-len(ids), None)
    require(
        min(m.t[sl]) >= max(z["times"][1] for z in m.s["support"]["steps"].values()), "incoming pads"
    )
    p, d = m.p[sl], m.q[sl]
    end, turn = b.sample(clip, ids)
    origin = np.r_[m.route[-1, 0], 0.0, m.route[-1, 1]]
    end[:, 1:] += origin
    f = fade(np.arange(len(ids)), count - 1 - length, count - 2)
    lead = p.copy()
    local = act(tr(d[:, b.par]), p - p[:, b.par])
    dest = act(tr(turn[:, b.par]), end - end[:, b.par])
    shift = mix(local, dest, f[:, None, None])
    d[:] = geodesic(d, turn, f[:, None])
    for j in range(1, len(b.names)):
        k = b.par[j]
        p[:, j] = p[:, k] + act(d[:, k], shift[:, j])
    # Smooth mass travel before re-projecting the fixed contacts. Incoming
    # and outgoing positions and velocities are boundary conditions.
    cm = b.center(p, d)
    for dim in [0, 1, 2]:
        y = cm[:, dim]
        room = np.full(len(y), 0.052 * b.height)
        room[:2] = room[-2:] = 0
        target = smooth_bound(y, y - room, y + room, 3.8)
        p[:, 1:, dim] += (target - y)[:, None]
    for leg in m.order:
        a, k, h, j = b.chain[leg]
        tip = mix(lead[:, j], end[:, j], f[:, None])
        ankle = tip - act(d[:, h], b.link[j])
        ray = p[:, h] - p[:, a]
        old = p[:, k] - p[:, a]
        axis = unit(ray)
        pole = unit(old - axis * np.sum(axis * old, axis=1)[:, None])
        pole = act(aim(ray, ankle - p[:, a]), pole)
        vertex, distal, debt = hinge(p[:, a], ankle, pole, *b.length[leg][:2])
        require(abs(debt).max() < 1.0e-6, "unreachable transition")
        d[:, a] = aim(old, vertex - p[:, a]) @ d[:, a]
        d[:, k] = aim(p[:, h] - p[:, k], distal - vertex) @ d[:, k]
        p[:, k] = vertex
        p[:, h] = distal
        p[:, j] = tip
    m.route[sl] = mix(m.route[sl], m.route[-1], f[:, None])
    require(
        np.max(abs(d[-2:] - turn[-2:])) < 0.00002 and np.max(abs(p[-2:] - end[-2:])) < 0.00001,
        "velocity seam",
    )
    return m


def spring(b, order=LEGS):
    score = read(HERE / "spring.json")
    outgoing = score["connect"]
    result = Motion(b, score, order).solve()
    return connect(result, outgoing["clip"], outgoing["key"], outgoing["blend"])


class Suffix:
    """Rebase a donor segment at a fixed key. All channels reference the
    original output bytes. The cut is only valid before horizontal travel.
    """

    def __init__(self, score):
        self.name = "launch"
        self.spec = score["connect"]
        self.state = score["to"]

    def append(self, b, doc, buf, book):
        from bake import seconds

        key = self.spec["key"]
        source = self.spec["clip"]
        a = deepcopy(b.g.clips[source])
        a["name"] = self.name
        meta = deepcopy(book["clips"][source])
        n = len(meta["root"]) - key
        require(np.max(abs(np.asarray(meta["root"][key][1:]))) < 1.0e-7 and n >= 2, "route at cut")
        time = (np.arange(n) / 60).astype("<f4")
        buf.extend(bytes(-len(buf) % 4))
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(buf), "byteLength": time.nbytes})
        buf.extend(time.tobytes())
        doc["buffers"][0]["byteLength"] = len(buf)
        clock = len(doc["accessors"])
        doc["accessors"].append(
            {
                "bufferView": len(doc["bufferViews"]) - 1,
                "componentType": 5126,
                "type": "SCALAR",
                "count": n,
                "min": [0.0],
                "max": [float(time[-1])],
            }
        )
        for sampler in a["samplers"]:
            ticks = b.g.array(sampler["input"])[:, 0]
            require(
                len(ticks) == n + key and np.max(abs(ticks - np.arange(n + key) / 60)) < 1.0e-6,
                "unbaked track",
            )
            sampler["input"] = clock
            idx = sampler["output"]
            access = deepcopy(doc["accessors"][idx])
            require(access["count"] == n + key and "sparse" not in access, "sample length")
            access["byteOffset"] = access.get("byteOffset", 0) + key * b.g.array(idx).strides[0]
            access["count"] = n
            for prop in ("min", "max"):
                access.pop(prop, None)
            sampler["output"] = len(doc["accessors"])
            doc["accessors"].append(access)
        doc["animations"].append(a)
        for series in [meta["root"], meta["fang"], meta["fangR"], meta["chin"], *meta["paws"].values()]:
            del series[:key]
            for i, row in enumerate(series):
                row[0] = seconds(i)

        def local(t):
            return seconds(max(0, round(t * 60) - key))

        meta["events"] = [
            {"t": local(x["t"]), "name": x["name"]} for x in meta["events"] if round(x["t"] * 60) >= key
        ]
        for leg, windows in meta["contacts"].items():
            meta["contacts"][leg] = [[local(a), local(c)] for a, c in windows if round(c * 60) >= key]
        meta["duration"] = seconds(n - 1)
        meta["states"][0] = self.state
        book["clips"][self.name] = meta
