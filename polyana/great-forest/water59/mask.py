"""Only after a stock render. Texture overrides last for this editor process."""


def preview():
    cmd = u.SystemLibrary.get_command_line()
    assert "-BogMaskTrial" in cmd and "-EnablePlugins=BogMask" in cmd
    assert (work / "WarmLow/done").read_text() == "WarmLow"
    original = json.loads((work / "survey.json").read_text())
    assert guard_water() == original["initial"]
    assert params(lake(w)) == json.loads((work / "lake.json").read_text())["current"]
    assert sequence("RipplesShore") == original["seq"]["RipplesShore"]
    u.SystemLibrary.execute_console_command(w, "BogMask.Preview")
    return guard_water() == original["initial"]
