# Снимок SceneCapture2D из произвольной точки: shoot(pos, target, fov), в следующем вызове save(name) -> C:/Polyana/Export/_preview.
import math, unreal
OUT = 'C:/Polyana/Export/_preview'
_rt = {}


def _cap():
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == 'GF_Capture':
            return a
    cap = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0))
    cap.set_actor_label('GF_Capture'); cap.set_folder_path('_Tools')
    return cap


def shoot(pos, target, fov=60.0, w=1600, h=900, base_color=True):
    # base_color=True: цвет без света (видно растения и землю и на закате под пологом)
    cap = _cap()
    p = unreal.Vector(*pos); t = unreal.Vector(*target); d = t - p
    rot = unreal.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    cap.set_actor_location_and_rotation(p, rot, False, False)
    cc = cap.capture_component2d
    cc.set_editor_property('fov_angle', fov)
    rt = unreal.RenderingLibrary.create_render_target2d(unreal.EditorLevelLibrary.get_editor_world(), w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cc.set_editor_property('texture_target', rt)
    cc.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_BASE_COLOR if base_color else unreal.SceneCaptureSource.SCS_FINAL_TONE_CURVE_HDR)
    cc.set_editor_property('capture_every_frame', False)
    cc.set_editor_property('capture_on_movement', False)
    cc.capture_scene()
    _rt['rt'] = rt
    return str(p)


def save(name):
    unreal.RenderingLibrary.export_render_target(unreal.EditorLevelLibrary.get_editor_world(), _rt['rt'], OUT, name + '.png')
    _cap().capture_component2d.set_editor_property('texture_target', None)   # временную цель не сохранять в уровень (ошибка загрузки TextureRenderTarget2D)
    return OUT + '/' + name + '.png'
