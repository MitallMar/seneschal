def check_walk():
    data = json.loads((work / "scene.json").read_text())
    world = ed.get_editor_world()
    api = u.get_editor_subsystem(u.EditorActorSubsystem)
    mesh = u.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cylinder")
    assert mesh.get_path_name() == "/Engine/BasicShapes/Cylinder.Cylinder"
    result = {}
    for slot, key in enumerate(
        [
            "original",
            "plan11-ex",
            "clear11-circle",
            "clear11-native",
            "clear11-ex",
            "grove11-ex",
        ]
    ):

        def vec(pt):
            return u.Vector(pt[0] * 100 + 10000 * slot, pt[1] * 100, pt[2] * 100 + 5000)

        actors = {}
        for i, (x, y, z, diameter, kind) in enumerate(data["layers"][key]):
            a = api.spawn_actor_from_object(mesh, vec((x, y, z + 3.0)), transient=True)
            a.set_actor_scale3d(u.Vector(diameter, diameter, 6.0))
            actors[a.get_path_name()] = i

        def sweep(a, b, rad):
            hits = u.SystemLibrary.sphere_trace_multi_for_objects(
                world,
                vec(a),
                vec(b),
                rad,
                [u.ObjectTypeQuery.ECC_WORLD_STATIC],
                False,
                [],
                u.DrawDebugTrace.NONE,
            )
            ids = set()
            for h in hits or []:
                obj = h.to_tuple()[9]
                if not obj or obj.get_path_name() not in actors:
                    raise RuntimeError(str(h.to_tuple())[:1100])
                ids.add(actors[obj.get_path_name()])
            return ids

        x, y, z, d, t = data["layers"][key][0]
        assert 0 in sweep((x - 2, y, z + 1), (x + 2, y, z + 1), 40)
        reports = {}
        for name, path in data["tracks"].items():
            ids = set()
            for a, b in zip(path, path[1:]):
                ids.update(sweep(a, b, 40))
            reports[name] = sorted(ids)
        result[key] = dict(n=len(actors), contacts=reports)
        u.log("GROVE_WALK " + key + " " + str(result[key]))
    (work / "walk.json").write_text(json.dumps(result, indent=2))


check_walk()
