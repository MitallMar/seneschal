def lake(world):
    (a,) = [
        a
        for a in g.get_all_actors_of_class(world, u.WaterBodyLake)
        if a.get_actor_label() == "GF_SwampLake"
    ]
    c = a.get_component_by_class(u.WaterBodyComponent)
    assert a.get_world() == world
    return c.get_water_material_instance()


def params(mid):
    vals = {}
    for k in ("DuckweedTint", "DuckweedOld", "Albedo"):
        v = mid.get_vector_parameter_value(k)
        vals[k] = [v.r, v.g, v.b, v.a]
    for k in (
        "DuckweedEdgeBreak",
        "DuckweedAmount",
        "NormalStrength",
        "RippleChance",
        "RipplePeriodMin",
        "RipplePeriodMax",
        "RippleStrength",
        "RippleBigStrength",
        "RippleBigShare",
    ):
        vals[k] = mid.get_scalar_parameter_value(k)
    return vals


def info():
    guard_water()
    mid = lake(w)
    mel = u.MaterialEditingLibrary
    m = mid.get_base_material()
    r = dict(
        parent=mid.get_editor_property("parent").get_path_name(),
        material=m.get_path_name(),
        current=params(mid),
        textures=[t.get_name() for t in mel.get_used_textures(m)],
        texparams=list(map(str, mel.get_texture_parameter_names(m))),
    )
    (work / "lake.json").write_text(json.dumps(r))
    return r
