"""Early geometric checks and pixel scale. No claims about forces, visibility or readability."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import Archive, check, norm, np
from episodes import samples


def reach(p, lengths):
    a, b = lengths[:2]
    axis = p[:, 2] - p[:, 0]
    distance = norm(axis)
    lower = distance - abs(a-b)
    upper = a+b - distance
    check((lower >= 0).all() and (upper >= 0).all(), "Unreachable wrist")
    check((distance > 1e-8).all(), "Undefined reach axis")
    axis /= distance[:, None]
    arm = p[:, 1] - p[:, 0]
    offset = arm - axis * (axis * arm).sum(axis=1)[:, None]
    radius = norm(offset)
    check((radius > 1e-8).all(), "Undefined elbow direction")
    pole = offset / radius[:, None]
    step = np.degrees(np.arccos(np.clip((pole[1:]*pole[:-1]).sum(axis=1), -1, 1)))
    error = np.abs(norm(np.diff(p, axis=1)) - lengths).max(axis=1)
    return dict(near_mm=lower*1000, far_mm=upper*1000, elbow_mm=radius*1000,
                pole_step_deg=np.r_[0., step], length_error_mm=error*1000)


def project(delta, heading, span):
    # studio.gd, fixed orthographic camera. Input is in world coordinates of Godot.
    phi = np.radians({16: 49, 32: 54}[span])
    a = np.radians(heading)
    right = np.array([np.cos(a), 0, -np.sin(a)])
    up = np.array([-np.sin(a)*np.sin(phi), np.cos(phi), -np.cos(a)*np.sin(phi)])
    return norm(delta @ np.stack([right, up], axis=1)) * (1080/span)


def inspect(data):
    lengths = norm(np.diff([data.rest[k] for k in ("shoulder","elbow","wrist","fball","ftoe")], axis=0))
    now = samples(data)
    extremes, pixels = {}, {}
    for (name, s), r in now.items():
        stats = reach(r["points"], lengths)
        for key, values in stats.items():
            high = key in ("pole_step_deg", "length_error_mm")
            k = int(values.argmax() if high else values.argmin())
            if key not in extremes or (values[k] > extremes[key][0] if high else values[k] < extremes[key][0]):
                extremes[key] = [float(values[k]), name, s, k/4]
        if name not in data.jumps:
            continue
        p = r["points"]
        before = data.chain(name, s, True)[0]
        delta = p - before
        keys = np.asarray(data.book["clips"][name]["root"]).T
        yaw = np.interp(np.arange(len(p))/240., keys[0], keys[3])[:, None]
        x, y, z = delta.transpose(2, 0, 1)
        world = np.stack([x*np.cos(yaw)-y*np.sin(yaw), z, -x*np.sin(yaw)-y*np.cos(yaw)], axis=2)
        # Compare with authoring audit, including the last digit.
        ref = data.survey[name][s]["transfer"]["delta_mm"]
        check(np.max(np.abs(norm(world).max(axis=0)*1000 - ref)) < .0001, "Displacement mismatch")
        for span in (16, 32):
            for heading in (0, 90, 180, 270):
                lengths_px = project(world, heading, span)
                for j, key in ((1,"elbow"), (2,"wrist"), (4,"tip")):
                    k = int(lengths_px[:, j].argmax())
                    measures = pixels.setdefault(span, {})
                    if key not in measures or lengths_px[k, j] > measures[key][0]:
                        measures[key] = [float(lengths_px[k, j]), name, s, k/4, heading]
    return dict(lengths_mm=(1000*lengths).tolist(), extremes=extremes, jump_screen_px=pixels)


if __name__ == "__main__":
    print(json.dumps(inspect(Archive(Path(sys.argv[1]))), allow_nan=False))
