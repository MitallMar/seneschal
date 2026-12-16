seq = u.load_asset("/Game/Polyana/Cinematics/LS_GF_Flight")
track = next(x for x in seq.get_tracks() if isinstance(x, u.MovieSceneFadeTrack))
channel = track.get_sections()[0].get_channels_by_type(
    u.MovieSceneScriptingFloatChannel
)[0]
keys = [
    (k.get_time().frame_number.value, round(k.get_value(), 4))
    for k in channel.get_keys()
]
[
    state(),
    cv("r.Skinning.Buffers.Defrag.Force"),
    ed.get_level_viewport_camera_info(),
    keys,
]
