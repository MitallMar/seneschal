assert state()[0] == 779
u.SystemLibrary.execute_console_command(w, "r.Skinning.Buffers.Defrag.Force 0")
ed.set_level_viewport_camera_info(
    u.Vector(420, 1080, 240), u.Rotator(pitch=-18, yaw=-125)
)
lev.editor_invalidate_viewports()
[
    state(),
    cv("r.Skinning.Buffers.Defrag.Force"),
    cv("t.OverrideFPS"),
    ed.get_level_viewport_camera_info(),
]
