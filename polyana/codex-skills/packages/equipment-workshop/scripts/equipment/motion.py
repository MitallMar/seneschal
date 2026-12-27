"""Inventory rig anchors and motion without building a wearable."""

import numpy as np

from .common import require
from .glb import Glb

CHAINS = {
    "lower": (("Thigh", "hip"), ("Shin", "knee"), ("Foot", "heel"), ("Toe", "ball")),
    "arm": (("UpperArm", "shoulder"), ("Forearm", "elbow"), ("Hand", "wrist")),
}


def describe(catalog, body, region):
    ref, bind = catalog.rig(body)
    g = Glb(catalog.file(ref, "glb"))
    chain = CHAINS[region]
    rests = g.pose()[0]
    clips = {k: round(g.duration(k) * 60) + 1 for k in g.clips}
    require(len(clips) == 6 and sum(clips.values()) == 622, "unexpected Rig01 motion set")
    summary = {
        "body": ref,
        "unit": "mm",
        "axes": bind["axes"],
        "fps": 60,
        "clips": clips,
        "inputs": dict(catalog.inputs),
        "sides": {},
    }
    for side in (".R", ".L"):
        joints = {joint: bind["joints"][joint + side] for _, joint in chain}
        ids = [g.names[bone + side] for bone, joint in chain]
        errors = [
            np.linalg.norm(rests[i, :3, 3] - joints[joint]) for i, (_, joint) in zip(ids, chain)
        ]
        require(max(errors) < 0.1, "joint and GLB rest differ: " + str(dict(zip(joints, errors))))
        lengths = np.linalg.norm(np.diff(list(joints.values()), axis=0), axis=1)
        require(np.all(lengths > 0), "zero-length segment")
        data = {
            "anchors": joints,
            "max_rest_error_mm": float(max(errors)),
            "lengths_mm": dict(zip(list(joints)[:-1], lengths.tolist())),
            "extrema": {},
        }
        for name, n in clips.items():
            pose = g.pose(name, np.arange(n) / 60)[..., :3, 3][:, ids]
            require(pose.shape == (n, len(chain), 3), "frame and joint axes differ")
            vectors = np.diff(pose, axis=1)
            norms = np.linalg.norm(vectors, axis=2, keepdims=True)
            require(np.all(norms > 0.1), "collapsed joint segment")
            directions = vectors / norms
            cosines = (directions[:, 1:] * directions[:, :-1]).sum(2)
            degrees = np.rad2deg(np.arccos(np.clip(cosines, -1, 1)))
            samples = {}
            for joint, values in zip(list(joints)[1:-1], degrees.T):
                require(np.isfinite(values).all(), "nonfinite motion")
                samples[joint] = {
                    label: {"frame": int(idx), "degrees": round(float(values[idx]), 3)}
                    for label, idx in (("min", values.argmin()), ("max", values.argmax()))
                }
            data["extrema"][name] = samples
        summary["sides"][side] = data
    return summary
