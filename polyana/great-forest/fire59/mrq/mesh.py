def mesh():
    a = next(
        a
        for a in g.get_all_actors_of_class(w, u.Actor)
        if a.get_actor_label() == "Pot_Body"
    )
    b = a.static_mesh_component.static_mesh
    assert b.get_name() == "ufljdc2fa_LOD0_TIER1_000"
    m = b.get_static_mesh_description(0)

    def xyz(v):
        return [v.x, v.y, v.z]

    v = [xyz(m.get_vertex_position(u.VertexID(i))) for i in range(m.get_vertex_count())]
    f = [
        [x.id_value for x in list(m.get_triangle_vertices(u.TriangleID(i)))[-3:]]
        for i in range(m.get_triangle_count())
    ]
    assert all(len(set(t)) == 3 and min(t) >= 0 and max(t) < len(v) for t in f)
    (work / "mesh.json").write_text(json.dumps([v, f]))
    return len(v), len(f), f[:2]


mesh()
