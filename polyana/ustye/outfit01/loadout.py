"""Sling, cloak and carry sockets. No resizing of storage or hand tools."""

import numpy as np
from base import T, norm, ramp, side, trunk, unit
from cut import X, Y, Z, around
from scipy.interpolate import CubicSpline
from tailor import loops, uvgrid


def pack_anchor(m):
    return np.array([0.0, max(m.back(0.76 * m.h), m.back(0.795 * m.h)) + 53, 0.716 * m.h])


def placements(m):
    """Object-to-rest in mm. Hand sockets are solved separately from the travel rig."""
    pack = pack_anchor(m)
    y = pack[1]
    a = -1.82
    # EQ34 local +Y faces out. Keep the centreline of its two loops on the belt.
    normal = around(a)
    bag_axes = [[-np.cos(a), -np.sin(a), 0], normal, Z]
    pos = m.torso(a, m.waist, 23)
    pos[2] -= 36
    return {
        "E21": ("Chest", T(pack)),
        "EQ34": ("Pelvis", T(pos, bag_axes)),
        "E11": ("Chest", T([0, y + 236, pack[2] + 38], [-X, -Y, Z])),
        "E31": ("Chest", T(pack + [-295, 170, -300], [Y, -X, Z])),
    }


def held(body):
    result = {}
    rest = body.g.pose()[0]
    for code, s in (("E11", 1), ("E31", -1)):

        def head(name):
            return rest[body.g.names[name + side(s)], :3, 3]

        z = unit(head("Index1") - head("Pinky1"))
        up = unit(head("Hand") - head("Middle1"))
        if code == "E11":
            # Broad face toward the opponent, clear of the hand.
            away = unit(0.53 * X - 0.85 * up)
            x = unit(np.cross(-away, z))
        else:
            x = unit(up - z * (z @ up))
        y = np.cross(z, x)
        origin = head("Grip") + 0.012 * body.spec["height_mm"] * unit(
            head("Middle1") - head("Hand")
        )
        result[code] = ("Hand" + side(s), T(origin, [x, y, z]))
    return result


