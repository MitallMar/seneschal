"""A narrow cross-family check of geometry, not of style, targeting or limb topology."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tracks import GLB, LOCKS, angle, norm, np, require, sources

LOCK = {
    "DI-0001@v11": {"glb": LOCKS["catalog"]["DI-0001@v11"]["glb"]},
    "DI-0004@slate01": {"glb": "7c82d1c3e4a2cf302f21e5a9b1f680013cb3634c5e1a14a17aeee2f02c652bf9"},
    "DI-0005@ford01": {"glb": "758de32493567d822fd4fe0c0ebb9e36d63581751b398573da4c5bc11e39b61b"},
    "DI-0008@forge01": {"glb": "0e12f8b1b28e1e1af9f877543cd7a2cca717784741fc18e99c01f49fbdbaa981"},
    "DI-0009@forge01": {"glb": "da7e0ffdf26267bd797aedb954366ce1afb703f5644a0dda14faaaed59905f20"},
}
PAIRS = [
    ("run", ("ArmR", "RadiusR", "CarpusR")),
    ("F01_Sidestep", ("merus.R1", "propus.R1", "tip.R1")),
    ("F03_Sidestep", ("merus.R1", "propus.R1", "tip.R1")),
    ("Walk", ("upper.R1", "lower.R1", "foot.R1")),
    ("Walk", ("upper.R1", "lower.R1", "foot.R1")),
]


def boundary():
    locks = sources(LOCK)
    result = {}
    hound = None
    for name, (c, chain) in zip(LOCK, PAIRS, strict=True):
        g = GLB(locks[name + "/glb"])
        ids = [g.names.index(x) for x in chain]
        require([g.parent[j] for j in ids[1:]] == ids[:-1], "chain")
        t = np.unique(np.concatenate([g.array(s["input"]).reshape(-1) for s in g.clips[c]["samplers"]]))
        rest = g.forward()[0, :, :, 3][ids, :3]
        a, b = norm(np.diff(rest, axis=0))
        points = g.forward(c, t)[..., :3, 3][:, ids]
        v = np.diff(points, axis=1)
        actual = angle(v[:, 0], v[:, 1])
        d = norm(points[:, 2] - points[:, 0])

        def invert(lengths, distance):
            x, y = lengths
            co = (distance**2 - x * x - y * y) / (2 * x * y)
            return np.degrees(np.arccos(np.clip(co, -1.0, 1.0))), (co < -1) | (co > 1)

        estimate, outside = invert((a, b), d)
        if hound is None:
            hound = (a, b)
        reused, wrong = invert(hound, d)
        scaled = np.array(hound) * ((a + b) / sum(hound))
        normalized, impossible = invert(scaled, d)
        require(not impossible.any(), "rescaled two-link control")
        require(not outside.any() and abs(estimate - actual).max() < 0.01, "two-link inverse " + name)
        result[name] = {
            "joints": len(g.names),
            "clip": c,
            "markers": chain,
            "recorded_keys": len(t),
            "lengths_mm": [float(a * 1000), float(b * 1000)],
            "flex_deg": [float(actual.min()), float(actual.max())],
            "error_deg": float(abs(estimate - actual).max()),
            "outside_hound_lengths": int(wrong.sum()),
            "literal_error_deg": float(abs(reused - actual).max()) if not wrong.any() else None,
            "scaled_error_deg": float(abs(normalized - actual).max()),
        }
    return result


if __name__ == "__main__":
    for key, value in boundary().items():
        print(key, value)
