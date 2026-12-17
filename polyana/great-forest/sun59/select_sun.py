"""Filter for the four fixed camera movements, distances in cm."""

import math


def contact(row, sun, view):
    dist, x, y, top, radius, reach, pad = row
    (vx, vy, vz), _ = sun
    norm = math.hypot(vx, vy)
    vx /= norm
    vy /= norm
    # Fixed world-space wedge for each complete camera move. Allow
    # extra opening for camera pitch and 2 m for translation of the eye.
    ox, oy, left, right = view
    x -= ox
    y -= oy
    low, high = 0.0, reach
    for theta, sign in [(left - 27, 1), (right + 27, -1)]:
        a = math.radians(theta)
        nx, ny = -sign * math.sin(a), sign * math.cos(a)
        d = x * nx + y * ny + radius + pad + 200
        slope = nx * vx + ny * vy
        if slope > 1.0e-8:
            low = max(low, -d / slope)
        elif slope < -1.0e-8:
            high = min(high, -d / slope)
        elif d < 0:
            return False
    return high >= low


def visible(row, sun, mode):
    if mode == "Off":
        return False
    if mode == "Arc":
        return row[0] <= 7500 or visible(row, sun, "Grass")
    if mode == "A":
        return True
    if mode.startswith("S"):
        return row[0] <= 100 * float(mode[1:])
    if row[0] <= 4000:
        return True
    views = [(420, 1080, -125, -113), (119, 839, -49.23, -35.22), (250, 1150, 70, 90)]
    if mode == "Grass":
        views = views[1:2]
    elif mode == "Camp":
        views = views[:1]
    elif mode == "Bank":
        views = views[2:]
    else:
        assert mode == "Views"
    return any(contact(row, sun, view) for view in views)
