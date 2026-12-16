"""Run after profiles59/checks/qa.py via control.py in the verified Forest59 editor."""


def find(w):
    rows = []
    for actor in g.get_all_actors_of_class(w, u.Actor):
        label = actor.get_actor_label()
        if label not in ("GF_WindTrees", "GF_StaticTrees"):
            continue
        for c in actor.get_components_by_class(u.InstancedSkinnedMeshComponent):
            for i, r in enumerate(c.get_editor_property("instance_data")):
                st = r.export_text()
                x, y = map(
                    float, re.search(r"Translation=\(X=(.*?),Y=(.*?),Z=", st).groups()
                )
                if math.hypot(x + 1200, y + 1080) < 1:
                    rows.append((actor, c, i, r))
    return rows


def measure(w):
    ((a, c, i, r),) = find(w)
    m = c.get_editor_property("skinned_asset")
    assert (
        a.get_actor_label() == "GF_WindTrees"
        and m.get_name() == "Tree_Baltic_Pine_01_B"
    )
    t = u.Transform()
    t.import_text(
        r.export_text().split("Transform=", 1)[1].split(",AnimationIndex=")[0]
    )
    assert abs(t.translation.x + 1200) < 0.01 and abs(t.translation.y + 1080) < 0.01
    hit = u.SystemLibrary.line_trace_single(
        w,
        u.Vector(-1200, -1080, 250),
        u.Vector(-1200, -1080, -200),
        u.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        [],
        u.DrawDebugTrace.NONE,
    ).to_tuple()
    assert hit[0] and abs(hit[5].z - 24.32) < 1
    ground = hit[5].z
    dm, ok = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        m,
        u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD(),
    )
    assert ok == u.GeometryScriptOutcomePins.SUCCESS
    vertices = dm.get_all_vertex_positions(False)[1].convert_vector_list_to_array()
    tris = dm.get_all_triangle_indices(True)[1].convert_triangle_list_to_array()
    outer = c.get_world_transform()
    pts = [
        outer.transform_location(t.transform_location(v)).to_tuple() for v in vertices
    ]
    sections = {h: [] for h in (0, 40, 95, 130, 165)}
    for tri in tris:
        p, q, r = (pts[k] for k in tri.to_tuple())
        if min(p[2], q[2], r[2]) > ground + 165:
            continue
        for a1, b1 in ((p, q), (q, r), (r, p)):
            for h, poly in sections.items():
                z = ground + h
                if a1[2] <= z < b1[2]:
                    f = (z - a1[2]) / (b1[2] - a1[2])
                    poly.append(tuple(a1[j] + f * (b1[j] - a1[j]) for j in (0, 1)))
    result = {}
    for h, poly in sections.items():
        assert len(poly) > 20
        x, y = zip(*poly)
        result[h] = dict(
            n=len(poly),
            dx=max(x) - min(x),
            dy=max(y) - min(y),
            gap=min(math.dist(pt, (-1100, -1100)) for pt in poly),
        )
    return dict(
        mesh=m.get_name(),
        actor=a.get_actor_label(),
        index=i,
        transform=t.export_text(),
        ground=ground,
        sections=result,
    )


world = validate()
check(capture(world), False)
report = measure(world)
assert not dirty()
(work / "section.json").write_text(json.dumps(report, indent=2))
report
