cmd("t.OverrideFPS 30")
cmd("r.MotionBlurQuality 0")
cmd("r.GPUCsvStatsEnabled 1")
for a in g.get_all_actors_of_class(world, u.PointLight):
    light = a.get_component_by_class(u.PointLightComponent)
    light.set_intensity(light.get_editor_property("intensity") * 0.65)
cam = spawn(u.CameraActor, (330, 190, 590), dict(yaw=-150))
cam.camera_component.set_field_of_view(56)
cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
pc.set_view_target_with_blend(cam, 0)
body.set_anim_instance_class(u.load_asset(base + "/ABP_Gait").generated_class())
assert body.get_anim_instance().get_class().get_name() == "ABP_Gait_C"
(hair,) = [
    c for c in actor.get_components_by_class(u.GroomComponent) if c.get_name() == "Hair"
]
attrs = [
    hair.get_editor_property(x).get_name()
    for x in ("binding_asset", "groom_asset", "physics_asset")
]
assert attrs == ["BindE", "AnnaE", "PA_Hair"], attrs
[attrs, dirty(), list(pc.get_viewport_size()), str(body.get_material(0))]
