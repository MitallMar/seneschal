for channel in ["normal", "roughness", "metallic"]:
    tex = bring("T_Travel_" + channel, "jpg")
    tex.set_editor_property("srgb", False)
    if channel == "normal":
        tex.set_editor_property(
            "compression_settings", u.TextureCompressionSettings.TC_NORMALMAP
        )
        tex.set_editor_property("flip_green_channel", True)
    else:
        tex.set_editor_property(
            "compression_settings", u.TextureCompressionSettings.TC_MASKS
        )
    assert save(tex, False)
