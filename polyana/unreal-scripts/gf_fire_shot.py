# gf_fire_shot.py — крупный план костра под котелок для проверки огня рендером (Великий лес), 09.12.2026.
# shot() — камера Cine_GF_Fire (папка _Cine) и секвенция LS_GF_Fire; экспозиция берётся с камеры общего плана.
# heat(x) — жар огня (User.FireHeat на акторе Fire_Fluid), вживую, без пересборки системы.
# go(tag, heat=None) — сохранить уровень и систему, отрендерить (прогрев 150 кадров, 45 кадров), кадр в _preview.
# last(tag) — скопировать последний кадр рендера в C:/Polyana/Export/_preview/fire_<tag>.png.
#
# Рабочие значения костра под котелок (09.12.2026, кадр h030, днём; рендер — всегда с нуля, прогрев 150 кадров):
#   ГЛАВНОЕ: источник огня задаётся в САМОЙ системе — у интерфейса User.StaticMesh
#   (NS_Campfire_Fluid:NiagaraDataInterfaceStaticMesh_0) default_mesh = SM_FireSourceLow. Подмена на акторе через
#   NiagaraFunctionLibrary.override_system_user_variable_static_mesh НЕ сохраняется: после загрузки уровня и в рендере
#   огонь шёл из меша шаблона /NiagaraFluids/Meshes/FireSourceMesh (100×104×79 см) — отсюда «пламя над котелком»,
#   «смещение на 35 см» и диаметр 70 см.
#   Fire_Fluid: (-4, 484, -21.4) — на земле; WorldSpaceSize 90×90×150; User.FireHeat 0.30, User.FireRadius 1.0; источник «конусом» — радиус 9 см, ядро 5 см гуще.
#   Система (SetNiagaraParameter, Constants.Grid3D_Gas_Master_Emitter.*):
#               Grid3D_Advect_FluidAttribute.Dissipation Rate Temperature 2.0, Subtraction Amount Temperature 0.25,
#               Grid3D_Gas_MaterialControls.Temperature Range 0.15,1.6; Grid3D_VorticityConfinementForce.VorticityMult 1.5.
#   Подбор жара: 0.18 — едва тлеет, 0.30 — до дна котелка, тонкий язык над краем, 0.40 — столб сквозь котелок, 0.5 — белая струя.
#   Пламя проходит сквозь котелок: столкновения Fluids с котелком не заработали (см. документ проекта).
#   Столкновения: Fire_Pit, Fire_Logs, Fire_Coals — NoCollision (их выпуклые оболочки сплошные и гасят огонь).
#   С 09.12 тренога, цепь и котелок — подвеска с физикой pot_rig.py (Pot_*, котелок Pot_Body с меткой collider).
#   Fire_Light: z −12, 0.8 кд, радиус источника 15 см. Свет сцены сейчас дневной: light('sunset') — вернуть закат.
import math
import os
import shutil

import unreal

FIRE = unreal.Vector(-4.0, 484.0, -21.4)        # центр кладки на земле
TARGET = unreal.Vector(-4.0, 484.0, 8.0)        # котелок
SEQ = '/Game/Polyana/Cinematics/LS_GF_Fire'
OUT = 'C:/Polyana/Renders/Fire'
PREVIEW = 'C:/Polyana/Export/_preview'
FRAMES = 45


def _actors():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return {a.get_actor_label(): a for a in eas.get_all_level_actors()}


def shot(dist=165.0, az=200.0, h=38.0, focal=32.0):
    """Камера на расстоянии dist (см) от огня по азимуту az (градусы, от +X против часовой), высота h над землёй."""
    lib = unreal.EditorAssetLibrary
    A = _actors()
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if 'Cine_GF_Fire' in A:
        sub.destroy_actor(A['Cine_GF_Fire'])
    a = math.radians(az)
    p = unreal.Vector(FIRE.x + dist * math.cos(a), FIRE.y + dist * math.sin(a), FIRE.z + h)
    d = TARGET - p
    rot = unreal.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))),
                         yaw=math.degrees(math.atan2(d.y, d.x)))
    cam = sub.spawn_actor_from_class(unreal.CineCameraActor, p, rot)
    cam.set_actor_label('Cine_GF_Fire'); cam.set_folder_path('_Cine')
    cc = cam.get_cine_camera_component()
    cc.set_editor_property('current_focal_length', focal)
    fs = cc.get_editor_property('focus_settings')
    fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property('manual_focus_distance', dist)
    cc.set_editor_property('focus_settings', fs)
    cc.set_editor_property('current_aperture', 5.6)
    wide = A.get('Cine_GF_Wide')
    if wide:
        cc.set_editor_property('post_process_settings', wide.get_cine_camera_component().get_editor_property('post_process_settings'))
    if lib.does_asset_exist(SEQ):
        lib.delete_asset(SEQ)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(SEQ.split('/')[-1], SEQ.rsplit('/', 1)[0],
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(30, 1)); seq.set_playback_start(0); seq.set_playback_end(FRAMES)
    b = seq.add_possessable(cam)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section(); cs.set_range(0, FRAMES); cs.set_camera_binding_id(seq.get_binding_id(b))
    lib.save_loaded_asset(seq, False)
    return str(p)


LIGHT = {
    # день — из Saved/Scripts/_day_backup.json (до заката 08.12); закат — gf_camp_scene.sunset()
    'day': dict(pitch=-40.0, yaw=110.0, lux=10.0, kelvin=5800.0, sky=1.0, fog=0.006),
    'sunset': dict(pitch=-2.5, yaw=110.0, lux=4.0, kelvin=3800.0, sky=0.6, fog=0.03),
}


def light(mode):
    v = LIGHT[mode]
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        n = a.get_class().get_name()
        if n == 'DirectionalLight':
            a.modify()
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=v['pitch'], yaw=v['yaw']), False)
            lc = a.get_component_by_class(unreal.DirectionalLightComponent)
            lc.set_intensity(v['lux'])
            lc.set_editor_property('use_temperature', True); lc.set_editor_property('temperature', v['kelvin'])
        elif n == 'SkyLight':
            a.modify(); a.get_component_by_class(unreal.SkyLightComponent).set_intensity(v['sky'])
        elif n == 'ExponentialHeightFog':
            a.modify(); a.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property('fog_density', v['fog'])


def heat(x):
    fx = _actors()['Fire_Fluid']
    fx.modify()
    c = fx.get_component_by_class(unreal.NiagaraComponent); c.modify()
    c.set_variable_float('FireHeat', float(x))


def go(tag, value=None, w=1280, h=720):
    import luzhok_render as R
    if value is not None:
        heat(value)
    unreal.EditorAssetLibrary.save_asset('/Game/Polyana/FX/NS_Campfire_Fluid', False)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, False)
    d = OUT + '/' + tag
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    return R.render(SEQ, d, w, h, temporal=2, warmup=150, mp4=False, png=True, level='/Game/Polyana/Maps/L_TerrainTest')


def last(tag):
    d = OUT + '/' + tag
    files = sorted(f for f in os.listdir(d) if f.endswith('.png'))
    os.makedirs(PREVIEW, exist_ok=True)
    dst = PREVIEW + '/fire_' + tag + '.png'
    shutil.copy2(d + '/' + files[-1], dst)
    return dst, len(files)
