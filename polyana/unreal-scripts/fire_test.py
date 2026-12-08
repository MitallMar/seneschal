# Полянка — проба костра (08.12.2026): тестовый уровень L_FireTest, кострище Megascans, тренога (tripod_gen.py),
# котелок на крюке, огонь Niagara Fluids (Grid3D_Gas_Fire), мерцающий свет, вечер. Камера и секвенция LS_FireTest.
# Запуск (уровень L_FireTest открыт): import fire_test as F; F.tune_fire(); F.build()
# Вид огня, угли, искры и параметры симуляции — fire_look.py (08.12, вторая доводка). Значения ниже в tune_fire() — первой пробы.
# Огонь: копия шаблона Grid3D_Gas_Fire; источник — поленья SM_FireLogs (campfire/firelogs_gen.py, CPU access);
# яркость — свой MI_Campfire_Gas (FireGain 0.01) на объёмном рендерере; ручная экспозиция камеры (+3).
# Вход ParticleSourceEmitter: SpawnRate 16000 (было 50000), SetFluidSourceAttributes Temperature.B 0.4 (1), Radius.B 0.5.
# Параметры эмиттера через NiagaraToolset_System.SetStackInputData (Get/SetEmitterInputValues у Grid3D-эмиттера не работают).
import json
import unreal

M3 = '/Game/Fab/Megascans/3D'
CAMPFIRE = f'{M3}/Campfire_uenpfeifa/High/uenpfeifa_tier_1/StaticMeshes/uenpfeifa_tier_1'
POT = f'{M3}/Old_Metal_Pot_ufljdc2fa/High/ufljdc2fa_tier_1/StaticMeshes/ufljdc2fa_LOD0_TIER1_000'
POT_HANDLE = f'{M3}/Old_Metal_Pot_ufljdc2fa/High/ufljdc2fa_tier_1/StaticMeshes/ufljdc2fa_LOD0_TIER1_001'
TRIPOD = '/Game/Polyana/Props/Campfire/SM_Tripod'
FIRE = '/Game/Polyana/FX/NS_Campfire_Fluid'
FLICKER = '/Game/Polyana/FX/M_LF_FireFlicker'
LOGS = '/Game/Polyana/Props/Campfire/SM_FireLogs'
GAS_MI = '/Game/Polyana/FX/MI_Campfire_Gas'
FIRE_SIZE = (90, 90, 150)       # домен сетки, см: огонь не выходит за него
POT_Z = 30.0                    # дно котелка над землёй, см (крюк треноги ~56 см)
FOLDER = 'Campfire'


def _flicker_material():
    """Световая функция: неровное мерцание огня (две синусоиды и шум по времени)."""
    lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
    if lib.does_asset_exist(FLICKER):
        return unreal.load_asset(FLICKER)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(FLICKER.rsplit('/', 1)[1], FLICKER.rsplit('/', 1)[0],
                                                                 unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    t = mel.create_material_expression(m, unreal.MaterialExpressionTime, -900, 0)
    def mul(a, k, y):
        e = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -700, y)
        e.set_editor_property('const_b', k); mel.connect_material_expressions(a, '', e, 'A'); return e
    def sine(a, y):
        e = mel.create_material_expression(m, unreal.MaterialExpressionSine, -550, y)
        mel.connect_material_expressions(a, '', e, ''); return e
    s1 = sine(mul(t, 1.7, -100), -100); s2 = sine(mul(t, 4.3, 0), 0); s3 = sine(mul(t, 11.0, 100), 100)
    add = mel.create_material_expression(m, unreal.MaterialExpressionAdd, -400, -50)
    mel.connect_material_expressions(s1, '', add, 'A'); mel.connect_material_expressions(s2, '', add, 'B')
    add2 = mel.create_material_expression(m, unreal.MaterialExpressionAdd, -300, 0)
    mel.connect_material_expressions(add, '', add2, 'A')
    s3m = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 100)
    s3m.set_editor_property('const_b', 0.5); mel.connect_material_expressions(s3, '', s3m, 'A')
    mel.connect_material_expressions(s3m, '', add2, 'B')
    # 0.8 + 0.08 * (s1 + s2 + 0.5 s3)  → 0.6…1.0
    sc = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 0)
    sc.set_editor_property('const_b', 0.08); mel.connect_material_expressions(add2, '', sc, 'A')
    bias = mel.create_material_expression(m, unreal.MaterialExpressionAdd, -100, 0)
    bias.set_editor_property('const_b', 0.8); mel.connect_material_expressions(sc, '', bias, 'A')
    mel.connect_material_property(bias, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); lib.save_loaded_asset(m, False)
    return m


