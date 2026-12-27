"""Direct the M2 controls with a separate action score. +Y up, -Z forward."""

import numpy as np
from kinetic import (
    X,
    Y,
    Z,
    act,
    advect,
    aim,
    contact_pitch,
    fade,
    geodesic,
    hinge,
    mat,
    mix,
    norm,
    rv,
    smooth_bound,
    smooth_peak,
    three_link,
    tr,
    track,
    unit,
)
from morph import HERE, LEGS, PROFILE, Body, read, require
from scipy.ndimage import gaussian_filter1d


class Motion:
    def __init__(self, body, score, order=LEGS):
        self.b, self.s, self.order = body, score, order
        require(set(order) == set(LEGS) and len(order) == len(LEGS), "chain order")
        from scipy.interpolate import PchipInterpolator

        authored, clock = np.array(score["timing"], float).T
        require(
            authored[0] == clock[0] == 0
            and authored[-1] == score["duration"]
            and np.all(np.diff(authored) > 0)
            and np.all(np.diff(clock) > 0),
            "time map",
        )
        n = round(clock[-1] * 60 / score["rate"] * body.spec["tempo"])
        self.t = PchipInterpolator(clock, authored)(np.linspace(0, clock[-1], n + 1))
        self.t[[0, -1]] = authored[[0, -1]]
        self.count = len(self.t)
        self.enter = fade(self.t, *score["entry"])
        self.exit = fade(self.t, *score["exit"])
        self.root = body.id["Pelvis"]
        self.sampling = self.count / (1 + score["duration"])
        self.measure = {}
        self.free()

    def free(self):
        b, t, s, idx = self.b, self.t, self.s, self.b.id
        p = np.zeros((len(t), len(idx), 3))
        q = np.broadcast_to(np.eye(3), p.shape + (3,)).copy()
        hip, chest = track(t, s["bank"]).T
        u, v, bend = track(t, s["spine"]).T
        neck, head, look, turn, lead, jaw, ears = track(t, s["neck"]).T
        tail, wave, wag, delay = track(t, s["tail"]).T
        self.roll = np.stack([hip, chest], 1)

        # Interpolate endpoints in the rotating frame. Using quaternion shortest
        # paths between the two whole endpoint poses would erase the winding.
        def bind(name, frame, local, offset=None):
            j = idx[name]
            k = b.par[j]
            a, da = b.start
            z, dz = b.end
            start = tr(frame[0]) @ da[0, j]
            onset = next(
                (
                    fade(t, *window)
                    for part, window in s.get("onsets", {}).items()
                    if name.startswith(part)
                ),
                self.enter,
            )
            rotation = geodesic(start, local, onset)
            q[:, j] = geodesic(frame @ rotation, dz[0, j], self.exit)
            if j != self.root:
                initial = tr(da[0, k]) @ (a[0, j] - a[0, k])
                final = tr(dz[0, k]) @ (z[0, j] - z[0, k])
                link = b.link[j] if offset is None else offset
                rel = mix(mix(initial, link, self.enter[:, None]), final, self.exit[:, None])
                p[:, j] = p[:, k] + act(q[:, k], rel)

        for name, f in zip(("Pelvis", "Lumbar", "Ribs", "Chest"), (0.0, 0.35, 0.72, 1.0)):
            frame = Z(-mix(hip, chest, f))
            bind(name, frame, Y(bend * (f - 0.5)) @ X(mix(u, v, f)))
        bind("Neck", Z(-chest - lead * 0.5), Y(look) @ X(neck))
        bind("Head", Z(-chest - lead), Y(turn) @ X(head))
        bind("Jaw", q[:, idx["Head"]], X(-jaw))
        for side, sign in zip("LR", (-1, 1)):
            bind("Ear" + side, q[:, idx["Head"]], X(ears) @ Z(-sign * 0.27 * ears))
        for i in range(4):
            bind("Tail" + str(i), Z(-hip), Y(wag + delay * i / 3) @ X(tail + wave * i / 3))
        for leg in self.order:
            side = leg[1]
            sign = -1 if side == "L" else 1
            base = PROFILE["chains"][leg[0]]["base"]
            frame = q[:, idx[base]]
            line = track(t, s["limbs"][leg])
            swing, swivel, longitudinal, lift = line[:, 4:].T
            plane = Z(sign * swing) @ Y(swivel)
            names = [b.names[i] for i in b.chain[leg]]
            a = b.chain[leg][0]
            # The scapula rides on the trunk. Preserve its own rest length
            # while allowing a small translation of the upper arm in its frame.
            offset = (
                b.r[a]
                - b.r[idx[base]]
                + np.column_stack([np.zeros(len(t)), lift, -longitudinal]) * b.height
            )
            if "socket" in PROFILE["chains"][leg[0]]:
                socket = b.par[a]
                direction = offset - b.link[socket]
                orient = aim(b.link[a], direction)
                bind(b.names[socket], frame, orient)
                offset = act(tr(orient), direction)
            for j, name in enumerate(names):
                bind(name, frame, plane @ X(line[:, j]), offset if j == 0 else None)
        self.p, self.q = p, q

    def apply_pitch(self, angle):
        rot = X(angle)
        self.p[:, 1:] = act(rot[:, None], self.p[:, 1:])
        self.q[:, 1:] = rot[:, None] @ self.q[:, 1:]

    def move(self, delta):
        self.p[:, 1:] += delta[:, None, :]

    def solve(self):
        spec = self.s["support"]
        b, t = self.b, self.t
        v = b.mesh(self.p, self.q)
        front = np.isin(b.parts, ["Chest", "Ribs", "Arm"])
        rear = np.isin(b.parts, ["Pelvis", "Lumbar", "Thigh"])
        tilt, residual = contact_pitch(v, front, rear, steps=16, bound=b.spec.get("tangent_limit", 25))
        self.measure["tangent_residual"] = residual
        lift, steer = track(t, spec["rise"]).T
        tilt = mix(
            gaussian_filter1d(tilt, 0.56 * self.sampling) * fade(t, *spec["settle"]),
            steer,
            fade(t, *spec["steer"]),
        )
        tilt *= 1 - self.exit
        self.apply_pitch(tilt)
        self.measure["pitch"] = tilt
        used = front | rear
        v = b.mesh(self.p, self.q, np.flatnonzero(used))
        y = smooth_peak(-v[:, :, 1].min(1), 1.2, 0.0014 * b.height)
        dp = advect(v, 0.004 * b.height, b.area[used])
        route = np.vstack([np.zeros(2), np.cumsum(dp, axis=0)])
        a = b.start[0][0, self.root]
        z = b.end[0][0, self.root]
        rolling = gaussian_filter1d(route, 1.65 * self.sampling, axis=0)
        rolling -= rolling[:1]
        world = rolling + a[[0, 2]]
        aim_pos = world[abs(t - spec["reference"]).argmin()] + track(t, spec["position"]) * b.height
        world = mix(world, aim_pos, fade(t, *spec["center"])[:, None])
        height = mix(y, lift * b.height, fade(t, *spec["lift"]))
        height = mix(height, z[1], self.exit)
        height[0] = a[1]
        self.move(np.stack([world[:, 0], height, world[:, 1]], 1))
        self.route = mix(world - a[[0, 2]], world - z[[0, 2]], fade(t, 0, spec["center"][0])[:, None])
        self.measure["debt"] = {}
        self.measure["edge"] = {}
        base = self.p.copy(), self.q.copy()

        def assemble():
            self.p, self.q = base[0].copy(), base[1].copy()
            for leg in self.order:
                self.place(leg)

        assemble()
        # Re-evaluate the *deformed* elbow and haunch after IK. Penalize rapid
        # changes in the estimated mass trajectory, subject to floor bounds.
        body = np.flatnonzero(~np.isin(b.parts, ["PawF", "PawH"]))
        first = min(k["times"][1] for k in spec["steps"].values())
        for iteration in range(2):
            cm = b.center(self.p, self.q)
            clearance = b.mesh(self.p, self.q, body)[:, :, 1].min(1)
            lower = cm[:, 1] - clearance - 0.00115
            upper = cm[:, 1] - clearance + b.spec.get("clearance_m", 0.0024)
            upper += fade(t, first - 3, first + 3) * 0.10
            for edge in spec["edges"].values():
                _, start, end, _ = edge["times"]
                upper += fade(t, start, start + 3) * fade(t, end + 2, end - 1) * 0.008
            lower = np.maximum(lower, cm[:, 1] - 0.02)
            upper = np.maximum(upper, lower)
            freeze = (t == 0) | (t > first + 9)
            lower[freeze] = upper[freeze] = cm[freeze, 1]
            y = smooth_bound(cm[:, 1], lower, upper, 3.8)
            base[0][:, 1:, 1] += (y - cm[:, 1])[:, None]
            if iteration == 0:
                for dim in [0, 2]:
                    smooth = gaussian_filter1d(cm[:, dim], 3.1)
                    ds = (
                        (smooth - cm[:, dim])
                        * fade(t, *spec["onset"])
                        * fade(t, *reversed(spec["travel_blend"]))
                    )
                    base[0][:, 1:, dim] += ds[:, None]
                    self.route[:, dim // 2] += ds
            assemble()
        return self

    def place(self, leg):
        b, t, p, q = self.b, self.t, self.p, self.q
        spec = self.s["support"]
        a, k, h, j = b.chain[leg]
        tip = p[:, j].copy()
        pad = q[:, j].copy()
        heel = q[:, h].copy()
        fixed = np.zeros_like(t)
        if leg in spec["edges"]:
            gesture = spec["edges"][leg]
            a0, a1, a2, a3 = gesture["times"]
            alpha = fade(t, a0, a1) * fade(t, a3, a2)
            fixed = alpha
            grip = Z(gesture["roll"]) @ X(gesture["pitch"])
            patch = np.flatnonzero(b.dominant == j)
            diff = act(grip, b.v[patch] - b.r[j])
            contact = np.argmin(diff[:, 1])
            self.measure["edge"][leg] = int(patch[contact])
            x, z = np.array(gesture["offset"]) * b.height
            aim_point = np.array([x, -diff[contact, 1], z])
            tip = mix(tip, aim_point, alpha[:, None])
            pad = geodesic(pad, grip, alpha)
        goal = spec["steps"][leg]
        alpha = fade(t, *goal["times"])
        endp, endq = b.end
        at = endp[0, j].copy()
        at[[0, 2]] += self.route[-1]
        tip = mix(tip, at, alpha[:, None])
        tip += (
            b.height * np.array(goal.get("swing", [0.0, 0.0, 0.0])) * (4 * alpha * (1 - alpha))[:, None]
        )
        tip[:, 1] += b.height * goal["arc"] * 4 * alpha * (1 - alpha)
        pad = geodesic(pad, endq[0, j], alpha)
        edge_weight = fixed.copy()
        fixed += alpha
        support = (b.dominant == j) & (b.g.geometry()[2].max(1) > 0.99999)
        cloud = b.v[support] - b.r[j]
        envelope = -(pad[:, 1, :] @ cloud.T).min(1)
        gap = tip[:, 1] - envelope
        budget = b.height * goal.get("clearance", 0.023) * (1 - fixed)
        # Keep a soft clearance in flight, with no displacement of a planted pad.
        tip[:, 1] += np.maximum(0, budget - gap)
        # Measure the current leg independently, and transport its flexion plane.
        old = p[:, k] - p[:, a]
        ray = p[:, j] - p[:, a]
        axis = unit(ray)
        pole = unit(old - axis * np.sum(axis * old, axis=1)[:, None])
        pole = act(aim(ray, tip - p[:, a]), pole)
        axis = unit(tip - p[:, a])
        tilt = track(t, goal["swivel"])[:, 0]
        pole = act(mat(axis * tilt[:, None]), pole)
        vertex1, distal1, reached, _debt = three_link(
            p[:, a], tip, pole, b.length[leg], track(t, goal["flex"])[:, 0]
        )
        base_heel = act(heel, b.link[j])
        new_heel = reached - distal1
        factor = fade(t, *(goal["times"][0] + np.array(spec["prepare_ik"]))) * (
            1 - fade(t, *spec["release_ik"])
        )
        heel = geodesic(heel, aim(base_heel, new_heel) @ heel, factor)
        limit = goal.get("toe_limit", 38)
        excess = np.maximum(0, 1 - limit / np.maximum(1.0e-6, norm(rv(tr(heel) @ pad))))
        share = np.maximum(edge_weight, fade(t, *goal.get("unroll", goal["times"])))
        atten = excess * fade(t, *spec["onset"])
        updated = geodesic(pad, heel, atten * (1 - share))
        heel = geodesic(heel, pad, atten * share)
        pad = updated
        floor = -(pad[:, 1, :] @ cloud.T).min(1)
        tip[:, 1] = np.maximum(tip[:, 1], floor + budget)
        ankle = tip - act(heel, b.link[j])
        ray = p[:, h] - p[:, a]
        axis = unit(ray)
        pole0 = unit(old - axis * np.sum(axis * old, axis=1)[:, None])
        pole0 = act(aim(ray, ankle - p[:, a]), pole0)
        pole = mix(pole0, vertex1 - p[:, a], factor[:, None])
        vertex, distal, debt0 = hinge(p[:, a], ankle, pole, *b.length[leg][:2])
        self.measure["debt"][leg] = debt0
        q[:, a] = aim(old, vertex - p[:, a]) @ q[:, a]
        q[:, k] = aim(p[:, h] - p[:, k], distal - vertex) @ q[:, k]
        follow = aim(act(pad, b.link[j]), act(heel, b.link[j])) @ pad
        heel = geodesic(heel, follow, factor * 0.63)
        q[:, h] = heel
        q[:, j] = pad
        p[:, k] = vertex
        p[:, h] = distal
        p[:, j] = distal + act(heel, b.link[j])


def inspect(m, frames=None):
    b = m.b
    v = b.mesh(m.p, m.q)
    mass = b.center(m.p, m.q)
    groups = [
        [n for n in group.split()]
        for group in ["Chest Ribs", "Pelvis Lumbar", "Head Jaw Ear Neck", "Tail0 Tail1 Tail2 Tail3"]
    ]
    groups = [np.isin(b.parts, group) for group in groups] + [
        np.isin(b.dominant, b.chain[l]) for l in LEGS
    ]
    low = np.stack([v[:, group, 1].min(1) for group in groups], axis=1)
    print(" t  hip thr  tilt    mass xyz     torso hip head tail  FL  FR  HL  HR   ground")
    for x in frames if frames is not None else range(0, len(m.t), 3):
        i = abs(m.t - x).argmin()
        print(
            f"{x:3d} {m.roll[i, 0]:3.0f} {m.roll[i, 1]:3.0f} {m.measure['pitch'][i]:5.1f}",
            *(f"{v:4.0f}" for v in np.r_[mass[i], low[i]] * 1000),
            b.names[b.dominant[v[i, :, 1].argmin()]],
        )
    return low


if __name__ == "__main__":
    m = Motion(Body(), read(HERE / "over.json"))
    m.solve()
    inspect(m, range(0, 94, 3))
