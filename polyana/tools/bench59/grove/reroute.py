def check():
    world = ed.get_editor_world()
    scene = json.loads((work / "scene.json").read_text())
    prop = json.loads((work / "approach.json").read_text())
    report = {}
    for name, path in [
        ("entry", scene["tracks"]["entry"]),
        ("proposed", prop["track"]),
    ]:
        for rad in [40, 60, 75]:
            pos = set()
            for a, b in zip(path, path[1:]):

                def vec(q):
                    return u.Vector(q[0] * 100, q[1] * 100, q[2] * 100 + 5000)

                for hit in (
                    u.SystemLibrary.sphere_trace_multi_for_objects(
                        world,
                        vec(a),
                        vec(b),
                        rad,
                        [u.ObjectTypeQuery.ECC_WORLD_STATIC],
                        False,
                        [],
                        u.DrawDebugTrace.NONE,
                    )
                    or []
                ):
                    actor = hit.to_tuple()[9]
                    loc = actor.get_actor_location()
                    pos.add((round(loc.x / 100, 2), round(loc.y / 100, 2)))
            report[name + str(rad)] = sorted(pos)
    assert len(report["entry40"]) == 2 and not report["proposed40"]
    (work / "reroute.json").write_text(json.dumps(report))
    u.log("GROVE_ROUTE " + str(report))


check()
