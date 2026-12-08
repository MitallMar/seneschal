# Полянка, «Великий лес» (L_TerrainTest): штандарт у шатра, костёр с треногой перед входом шатра, ветер, закат,
# общий план 10 с (секвенция LS_GF_Wide). 08.12.2026.
# Запуск (уровень L_TerrainTest открыт): import gf_camp_scene as C; C.standard(); C.campfire(); C.wind(); C.sunset(); C.wide_shot()
# Перед рендером: import luzhok_gust as G; G.start()  — порывы для ткани штандарта и шатра.
import math
import unreal

FOLDER_STD = 'Camp/Standard'
FOLDER_FIRE = 'Camp/Campfire'
STD = '/Game/Polyana/Props/Standard'
# Шатёр: центр (−3; −1,5) м, поворот 65° (вход на В–СВ). Ось плана: +X север, +Y восток, метры.
# Штандарт — с юго-западной стороны от входа, между оттяжками (r 5 м от центра шатра, азимут −68°), площадка ~32 см.
# 08.12: справа от входа (если стоять лицом ко входу), 0,5 м от низа стены (r 2,90 м, азимут 44° от центра шатра),
# между оттяжками: зазор до верёвок 18 см, до откинутой полы 19 см (подбор — расчётом по геометрии tent_gen.py)
STD_XY = (-75.0, 40.0)   # 08.12 20:20: сдвиг на 20 см, полотнище лицом к костру; зазоры: оттяжки 26 см, ткань шатра 37 см
STD_YAW = -9.1  # лицо полотнища = yaw+90 = 80.9° — на костёр; было -75.0          # полотнище почти как на лужке (-70.7: лицом против ветра 19.3°), лицом к камере общего плана
# Костёр — перед входом, 7 м от центра шатра по оси входа, внизу на прогалине (площадка стоянки обрывается в 4 м).
FIRE_XY = (-4.0, 484.0)
WIND_YAW = 65.0   # 08.12: было 19.3; ветер вдоль лица штандарта (к костру)


def _world():
    return unreal.EditorLevelLibrary.get_editor_world()


def ground_z(x, y, ignore_prefix='Camp'):
    ign = [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label().startswith(ignore_prefix)]
    h = unreal.SystemLibrary.line_trace_single(_world(), unreal.Vector(x, y, 3000), unreal.Vector(x, y, -1000),
                                               unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ign, unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple()
    return t[4].z if t[0] else 0.0


def _clear(prefixes):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if any(a.get_actor_label().startswith(p) for p in prefixes):
            sub.destroy_actor(a)


def _spawn(asset, loc, rot=(0, 0, 0), label=None, folder=None):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = sub.spawn_actor_from_object(unreal.load_asset(asset), unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def _cloth_actor(label, asset, loc, yaw, folder):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = sub.spawn_actor_from_class(unreal.Actor, unreal.Vector(*loc), unreal.Rotator(0, 0, yaw))
    a.set_actor_label(label); a.set_folder_path(folder)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(a)[0]
    h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.ChaosClothComponent))
    comp = a.get_component_by_class(unreal.ChaosClothComponent)
    comp.set_editor_property('asset', unreal.load_asset(asset))
    a.set_actor_location_and_rotation(unreal.Vector(*loc), unreal.Rotator(0, 0, yaw), False, False)
    return a


def standard():
    """Штандарт из L_Luzhok: древко, перекладина, латунь, шнуры (статичные) + ткань CA_Std_Banner (ChaosClothComponent)."""
    _clear(['Std_'])
    x, y = STD_XY
    z = ground_z(x, y) - 0.5            # на лужке корень стоял на −0.5 см от земли
    for part in ['Pole', 'Bar', 'Brass', 'Rope']:
        _spawn(f'{STD}/SM_Std_{part}', (x, y, z), (0, 0, STD_YAW), f'Std_{part}', FOLDER_STD)
    _cloth_actor('Std_ClothSim', f'{STD}/CA_Std_Banner.CA_Std_Banner', (x, y, z), STD_YAW, FOLDER_STD)
    print('standard at', x, y, round(z, 1))