def _spawn(sub, asset, loc, rot=(0, 0, 0), label=None, scale=None):
    a = sub.spawn_actor_from_object(unreal.load_asset(asset), unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if scale: a.set_actor_scale3d(unreal.Vector(*scale))
    if label: a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    return a


def build():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if str(a.get_folder_path()) == FOLDER:
            sub.destroy_actor(a)
    # вечер: низкое тёплое солнце, слабое небо
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        n = a.get_class().get_name()
        if n == 'DirectionalLight':
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=-5, yaw=-40), False)
            lc = a.get_component_by_class(unreal.DirectionalLightComponent)
            lc.set_intensity(1.2); lc.set_light_color(unreal.LinearColor(1.0, 0.62, 0.38, 1))
        if n == 'SkyLight':
            a.get_component_by_class(unreal.SkyLightComponent).set_intensity(0.35)
    _spawn(sub, CAMPFIRE, (0, 0, 0), label='Fire_Pit')
    _spawn(sub, TRIPOD, (0, 0, 0), label='Fire_Tripod')
    _spawn(sub, POT, (0, 0, POT_Z), label='Fire_Pot')
    # дужка котелка: деталь лежит плашмя — ставим дугой вверх, верх к крюку
    _spawn(sub, POT_HANDLE, (0, 7, POT_Z + 8), rot=(90, 0, 0), label='Fire_Pot_Handle')
    _spawn(sub, LOGS, (0, 0, 4), label='Fire_Logs')
    _spawn(sub, '/Game/Polyana/Props/Campfire/SM_Coals', (0, 0, 2), label='Fire_Coals')
    _spawn(sub, '/Game/Polyana/FX/NS_Campfire_Sparks', (0, 0, 12), label='Fire_Sparks')
    fx = sub.spawn_actor_from_object(unreal.load_asset(FIRE), unreal.Vector(0, 0, 4), unreal.Rotator(0, 0, 0))
    fx.set_actor_label('Fire_Fluid'); fx.set_folder_path(FOLDER)
    c = fx.get_component_by_class(unreal.NiagaraComponent)
    c.set_variable_vec3('WorldSpaceSize', unreal.Vector(*FIRE_SIZE)); c.set_variable_int('ResolutionMaxAxis', 224)
    c.set_variable_bool('DrawBounds', False)
    unreal.NiagaraFunctionLibrary.override_system_user_variable_static_mesh(c, 'StaticMesh', unreal.load_asset(LOGS))
    light = sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(0, 0, 55))   # не внутри поленьев: пересвет
    light.set_actor_label('Fire_Light'); light.set_folder_path(FOLDER)
    pl = light.get_component_by_class(unreal.PointLightComponent)
    pl.set_intensity(6.0); pl.set_light_color(unreal.LinearColor(1.0, 0.45, 0.15, 1))
    pl.set_attenuation_radius(900.0); pl.set_editor_property('source_radius', 25.0)
    pl.set_editor_property('light_function_material', _flicker_material())
    cam = sub.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(470, -235, 135),
                                     unreal.Rotator(roll=0, pitch=-9, yaw=153))
    cam.set_actor_label('Cine_Fire'); cam.set_folder_path(FOLDER)
    cc = cam.get_cine_camera_component(); cc.set_editor_property('current_focal_length', 40.0)
    # ручная экспозиция: автоэкспозиция «гуляет» от яркости огня
    pp = cc.get_editor_property('post_process_settings')
    pp.set_editor_property('override_auto_exposure_method', True); pp.set_editor_property('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL)
    pp.set_editor_property('override_auto_exposure_apply_physical_camera_exposure', True); pp.set_editor_property('auto_exposure_apply_physical_camera_exposure', False)
    pp.set_editor_property('override_auto_exposure_bias', True); pp.set_editor_property('auto_exposure_bias', 3.0)
    cc.set_editor_property('post_process_settings', pp)
    fs = cc.get_editor_property('focus_settings'); fs.set_editor_property('focus_method', unreal.CameraFocusMethod.DISABLE)
    cc.set_editor_property('focus_settings', fs)
    _sequence(cam)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    print('FIRE_TEST built')
    return fx


def _sequence(cam):
    lib = unreal.EditorAssetLibrary
    P = '/Game/Polyana/Cinematics/LS_FireTest'
    if lib.does_asset_exist(P):
        lib.delete_asset(P)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset('LS_FireTest', '/Game/Polyana/Cinematics',
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(30, 1)); seq.set_playback_start(0); seq.set_playback_end(150)
    b = seq.add_possessable(cam)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    sec = cut.add_section(); sec.set_range(0, 150)
    sec.set_camera_binding_id(seq.get_binding_id(b))
    lib.save_loaded_asset(seq, False)


def tune_fire():
    """Копия шаблона огня, свой материал объёма, параметры источника. Нужен ProgrammaticToolset (execute_tool) или вызовы
    NiagaraToolset_System из MCP; здесь — то, что делается из Python, остальное печатается списком вызовов."""
    lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
    if not lib.does_asset_exist(FIRE):
        lib.duplicate_asset('/NiagaraFluids/Templates/Gas/3D/Systems/Grid3D_Gas_Fire', FIRE)
    mi = unreal.load_asset(GAS_MI) if lib.does_asset_exist(GAS_MI) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        GAS_MI.rsplit('/', 1)[1], GAS_MI.rsplit('/', 1)[0], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', unreal.load_asset('/NiagaraFluids/Materials/Grid3D/Instances/MI_3DGas_Base'))
    mel.set_material_instance_scalar_parameter_value(mi, 'FireGain', 0.01)
    mel.set_material_instance_vector_parameter_value(mi, 'Fire Color', unreal.LinearColor(1.0, 0.6, 0.3, 0))
    mel.set_material_instance_vector_parameter_value(mi, 'Smoke Color', unreal.LinearColor(0.12, 0.11, 0.1, 0))
    lib.save_loaded_asset(mi, False)
    # Поленья — источник частиц: CPU access через подсистему (с пересборкой меша).
    # Простая set_editor_property('allow_cpu_access') без пересборки уронила редактор при старте рендера (08.12).
    sm = unreal.load_asset(LOGS)
    ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ses.set_allow_cpu_access(sm, False); ses.set_allow_cpu_access(sm, True)
    lib.save_loaded_asset(sm, False)
    sysr = {'refPath': FIRE + '.' + FIRE.rsplit('/', 1)[1]}
    f = lambda v: {'struct': {'refPath': '/Script/Niagara.NiagaraFloat'}, 'value': {'value': v}}
    src = {'system': sysr, 'emitterName': 'ParticleSourceEmitter', 'scriptName': 'ParticleUpdateScript', 'moduleName': 'SetFluidSourceAttributes'}
    calls = [
        ('NiagaraToolsets.NiagaraToolset_System.SetRendererData',
         {'renderer': {'system': sysr, 'emitterName': 'Grid3D_Gas_Master_Emitter', 'rendererIndex': 1},
          'rendererData': {'propertyValues': json.dumps({'Material': {'refPath': GAS_MI + '.' + GAS_MI.rsplit('/', 1)[1]}})}}),
        ('NiagaraToolsets.NiagaraToolset_System.SetStackInputData',
         {'stackInputRef': {'system': sysr, 'emitterName': 'ParticleSourceEmitter', 'scriptName': 'EmitterUpdateScript',
                            'moduleName': 'SpawnRate', 'inputNameStack': ['SpawnRate']}, 'inputData': f(16000)}),
        ('NiagaraToolsets.NiagaraToolset_System.SetStackInputData', {'stackInputRef': dict(src, inputNameStack=['Temperature', 'B']), 'inputData': f(0.4)}),
        ('NiagaraToolsets.NiagaraToolset_System.SetStackInputData', {'stackInputRef': dict(src, inputNameStack=['Radius', 'B']), 'inputData': f(0.5)}),
    ]
    for name, args in calls:
        print(name, json.dumps(args, ensure_ascii=False))
    return calls
