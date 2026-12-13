"""После перезапуска сверить каждый экземпляр с выгрузкой из Play."""


def verify(mode):
    p = "/Game/Lab/L_" + mode
    assert lev.load_level(p)
    assert ed.get_editor_world().get_path_name().split(".")[0] == p
    objs = {a.get_actor_label(): a for a in act.get_all_level_actors()}
    n = 0
    worst = 0
    for i, g in enumerate(groups):
        c = objs["Swamp_%03d" % i].get_component_by_class(
            u.InstancedStaticMeshComponent
        )
        k = target(g["mesh"].split(".")[0], mode)
        assert c.static_mesh.get_path_name().split(".")[0] == k
        assert (c.static_mesh.get_num_nanite_vertices() > 0) == (mode != "Base")
        assert [x.get_name() for x in c.get_materials()] == g["materials"]
        assert c.cast_shadow and c.evaluate_world_position_offset
        assert c.instancing_random_seed == g["seed"]
        assert [c.instance_start_cull_distance, c.instance_end_cull_distance] == g[
            "cull"
        ]
        assert c.world_position_offset_disable_distance == g["wpo"]
        assert c.get_instance_count() == len(g["rows"])
        for j, row in enumerate(g["rows"]):
            t = c.get_instance_transform(j, world_space=True)
            a, b, q = t.translation, t.scale3d, t.rotation
            worst = max(
                worst, max(abs(x - y) for x, y in zip(row[:3], [a.x, a.y, a.z]))
            )
            assert max(abs(x - y) for x, y in zip(row[7:], [b.x, b.y, b.z])) < 0.0001
            assert (
                abs(sum(x * y for x, y in zip(row[3:7], [q.x, q.y, q.z, q.w])))
                > 0.99999
            )
            n += 1
    assert n == 31783 and worst < 0.01
    return dict(count=n, error_cm=worst, meshes=audit(mode))
