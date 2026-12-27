"""Pass-specific adapters for true finger poses and separate asset sockets."""

import numpy as np
from base import HERE, read, require, side
from equipment.grasp import Handle, Palm


def profile(tool):
    if tool.startswith("E31"):
        from sizes import SIZES

        radius, length, *_ = SIZES[tool]
        samples = [
            [-105, 23, 19],
            [-79, 23, 19],
            [-64, 20.5, 17.4],
            [-57, 18.75, 15.4],
            [55, 18.75, 15.4],
            [60, 20.4, 17.4],
            [105, 20.4, 17.4],
        ]
        return Handle([[t * length, x * radius, y * radius] for t, x, y in samples])
    if tool == "E11":
        return Handle(
            [[-100, 16.75, 15.8], [100, 16.75, 15.8]],
            aim=(-0.86, -0.53, 0),
            offset=-0.035,
            board=80,
        )
    if tool == "E02":
        return Handle(
            [[-90, 24, 20], [-60, 20, 16], [-50, 18.6, 15.6], [50, 18.6, 15.6], [69, 22, 18]],
            offset=0.106,
        )
    raise ValueError(tool)


def grips(b, size="E31"):
    calibration = read(HERE / "grips.json")
    require(calibration["rigs"][b.name] == b.g.sha, "grip must be calibrated for the selected rig")
    out = {}
    for s, code in [(-1, "E31"), (1, "E11")]:
        p = Palm(b, side(s))
        tool = size if code == "E31" else code
        h = profile(tool)
        name = b.name + "_" + tool
        choice = calibration["fits"][name]
        q = np.array(choice["params"])
        for index, value in calibration["adjustments"].get(name, {}).items():
            q[int(index)] += value
        gap, joints, tools = p.distances(q, h)
        anchor = p.matrix(q, h)
        anchor[:3, 3] -= choice["slide"] * anchor[:3, 2]
        out[code] = {
            "side": p.side,
            "tool": tool,
            "axis_mm": anchor.tolist(),
            "params": q.tolist(),
            "slide": choice["slide"],
            "sections": h.stations,
            "proxy_gap_mm": [float(gap[i].min()) for i in p.probes],
            "joints_mm": joints.tolist(),
        }
    return out


def apply_grips(package, b, solved):
    (take,) = [a for a in package.doc["animations"] if a["name"] == "Watch"]
    for row in solved.values():
        p = Palm(b, row["side"])
        q = p.local_rotations(np.array(row["params"]))
        found = set()
        for channel in take["channels"]:
            key = package.doc["nodes"][channel["target"]["node"]]["name"]
            if key not in q or channel["target"]["path"] != "rotation":
                continue
            sampler = take["samplers"][channel["sampler"]]
            length = len(package.rig.arr(sampler["input"]))
            sampler["output"] = package.acc(np.tile(q[key], (length, 1)))
            found.add(key)
        require(found == q.keys(), "missing finger channels")


def hand_study(package, b, solved):
    """Separate bench clip for observing closure and release. A fixture carries the unloaded tool."""
    from copy import copy, deepcopy

    from equipment.common import require

    g = package.rig
    times = np.arange(121) / 60
    reach = np.clip((1 - np.abs(times - 1)) / 0.78, 0, 1)
    old = g.clips["Watch"]
    take = deepcopy(old)
    take["name"] = "Grasp"
    updates = {}
    shift = {}
    for code, row in solved.items():
        p = Palm(b, row["side"])
        q = np.array(row["params"])
        handle = profile(row["tool"])
        controls = [p.engage(q, handle, t) for t in reach]
        shift[code] = np.array([p.axes[0] * (x[0] - q[0]) for x in controls])
        for x in controls:
            for name, r in p.local_rotations(x).items():
                updates.setdefault(name, []).append(r)
    tid = package.acc(times, bounds=True)
    for channel in take["channels"]:
        value = channel["target"]
        sampler = take["samplers"][channel["sampler"]]
        name = g.nodes[value["node"]]["name"]
        if value["path"] == "rotation" and name in updates:
            seq = np.array(updates[name])
            for i in range(1, len(seq)):
                if seq[i] @ seq[i - 1] < 0:
                    seq[i] *= -1
        else:
            samples = g.arr(sampler["input"])[:, 0]
            idx = np.argmin(abs(samples - 17 / 60))
            require(abs(samples[idx] - 17 / 60) < 0.0001, "missing pose key")
            seq = np.broadcast_to(
                g.arr(sampler["output"])[idx], (len(times), g.arr(sampler["output"]).shape[1])
            )
        sampler["input"] = tid
        sampler["output"] = package.acc(seq)
    package.doc["animations"].append(take)
    package.rig = copy(g)
    package.rig.b = bytes(package.data)
    package.rig.clips = {c["name"]: c for c in package.doc["animations"]}
    package.seating = shift