def campfire():
    """Костёр как в L_FireTest (fire_test.py / fire_look.py): кострище, тренога, котелок, поленья, угли, огонь, искры, свет."""
    _clear(['Fire_'])
    x, y = FIRE_XY
    z = ground_z(x, y)
    M3 = '/Game/Fab/Megascans/3D'
    pot = f'{M3}/Old_Metal_Pot_ufljdc2fa/High/ufljdc2fa_tier_1/StaticMeshes/ufljdc2fa_LOD0_TIER1_000'
    handle = f'{M3}/Old_Metal_Pot_ufljdc2fa/High/ufljdc2fa_tier_1/StaticMeshes/ufljdc2fa_LOD0_TIER1_001'
    _spawn(f'{M3}/Campfire_uenpfeifa/High/uenpfeifa_tier_1/StaticMeshes/uenpfeifa_tier_1', (x, y, z), (0, 0, 30), 'Fire_Pit', FOLDER_FIRE)
    _spawn('/Game/Polyana/Props/Campfire/SM_Tripod', (x, y, z), (0, 0, 20), 'Fire_Tripod', FOLDER_FIRE)
    _spawn(pot, (x, y, z + 30), (0, 0, 0), 'Fire_Pot', FOLDER_FIRE)
    _spawn(handle, (x, y + 7, z + 38), (90, 0, 0), 'Fire_Pot_Handle', FOLDER_FIRE)
    _spawn('/Game/Polyana/Props/Campfire/SM_FireLogs', (x, y, z + 4), (0, 0, 0), 'Fire_Logs', FOLDER_FIRE)
    _spawn('/Game/Polyana/Props/Campfire/SM_Coals', (x, y, z + 2), (0, 0, 0), 'Fire_Coals', FOLDER_FIRE)
    fx = _spawn('/Game/Polyana/FX/NS_Campfire_Fluid', (x, y, z + 4), (0, 0, 0), 'Fire_Fluid', FOLDER_FIRE)
    c = fx.get_component_by_class(unreal.NiagaraComponent)
    c.set_variable_vec3('WorldSpaceSize', unreal.Vector(90, 90, 150)); c.set_variable_int('ResolutionMaxAxis', 224)
    c.set_variable_bool('DrawBounds', False)
    unreal.NiagaraFunctionLibrary.override_system_user_variable_static_mesh(c, 'StaticMesh', unreal.load_asset('/Game/Polyana/Props/Campfire/SM_FireLogs'))
    _spawn('/Game/Polyana/FX/NS_Campfire_Sparks', (x, y, z + 12), (0, 0, 0), 'Fire_Sparks', FOLDER_FIRE)
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    light = sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z + 55))
    light.set_actor_label('Fire_Light'); light.set_folder_path(FOLDER_FIRE)
    pl = light.get_component_by_class(unreal.PointLightComponent)
    pl.set_intensity(8.0); pl.set_light_color(unreal.LinearColor(1.0, 0.45, 0.15, 1))
    pl.set_attenuation_radius(1500.0); pl.set_editor_property('source_radius', 25.0)
    pl.set_editor_property('light_function_material', unreal.load_asset('/Game/Polyana/FX/M_LF_FireFlicker'))
    print('campfire at', x, y, round(z, 1))


def wind(speed_ms=4.0):
    """Источник ветра для растений (Dynamic Wind читает направленный источник); ткань качает luzhok_gust (WindVelocity)."""
    _clear(['GF_Wind'])
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    w = sub.spawn_actor_from_class(unreal.WindDirectionalSource, unreal.Vector(0, 0, 500), unreal.Rotator(0, 0, WIND_YAW))
    w.set_actor_label('GF_Wind'); w.set_folder_path('Forest')
    wc = w.get_component_by_class(unreal.WindDirectionalSourceComponent)
    wc.set_editor_property('strength', 0.6)
    wc.set_editor_property('speed', speed_ms / 10.0)
    wc.set_editor_property('min_gust_amount', 0.1)
    wc.set_editor_property('max_gust_amount', 0.4)
    print('wind ok')


def sunset(yaw=110.0, pitch=-2.5, lux=4.0, kelvin=3800.0):
    """Закат: солнце с запада–северо-запада почти у горизонта (светит на В–ЮВ), тёплое; небо слабее."""
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        n = a.get_class().get_name()
        if n == 'DirectionalLight':
            a.modify()
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False)
            lc = a.get_component_by_class(unreal.DirectionalLightComponent)
            lc.set_intensity(lux)
            lc.set_editor_property('use_temperature', True); lc.set_editor_property('temperature', kelvin)
        if n == 'SkyLight':
            a.modify()
            a.get_component_by_class(unreal.SkyLightComponent).set_intensity(0.6)
        if n == 'ExponentialHeightFog':
            a.modify()
            fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            fc.set_editor_property('fog_density', 0.03)
    print('sunset ok')


def wide_shot(frames=300):
    """Общий план с северо-востока (камера смотрит на ЮЗ): слева костёр, в центре шатёр входом к огню, справа штандарт.
    Лицо полотнища смотрит по ветру (на СВ, 19.3°) — снимать с подветренной стороны; с ЮЗ видна изнанка.
    Медленный наезд 10 с; путь проверен лучами (ствол сосны-исполина закрывал кадр с ЮЗ)."""
    P = '/Game/Polyana/Cinematics/LS_GF_Wide'
    lib = unreal.EditorAssetLibrary
    _clear(['Cine_GF_Wide'])
    target = unreal.Vector(-60.0, 0.0, 110.0)
    keys = [(0, (1000.0, 700.0)), (frames, (880.0, 560.0))]
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    p0 = keys[0][1]
    cam = sub.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(p0[0], p0[1], ground_z(*p0) + 170))
    cam.set_actor_label('Cine_GF_Wide'); cam.set_folder_path('_Cine')
    cc = cam.get_cine_camera_component()
    cc.set_editor_property('current_focal_length', 20.0)
    fs = cc.get_editor_property('focus_settings'); fs.set_editor_property('focus_method', unreal.CameraFocusMethod.DISABLE)
    cc.set_editor_property('focus_settings', fs)
    if lib.does_asset_exist(P):
        lib.delete_asset(P)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset('LS_GF_Wide', '/Game/Polyana/Cinematics',
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(30, 1)); seq.set_playback_start(0); seq.set_playback_end(frames)
    b = seq.add_possessable(cam)
    tr = b.add_track(unreal.MovieScene3DTransformTrack)
    sec = tr.add_section(); sec.set_range(0, frames)
    ch = sec.get_all_channels()
    for f, (x, y) in keys:
        z = ground_z(x, y) + 170
        d = target - unreal.Vector(x, y, z)
        yaw = math.degrees(math.atan2(d.y, d.x)); pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
        for i, v in enumerate([x, y, z, 0.0, pitch, yaw]):
            ch[i].add_key(unreal.FrameNumber(f), v, interpolation=unreal.MovieSceneKeyInterpolation.AUTO)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section(); cs.set_range(0, frames); cs.set_camera_binding_id(seq.get_binding_id(b))
    lib.save_loaded_asset(seq, False)
    print('wide shot ok')
