# Concatenate after qa, state, survey and lake via control.py
mask_path = "/Game/Polyana/Terrain/Masks/T_GF_Duckweed"
mat_path = "/Game/Polyana/Materials/M_GF_SwampWater"
route = "/Game/Polyana/Cinematics/LS_GF_RipplesShore"


def exact(path):
    obj = u.load_asset(path)
    assert obj.get_path_name() == path + "." + path.split("/")[-1]
    return obj


def writable(paths):
    assert project.samefile("C:/Polyana/_work/WaterFlight1712/Copy/Polyana.uproject")
    assert "-WaterStage" in u.SystemLibrary.get_command_line()
    assert set(paths) <= {mask_path, mat_path, route}
    runpy.run_path(
        str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
    )["require_copy"](
        "C:/Polyana/Unreal/Forest59_1212/Polyana.uproject",
        str(project),
        "5.9",
        "/Game/Polyana",
        paths,
    )
    assert guard_water() == json.loads((work / "survey.json").read_text())["initial"]


def tint():
    mat = exact(mat_path)
    assert lake(w).get_base_material() == mat
    nodes = [
        o
        for o in u.ObjectIterator(u.MaterialExpressionVectorParameter)
        if o.get_outer() == mat
        and str(o.get_editor_property("parameter_name")) == "DuckweedTint"
    ]
    (node,) = nodes
    return node


def channels():
    return [
        s.get_channels_by_type(u.MovieSceneScriptingDoubleChannel)
        for b in exact(route).get_bindings()
        for t in b.get_tracks()
        if isinstance(t, u.MovieScene3DTransformTrack)
        for s in t.get_sections()
    ]


def inspect_water():
    tex = exact(mask_path)
    mid = lake(w)
    return [
        str(tex.get_editor_property("mip_gen_settings")),
        tex.blueprint_get_size_x(),
        str(tex.get_editor_property("compression_settings")),
        str(tint().get_editor_property("default_value")),
        [mid.get_scalar_parameter_value(k) for k in ("Roughness", "Specular")],
        [
            [(str(ch.get_name()), len(ch.get_keys()), ch.get_default()) for ch in t]
            for t in channels()
        ],
    ]
