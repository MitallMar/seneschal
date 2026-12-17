import math
from collections import Counter


def xyz(v):
    return (v.x, v.y, v.z)


def record(r):
    t = r.get_editor_property("transform")
    q = t.rotation
    return (
        *xyz(q),
        q.w,
        *xyz(t.translation),
        *xyz(t.scale3d),
        r.get_editor_property("animation_index"),
    )


def records(c):
    return [record(r) for r in c.get_editor_property("instance_data")]


def tf(x):
    t = u.Transform()
    t.rotation = u.Quat(*x[:4])
    t.translation = u.Vector(*x[4:7])
    t.scale3d = u.Vector(*x[7:10])
    return t


def sunlight(world):
    (sun,) = g.get_all_actors_of_class(world, u.DirectionalLight)
    light = sun.light_component
    assert light.cast_shadows and light.intensity > 0 and light.is_visible()
    direction = xyz(light.get_forward_vector())
    semi = light.get_editor_property("light_source_angle") / 2
    assert abs(direction[2] + math.sin(math.radians(9))) < 1e-5 and 0 < semi < 0.5
    return direction, semi


def rings(world):
    objs = {
        a.get_actor_label(): a
        for a in g.get_all_actors_of_class(world, u.Actor)
        if a.get_actor_label() in ("Far_Forest_1", "Far_Forest_2")
    }

    def parts(i):
        return {
            c.get_editor_property("skinned_asset"): c
            for c in objs["Far_Forest_" + str(i)].get_components_by_class(
                u.InstancedSkinnedMeshComponent
            )
        }

    x, y = parts(1), parts(2)
    assert len(x) == 7 and x.keys() == y.keys()
    for m, c in x.items():
        b = y[m]
        assert c.get_world_transform() == b.get_world_transform() == u.Transform()
        assert c.get_owner().get_world() == b.get_owner().get_world() == world
        assert (
            list(c.get_materials()) == list(b.get_materials())
            and c.visible_in_ray_tracing == b.visible_in_ray_tracing
        )
    return x, y


def shadow(m, x, sun):
    # World-space box enclosing the 8 transformed corners. All lengths in cm.
    v, half = sun
    u0, u1 = [e / math.hypot(*v[:2]) for e in v[:2]]
    box = m.get_bounds()
    o = xyz(box.origin)
    b = xyz(box.box_extent)
    tr = tf(x)
    corners = [
        xyz(
            tr.transform_location(
                u.Vector(*(o[j] + b[j] * (1 if i & (1 << j) else -1) for j in range(3)))
            )
        )
        for i in range(8)
    ]
    cx, cy, top = xyz(tr.transform_location(box.origin))
    top = max(p[2] for p in corners)
    radius = max(math.hypot(p[0] - cx, p[1] - cy) for p in corners)
    a = math.asin(-v[2]) - math.radians(half)
    reach = max(0, top + 300) / math.tan(a)
    pad = 200 + reach * math.sin(
        math.radians(half) / math.cos(math.asin(-v[2]) + math.radians(half))
    )
    along = max(0, min(reach, -(cx * u0 + cy * u1)))
    d = math.hypot(cx + along * u0, cy + along * u1) - radius - pad
    return [d, cx, cy, top, radius, reach, pad]


def survey():
    guard()
    assert "-SunTest1712" in u.SystemLibrary.get_command_line()
    sun = sunlight(w)
    x, y = rings(w)
    study = {}
    for m, c in x.items():
        rows = []
        for t in records(c):
            if math.hypot(*t[4:6]) <= 15000:
                assert t[-1] == 0
                rows.append([t, shadow(m, t, sun)])
        study[m.get_name()] = rows
    terrain = []
    for a in g.get_all_actors_of_class(w, u.Actor):
        if a.get_actor_label().startswith("PreviewSection"):
            o, r = a.get_actor_bounds(False)
            terrain.append([a.get_actor_label(), *xyz(o), *xyz(r)])
    assert terrain and min(p[3] - p[6] for p in terrain) > -300
    ds = [r[1][0] for rows in study.values() for r in rows]
    assert len(ds) == 1226
    (work / "survey.json").write_text(
        json.dumps(dict(sun=sun, terrain=terrain, trees=study))
    )
    return [
        sun,
        [len(v) for v in study.values()],
        [
            (r, sum(d <= r * 100 for d in ds))
            for r in (15, 25, 35, 40, 50, 60, 75, 90, 120)
        ],
    ]
