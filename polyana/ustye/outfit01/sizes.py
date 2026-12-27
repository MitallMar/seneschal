"""Workshop fit samples, in mm. Never change a catalogued source or a game stat."""

import numpy as np
from equipment.common import require

# radial size of grip, length of grip, reach, head, head thickness.
SIZES = {
    "E31": (1.0, 1.0, 1.0, 1.0, 1.0),
    "E31B": (1.18, 1.17, 1.105, 1.16, 1.23),
    "E31C": (1.31, 1.29, 1.185, 1.30, 1.40),
}


def variant(v, code):
    v = np.asarray(v, dtype=float)
    if code == "E02long":
        p = v.copy()
        p[:, 2] += 20 * np.clip(v[:, 2] / 56, -1, 1)
        return p
    if code not in SIZES or code == "E31":
        return v
    grip, length, reach, head, depth = SIZES[code]
    a, b = 100.0, 290.0
    z = v[:, 2]
    u = np.clip((z - a) / (b - a), 0, 1)
    high = 429 * reach + (b - 429) * head
    require(high > a * length, "head runs into grip")
    h = np.where(
        z < a,
        z * length,
        np.where(z > b, 429 * reach + (z - 429) * head, a * length + u * (high - a * length)),
    )
    return np.column_stack(
        [v[:, 0] * (grip + u * (head - grip)), v[:, 1] * (grip + u * (depth - grip)), h]
    )


def rule(hand, width):
    """Proposed visual family coefficient, not adopted as a rule of gameplay."""
    return float(np.clip(0.4 * (hand / 99.2 - 1) + 0.6 * (width / 82.5 - 1), 0, 0.45))
