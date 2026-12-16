def params():
    pkg = "/Game/Polyana/FX/NS_Campfire_Fluid"
    runpy.run_path(
        str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
    )["require_copy"](
        "C:/Polyana_Archive_2026-12-14/Unreal/Forest59_1212/Polyana.uproject",
        str(project),
        "5.9",
        "/Game/Polyana/FX",
        [pkg],
    )
    path = (
        pkg
        + ".NS_Campfire_Fluid:Grid3D_Gas_Master_Emitter.NiagaraVolumeRendererProperties_1"
    )
    m = next(
        x
        for x in u.ObjectIterator(u.NiagaraVolumeRendererProperties)
        if x.get_path_name() == path
    )
    return m, m.get_editor_property("material_parameters").copy()


def prepare(test):
    m, base = params()
    data = base.copy()
    vec = data.get_editor_property("vector_parameters")
    sc = data.get_editor_property("scalar_parameters")
    assert (
        len(vec) == 1
        and "Fire Color" in vec[0].export_text()
        and "G=2.850000" in vec[0].export_text()
    )
    assert ["TemperatureRange", "TemperatureOffset"] == [
        str(x.get_editor_property("material_parameter_name")) for x in sc
    ]
    if test:
        for arr, i, val in [
            (vec, 0, u.LinearColor(*test[:3], 1)),
            (sc, 0, test[3]),
            (sc, 1, test[4]),
        ]:
            el = arr[i].copy()
            el.set_editor_property("value", val)
            arr[i] = el
        data.set_editor_property("vector_parameters", vec)
        data.set_editor_property("scalar_parameters", sc)
        assert base.export_text() != data.export_text()

    def apply(v):
        if test:
            m.set_editor_property(
                "material_parameters", v, u.PropertyAccessChangeNotifyMode.NEVER
            )
            assert (
                m.get_editor_property("material_parameters").export_text()
                == v.export_text()
            )

    return lambda: apply(data), lambda: apply(base)
