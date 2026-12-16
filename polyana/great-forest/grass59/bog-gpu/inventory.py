from collections import Counter


def guard():
    assert "-BogGPU1612" in u.SystemLibrary.get_command_line()
    assert u.SystemLibrary.get_engine_version().startswith("5.9.0-61469031")
    assert validate() == w and settings() == [0.0, -1.5, 1.0]
    s = state()
    assert s[0] == 0 and s[2] == 6 and not dirty()
    return s


def inventory(world):
    data = Counter()
    for a in g.get_all_actors_of_class(world, u.Actor):
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            m = c.static_mesh
            if not m or not c.get_instance_count():
                continue
            key = (
                m.get_name(),
                bool(m.get_num_nanite_vertices()),
                c.cast_shadow,
                c.evaluate_world_position_offset,
                c.get_editor_property("world_position_offset_disable_distance"),
                c.get_editor_property("instance_start_cull_distance"),
                c.get_editor_property("instance_end_cull_distance"),
                str(c.get_editor_property("shadow_cache_invalidation_behavior")),
                str(c.mobility),
            )
            data[key] += c.get_instance_count()
    return [[*k, v] for k, v in data.most_common()]
