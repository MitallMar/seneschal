import math, re


def partition(wind, radius):
    """Only in PIE. Keep inner trees in ring 1. Move the rest to identical meshes of ring 2."""
    rings = {k: {} for k in ("Far_Forest_1", "Far_Forest_2")}
    for c in wind:
        label = c.get_owner().get_actor_label()
        if label in rings:
            rings[label][c.get_editor_property("skinned_asset")] = c
    one, two = rings.values()
    assert len(one) == 7 and one.keys() == two.keys()
    total = 0
    for mesh, c in one.items():
        dest = two[mesh]
        assert c.get_world_transform() == dest.get_world_transform()
        assert (
            c.cast_shadow and dest.cast_shadow and dest.get_transform_provider() is None
        )
        assert list(c.get_materials()) == list(dest.get_materials())
        assert c.visible_in_ray_tracing == dest.visible_in_ray_tracing
        close, far = [], []

        def nums(row):
            return list(map(float, re.findall(r"=([-0-9.]+)", row.export_text())))

        src = [nums(r) for r in c.get_editor_property("instance_data")]
        for v in src:
            assert len(v) == 11 and v[-1] == 0
            tf = u.Transform()
            tf.rotation = u.Quat(*v[:4])
            tf.translation = u.Vector(*v[4:7])
            tf.scale3d = u.Vector(*v[7:10])
            (close if math.hypot(*v[4:6]) <= 100 * radius else far).append(tf)
        n = dest.get_instance_count()
        assert close and far
        c.clear_instances()
        c.add_instances(close, [0] * len(close), False, False)
        dest.add_instances(far, [0] * len(far), False, False)
        assert c.get_instance_count() == len(
            close
        ) and dest.get_instance_count() == n + len(far)
        data = dest.get_editor_property("instance_data")
        recovered = [nums(r) for r in c.get_editor_property("instance_data")] + [
            nums(data[j]) for j in range(n, len(data))
        ]
        assert all(
            abs(x - y) < 0.005
            for a, b in zip(
                sorted(src, key=lambda v: v[4:7]),
                sorted(recovered, key=lambda v: v[4:7]),
            )
            for x, y in zip(a, b)
        )
        for comp in (c, dest):
            wind[comp] = (*wind[comp][:2], comp.get_instance_count())
        total += len(close)
    assert 75 < total < 15717, total
