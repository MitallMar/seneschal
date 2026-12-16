"""Run via control.py qa.py state.py fixture.py update.py. Save one package only on explicit call."""

import hashlib

pkg = "/Game/Polyana/FX/NS_Campfire_Fluid"
original = (0.66, 2.85, 2.25, 1.33, 0.135)
target = (0.65, 1.81, 1.27, 1.77, 0.135)


def verify(expected):
    assert u.SystemLibrary.get_engine_version().startswith("5.9.0-61469031")
    cmd = u.SystemLibrary.get_command_line()
    assert "-ModelContextProtocolPort=8016" in cmd and "-FireInstall1612" in cmd
    assert "ForestSparkTrial" not in cmd and "-DisablePlugins" not in cmd
    assert (
        state()[0] == 0
        and state()[2] == 6
        and settings() == [0.0, -1.5, 1.0]
        and not dirty()
    )
    m, data = params()
    v = list(data.get_editor_property("vector_parameters"))
    s = list(data.get_editor_property("scalar_parameters"))
    assert [str(i.get_editor_property("material_parameter_name")) for i in v + s] == [
        "Fire Color",
        "TemperatureRange",
        "TemperatureOffset",
    ]
    c = v[0].get_editor_property("value")
    values = tuple(
        round(x, 5)
        for x in [c.r, c.g, c.b] + [i.get_editor_property("value") for i in s]
    )
    assert c.a == 1 and values == expected, values
    system = u.load_asset(pkg)
    assert system.get_path_name() == pkg + ".NS_Campfire_Fluid"
    assert m.get_outermost() == system.get_outermost()
    return values


def install():
    assert "-FireInstall1612Write" in u.SystemLibrary.get_command_line()
    path = project.parent / "Content/Polyana/FX/NS_Campfire_Fluid.uasset"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    assert sha == "4ba6de86a03acb113e4ffd4beb9a930e4e6222179b269c5e0440346b5390db02"
    assert sha == hashlib.sha256((work / "backup" / path.name).read_bytes()).hexdigest()
    verify(original)
    m, base = params()
    apply, restore = prepare(target)
    apply()
    try:
        verify(target)
        data = params()[1]
    finally:
        restore()
    verify(original)
    system = u.load_asset(pkg)
    assert (
        m.get_editor_property("material_parameters").export_text() == base.export_text()
    )
    m.modify()
    m.set_editor_property("material_parameters", data)
    assert dirty() == [pkg], dirty()
    assert (
        m.get_editor_property("material_parameters").export_text() == data.export_text()
    )
    assert u.EditorAssetLibrary.save_loaded_asset(system, only_if_is_dirty=True)
    return verify(target)
