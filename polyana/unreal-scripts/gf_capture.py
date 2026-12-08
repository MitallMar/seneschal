# Снимки уровня, когда Unreal в фоне: SceneCapture2D по камере. Два вызова: shoot(...) и потом save(...).
import unreal
OUT = 'C:/Polyana/Renders/TerrainTest'
_rt = {}

def _actor(label):
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == label:
            return a

def shoot(cam_label, w=1600, h=900, offset=(0, 0, 0), show_flags=None):
    cam = _actor(cam_label)
    cap = _actor('GF_Capture')
    if cap is None:
        cap = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0))
        cap.set_actor_label('GF_Capture')
        cap.set_folder_path('_Tools')
    loc = cam.get_actor_location() + unreal.Vector(*offset)
    cap.set_actor_location_and_rotation(loc, cam.get_actor_rotation(), False, False)
    cc = cap.capture_component2d
    cc.set_editor_property('fov_angle', cam.camera_component.get_editor_property('field_of_view'))
    rt = unreal.RenderingLibrary.create_render_target2d(unreal.EditorLevelLibrary.get_editor_world(), w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cc.set_editor_property('texture_target', rt)
    cc.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_TONE_CURVE_HDR)
    cc.set_editor_property('capture_every_frame', False)
    cc.set_editor_property('capture_on_movement', False)
    cc.capture_scene()
    _rt['rt'] = rt
    return rt

def save(name):
    unreal.RenderingLibrary.export_render_target(unreal.EditorLevelLibrary.get_editor_world(), _rt['rt'], OUT, name + '.png')
    return OUT + '/' + name + '.png'
