shots = ("Shore", "Water", "Ripples", "RipplesShore", "RipplesWide")


def guard_water():
    assert "-BogWater1712" in u.SystemLibrary.get_command_line()
    assert u.SystemLibrary.get_engine_version().startswith("5.9.0-61469031")
    assert settings() == [0, -1.5, 1] and state()[0] == 0 and not dirty()
    assert not sub.is_rendering() and len(sub.get_queue().get_jobs()) == 0
    return state()


def sequence(name):
    assert name in shots
    path = "/Game/Polyana/Cinematics/LS_GF_" + name
    s = u.EditorAssetLibrary.load_asset(path)
    assert s.get_path_name() == path + ".LS_GF_" + name
    fps = s.get_display_rate()
    return [
        s.get_path_name(),
        s.get_playback_start(),
        s.get_playback_end(),
        fps.numerator,
        fps.denominator,
    ]


def survey():
    r = dict(initial=guard_water(), seq={n: sequence(n) for n in shots}, water=[])
    for a in g.get_all_actors_of_class(w, u.Actor):
        name = a.get_actor_label()
        if re.search("Water|Swamp|Ripple|Duckweed|Болот|Вода|Ряска", name, re.I):
            r["water"].append(
                [
                    name,
                    a.get_class().get_name(),
                    [
                        m.get_path_name()
                        for c in a.get_components_by_class(u.MeshComponent)
                        for m in c.get_materials()
                        if m
                    ],
                ]
            )
    assert guard_water() == r["initial"]
    (work / "survey.json").write_text(json.dumps(r))
    return r