def harness(c, m):
    pack = pack_anchor(m)
    h = m.h
    c.start("Harness", "Chest")
    # Anchor endpoints are the stitching centres supplied by E21.
    for s in (-1, 1):
        a = 0.82 * s
        through = m.torso(a, 0.734 * h, 61)
        down = m.torso(1.48 * s, 0.661 * h, 41)
        anchors = np.array(
            [
                pack + [s * 84, 3, 136],
                [s * m.sh[0] * 0.57, m.back(h * 0.775) + 40, h * 0.805],
                [s * m.sh[0] * 0.728, 120, h * 0.843],
                [s * m.sh[0] * 0.735, 20, h * 0.849],
                [s * m.sh[0] * 0.715, -75, h * 0.81],
                [s * m.sh[0] * 0.73, -132, h * 0.783],
                through,
                m.torso(1 * s, 0.692 * h, 47),
                down,
                m.torso(s * 2.15, 0.665 * h, 46),
                pack + [s * 143, -10, -110],
                pack + [s * 116, 3, -125],
            ]
        )
        t = np.r_[0, np.cumsum(norm(np.diff(anchors, axis=0)))]
        dist = np.linspace(0, t[-1], c.n(56, 24))
        spine = CubicSpline(t, anchors)(dist)
        direction = unit(np.gradient(spine, axis=0))
        roll = ramp(dist, t[6], t[8]) * (1 - ramp(dist, t[9], t[11]))
        hint = X[None, :] * (1 - roll[:, None]) + Z[None, :] * (roll[:, None] * s)
        w = unit(hint - direction * (direction * hint).sum(1)[:, None])
        width = np.interp(dist, t, [22.5, 23, 24, 24, 24, 24, 24, 22, 19, 19, 19, 19])
        grid = (
            spine[:, None, :]
            + w[:, None, :] * width[:, None, None] * np.array([-1, 1])[None, :, None]
        )
        c.band("Strap", "Russet", grid, 5, uv=uvgrid([0, 0.27], dist[:, None] / 180), flip=True)
        for k in (-1, 1):
            c.tube("Strap welt", "Umber", spine + w * (width * k)[:, None], 3)
            if not c.low:
                c.tube("Saddle stitch", "Buff", spine + w * (width * k * 0.76)[:, None], 1.05, 5)
        i = np.abs(dist - t[6]).argmin()
        frame = np.array([w[i], unit(np.cross(-direction[i], w[i])), -direction[i]])
        if np.linalg.det(frame) < 0:
            frame[1] *= -1
        c.insignia("Harness buckle", T(spine[i], frame), 1.0, True)
        for k in (-1, 1):
            c.stud("Strap rivet", "Gold", spine[i] + direction[i] * k * 37, -frame[1], 5)
    # The back pad occupies the gap between the draped cloth and the pack at the waist.
    c.bar("Pack bolster", "Umber", pack + [0, -22, -76], np.eye(3), [242, 66, 169], bevel=14)
    # Holder for the hammer. Two keeper loops on the outside of the knapsack.
    c.start("HarnessKeeper", "Keeper")
    for z in (-124, 43):
        a = loops(c.n(20, 10))
        center = pack + [-295, 170, z]
        p = center + around(a) * 28
        c.band("Hammer keeper", "Umber", np.stack([p - Z * 12, p + Z * 12]), 5)
        c.bar("Keeper anchor", "Russet", center + X * 64, np.eye(3), [128, 16, 24])
        c.stud("Keeper rivet", "Gold", center - X * 28, -X, 5)
    c.start("Harness", "Chest")
    for s in (-1, 1):
        center = pack + [s * 72, 211, 17]
        c.bar("Shield sling", "Umber", center, np.eye(3), [27, 73, 234])
        # Two transverse retaining bridles capture the central grip on the way up.
        c.bar("Grip loop", "Russet", pack + [0, 249, 38 + s * 56], np.eye(3), [165, 12, 25])
        for off in (-1, 1):
            c.stud("Grip ferrule", "Bronze", pack + [off * 71, 255, 38 + s * 56], Y, 6)
        c.tube(
            "Sling clasp",
            "Bronze",
            np.array([center + [0, -22, -84], center + [0, 32, -84], center + [0, 32, 14]]),
            5,
        )


def mantle(c, m):
    h = m.h

    def ownership(v):
        w = trunk(v, h)
        a = ramp(v[:, 2], h * 0.568, h * 0.35)
        return {**{k: x * (1 - a) for k, x in w.items()}, "Mantle": a}

    c.start("EQ18", ownership)

    # Vent at the shoulder, asymmetrical long point on the wearer's left.
    def back(u, t, d=0):
        u, t = np.broadcast_arrays(u, t)
        hem = h * (0.34 - 0.054 * u + 0.008 * np.cos(u * 11) + 0.004 * np.cos(u * 19 + 0.7))
        z = h * 0.833 * (1 - t) + hem * t
        width = m.sh[0] * (0.89 + 0.11 * np.sin(t * np.pi) + 0.39 * t)
        x = u * width
        gather = (
            np.cos(u * 17 + t * 1.6) + 0.46 * np.cos(u * 27 - t * 2.3) + 0.25 * np.sin(u * 43 + t)
        )
        out = (12 + t * 21) * gather
        close = m.back(np.maximum(z, 0.515 * h)) + 37
        backline = close + (32 + 94 * t) * ramp(t, 0.19, 0.68)
        y = backline - (0.65 - 0.47 * t) * width * 0.53 * u * u + out + d
        return np.stack((x, y, z), axis=-1)

    u = np.linspace(-1.0, 1.0, c.n(65, 31))
    t = np.linspace(0, 1, c.n(33, 16))[:, None]
    p = back(u, t)
    shade = (0.73 + 0.24 * np.cos(u * 17 + t * 1.6)) * (1 - 0.18 * ramp(t, 0.87, 1))
    c.band("Rain cloak", "Pine", p, c.n(4, 0), uv=uvgrid(2 * u, t * 4), shade=shade)
    for t0, th in ((1.0, 5), (0.954, 3.8), (0.94, 1.8)):
        c.tube("Cloak hem", "Sea" if t0 == 1.0 else "Ochre", back(u, t0, 3.0), th, 6)
    for s in (-1, 1):
        c.tube("Bound edge", "Sea", back(s, t[:, 0], 2.0), 5)
        line = back(s * 0.95, t[:, 0], 4.0)
        c.tube("Selvedge", "Ochre", line, 2.4)
    if not c.low:
        for i in range(-9, 10):
            a = i / 10
            q = np.linspace(-1, 1, 7)
            c.tube("Chevron", "Ochre", back(a + q * 0.044, 0.978 - 0.014 * np.abs(q), 4), 1.9, 5)
    # Rolled hood with layered concentric folds. A low opening on the chest.
    c.start("EQ18_yoke", "Chest")
    a = loops(c.n(72, 36))
    t = np.linspace(0, 1, c.n(15, 8))[:, None]

    def yoke(a, t):
        u, t = np.broadcast_arrays(a, t)
        front = ramp(np.cos(a), 0.3, 1)
        rear = ramp(-np.cos(a), 0.4, 1)
        r = (1 - t) * m.sh[0] * 1.17 + t * m.sh[0] * 0.54 + 6 * np.sin(t * 21 + u * 3)
        dep = (1 - t) * (m.cut(0.777 * h)[1] + 85) + t * m.sh[0] * 0.58
        z = (
            h * (0.821 + t * 0.059 - 0.046 * front - 0.022 * rear * (1 - t) - 0.032 * t * rear)
            + 16 * np.sin(np.pi * t)
            + 4 * np.sin(t * 23 + u * 3)
        )
        return np.stack([r * np.sin(u), 25 - dep * np.cos(u), z], axis=-1)

    p = yoke(a, t)
    c.band(
        "Mantlet",
        "Pine",
        p,
        c.n(5, 0),
        uv=uvgrid(a * 1.2, t * 1.1),
        shade=0.75 + 0.19 * np.sin(t * 24 + a * 3),
    )
    c.tube("Mantlet trim", "Ochre", p[0], 4)
    c.tube("Upper welt", "Sea", p[-1], 8)
    for k in (0.21, 0.45, 0.72):
        c.tube("Hood fold", "Pine", yoke(a, k), 5)
    # A folded hood pocket below the nape, visible with the pack off.
    a = np.linspace(-1, 1, c.n(29, 15))
    t = np.linspace(0, 1, c.n(13, 6))[:, None]
    p = np.stack(
        np.broadcast_arrays(
            a * m.sh[0] * (0.65 - 0.15 * t),
            m.back(0.79 * h)
            + 33
            + 37 * np.sin(t * np.pi)
            - 61 * a * a
            + 9 * np.cos(a * 12 + t * 3),
            h * (0.846 - 0.072 * t + 0.029 * a * a * t),
        ),
        axis=-1,
    )
    c.band("Hood", "Sea", p, 4, uv=uvgrid(a * 1.4, t), shade=0.81 + 0.16 * np.cos(a * 12 + t * 3))
    c.tube("Hood cord", "Pine", p[-1], 6)
    loc = yoke(0.0, 0.0)
    c.stud("Fastening", "Bronze", loc, -Y, 31, 9, 16)
    c.stud("Cloak clasp", "Blue", loc - Y * 7, -Y, 24, 8, 16)
    c.stud("Stud", "Gold", loc - Y * 14, -Y, 13, 9, 12)
