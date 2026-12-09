# gf_far.py — дальний фон «Великого леса» (L_TerrainTest): этап 1 — небо и воздух, пробные камеры с высоты.
# 09.12.2026.
#
#   import gf_far as FAR
#   FAR.backup()        — записать текущие настройки неба/тумана/солнца/облаков в _far_sky_backup.json (один раз)
#   FAR.restore()       — вернуть всё из копии (и купол SM_SkySphere из слоя DL_OldSky)
#   FAR.temp_ground()   — временная земля-кольцо до 30 км (слой DL_Far), пока нет настоящей дальней земли (этап 2)
#   FAR.cams()          — пробные камеры Cine_Far_A/B (70 м над болотом) + секвенция LS_Far_Test (3 плана)
#   FAR.sky(**kw)       — настройки этапа 1 (облака, тени облаков, воздушная перспектива, туман)
#   FAR.old_sky(False)  — убрать купол SM_SkySphere в выгруженный слой DL_OldSky (True — вернуть)
#   FAR.render(tag)     — рендер MRQ LS_Far_Test 1280×720 → C:/Polyana/Renders/FarTest/<tag>, PNG
#   FAR.collect(tag)    — последние кадры каждого плана → C:/Polyana/Export/_preview/far_<tag>_<план>.png
#
# Оси: +X север, +Y восток, см. Солнце (закат) — с запада–северо-запада, 2,5° над горизонтом.
import json, math, os, shutil
import unreal

LEVEL = '/Game/Polyana/Maps/L_TerrainTest'
SEQ = '/Game/Polyana/Cinematics/LS_Far_Test'
BACKUP = 'C:/Polyana/Unreal/Polyana/Saved/Scripts/_far_sky_backup.json'
FAR_DL = '/Game/Polyana/DataLayers/DL_Far'
OLD_DL = '/Game/Polyana/DataLayers/DL_OldSky'
CLOUD_SRC = '/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst'
CLOUD_MI = '/Game/Polyana/Sky/MI_GF_Clouds'
GROUND_M = '/Game/Polyana/Sky/M_Far_Ground'
OUT = 'C:/Polyana/Renders/FarTest'
PREVIEW = 'C:/Polyana/Export/_preview'

# пробные камеры: (имя, x, y, высота над водой болота, yaw, pitch, мм)
HIGH = 7000.0
CAMS = [('Cine_Far_Open', 14571.0, -10656.0, 11125.0, 140.0, -3.5, 24.0),  # первый кадр ролика (v4c, 110 м над стоянкой)
        ('Cine_Far_A', 0.0, 2200.0, HIGH, 135.0, -9.0, 24.0),     # на юго-восток: гора будет тут (по солнцу сзади)
        ('Cine_Far_B', 0.0, 2200.0, HIGH, 292.0, -7.0, 24.0),     # против солнца
        ]  # Cine_Far_C (со 120 м на стоянку, шов участка) снят 09.12
GROUND_SHOT = 'Cine_GF_Wide'                                      # общий план стоянки с земли — для сравнения
SHOT_LEN = 12                                                     # кадров на план

PROPS = {
    'SkyAtmosphereComponent': ['aerial_pespective_view_distance_scale', 'aerial_perspective_start_depth',
                               'mie_scattering_scale', 'mie_absorption_scale', 'mie_anisotropy',
                               'mie_exponential_distribution', 'rayleigh_scattering_scale', 'height_fog_contribution',
                               'multi_scattering_factor'],
    'VolumetricCloudComponent': ['layer_bottom_altitude', 'layer_height', 'material', 'tracing_start_max_distance',
                                 'tracing_max_distance', 'shadow_tracing_distance', 'view_sample_count_scale',
                                 'shadow_view_sample_count_scale', 'sky_light_cloud_bottom_occlusion',
                                 'ground_albedo'],
    'ExponentialHeightFogComponent': ['fog_density', 'fog_height_falloff', 'start_distance', 'fog_max_opacity',
                                      'enable_volumetric_fog', 'volumetric_fog_distance',
                                      'volumetric_fog_scattering_distribution', 'volumetric_fog_extinction_scale',
                                      'fog_cutoff_distance'],
    'DirectionalLightComponent': ['cast_cloud_shadows', 'cloud_shadow_strength', 'cloud_shadow_on_atmosphere_strength',
                                  'cloud_shadow_on_surface_strength', 'cloud_shadow_depth_bias',
                                  'cloud_shadow_extent', 'cloud_shadow_map_resolution_scale',
                                  'cloud_shadow_ray_sample_count_scale', 'cast_shadows_on_clouds',
                                  'per_pixel_atmosphere_transmittance', 'cast_shadows_on_atmosphere'],
    'SkyLightComponent': ['intensity', 'real_time_capture', 'cloud_ambient_occlusion', 'cloud_ambient_occlusion_strength',
                          'lower_hemisphere_is_black'],
}


# ---------------- общее ----------------

def _acts():
    return {a.get_actor_label(): a for a in unreal.EditorLevelLibrary.get_all_level_actors()}


def _comps():
    """{имя класса компонента: компонент} для неба, облаков, тумана, солнца, SkyLight."""
    out = {}
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() in ('SkyAtmosphere', 'VolumetricCloud', 'ExponentialHeightFog', 'DirectionalLight',
                                         'SkyLight'):
            for c in a.get_components_by_class(unreal.ActorComponent):
                k = c.get_class().get_name()
                if k in PROPS:
                    out[k] = c
    return out


def _enc(v):
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    if isinstance(v, unreal.LinearColor):
        return {'_lc': [v.r, v.g, v.b, v.a]}
    if isinstance(v, unreal.Color):
        return {'_c': [v.r, v.g, v.b, v.a]}
    if isinstance(v, unreal.EnumBase):
        return {'_enum': type(v).__name__, 'name': v.name}
    if isinstance(v, unreal.Object):
        return {'_obj': v.get_path_name()}
    return {'_repr': repr(v)}


def _dec(v):
    if isinstance(v, dict):
        if '_lc' in v:
            return unreal.LinearColor(*v['_lc'])
        if '_c' in v:
            r, g, b, a = v['_c']
            return unreal.Color(r=r, g=g, b=b, a=a)
        if '_enum' in v:
            return getattr(getattr(unreal, v['_enum']), v['name'])
        if '_obj' in v:
            return unreal.load_object(None, v['_obj'])
        return None
    return v


def backup(force=False):
    if os.path.exists(BACKUP) and not force:
        print('backup exists:', BACKUP)
        return BACKUP
    data = {}
    for k, c in _comps().items():
        d = {}
        for p in PROPS[k]:
            try:
                d[p] = _enc(c.get_editor_property(p))
            except Exception as e:
                d[p] = {'_err': str(e)}
        data[k] = d
    with open(BACKUP, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print('backup ->', BACKUP)
    return BACKUP


def _set(c, p, v):
    c.modify()
    c.set_editor_property(p, v)


def restore():
    data = json.load(open(BACKUP, encoding='utf-8'))
    cs = _comps()
    for k, d in data.items():
        c = cs.get(k)
        if not c:
            continue
        for p, v in d.items():
            dv = _dec(v)
            if isinstance(v, dict) and ('_err' in v or '_repr' in v):
                continue
            try:
                _set(c, p, dv)
            except Exception as e:
                print('! restore', k, p, e)
    old_sky(True)
    print('restored')


def _dl(path):
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    asset = unreal.load_asset(path)
    for d in dls.get_all_data_layers():
        try:
            if d.get_editor_property('data_layer_asset') == asset:
                return d
        except Exception:
            pass
    return None


def _to_layer(actors, path, remove_others=True):
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    inst = _dl(path)
    if remove_others:
        for d in dls.get_all_data_layers():
            if d != inst:
                dls.remove_actors_from_data_layer(actors, d)
    if inst is not None:
        dls.add_actors_to_data_layer(actors, inst)


def old_sky(on):
    """Купол SM_SkySphere (из шаблона, радиус 16 км) рисует небо поверх Sky Atmosphere и закрыл бы гору дальше 16 км.
    on=False — в выгруженный слой DL_OldSky (в редакторе скрыт), on=True — обратно, без слоя."""
    a = _acts().get('SM_SkySphere')
    if a is None:
        print('no SM_SkySphere'); return
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    inst = _dl(OLD_DL)
    if on:
        dls.remove_actors_from_data_layer([a], inst)
        a.set_is_temporarily_hidden_in_editor(False)
    else:
        dls.add_actors_to_data_layer([a], inst)
        dls.set_data_layer_visibility(inst, False)
    print('SM_SkySphere', 'on' if on else 'off (DL_OldSky)')


# ---------------- материалы ----------------

def _ground_material():
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(GROUND_M):
        return unreal.load_asset(GROUND_M)
    MEL = unreal.MaterialEditingLibrary
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(GROUND_M.split('/')[-1], GROUND_M.rsplit('/', 1)[0],
                                                                 unreal.Material, unreal.MaterialFactoryNew())
    bc = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0)
    bc.set_editor_property('parameter_name', 'BaseColor')
    bc.set_editor_property('default_value', unreal.LinearColor(0.028, 0.040, 0.022, 1))   # хвойный лес сверху
    ro = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 200)
    ro.set_editor_property('parameter_name', 'Roughness'); ro.set_editor_property('default_value', 0.85)
    MEL.connect_material_property(bc, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def cloud_material():
    """Своя копия облаков движка: правим её, движок не трогаем."""
    lib = unreal.EditorAssetLibrary
    if not lib.does_asset_exist(CLOUD_MI):
        lib.duplicate_asset(CLOUD_SRC, CLOUD_MI)
    return unreal.load_asset(CLOUD_MI)


# ---------------- временная земля ----------------

def temp_ground(z=-150.0, inner=4000.0, outer=3000000.0):
    """Кольцо из 4 плоскостей вокруг участка (|x|,|y| < inner не закрыто — там Mesh Terrain и болото)."""
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for k in list(acts):
        if k.startswith('Far_TempGround'):
            eas.destroy_actor(acts[k])
    mesh = unreal.load_asset('/Engine/BasicShapes/Plane')
    mat = _ground_material()
    rects = [('N', inner, outer, -outer, outer), ('S', -outer, -inner, -outer, outer),
             ('E', -inner, inner, inner, outer), ('W', -inner, inner, -outer, -inner)]
    made = []
    for nm, x0, x1, y0, y1 in rects:
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, z))
        a.set_actor_label('Far_TempGround_' + nm); a.set_folder_path('Far')
        a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, 1.0))
        c = a.static_mesh_component
        c.set_static_mesh(mesh); c.set_material(0, mat)
        c.set_editor_property('cast_shadow', False)
        try:
            a.set_editor_property('is_spatially_loaded', False)
        except Exception as e:
            print('! spatially', e)
        made.append(a)
    _to_layer(made, FAR_DL)
    print('temp ground', [a.get_actor_label() for a in made])
    return made


# ---------------- камеры и секвенция ----------------

def cams():
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    wide = acts.get(GROUND_SHOT)
    made = []
    for nm, x, y, h, yaw, pitch, fl in CAMS:
        if nm in acts:
            eas.destroy_actor(acts[nm])
        a = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(x, y, -125.0 + h),
                                       unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
        a.set_actor_label(nm); a.set_folder_path('_Cine')
        cc = a.get_cine_camera_component()
        if wide:
            cc.set_editor_property('post_process_settings',
                                   wide.get_cine_camera_component().get_editor_property('post_process_settings'))
        cc.set_editor_property('current_focal_length', fl)
        cc.set_editor_property('current_aperture', 8.0)
        fs = cc.get_editor_property('focus_settings')
        fs.set_editor_property('focus_method', unreal.CameraFocusMethod.DISABLE)
        cc.set_editor_property('focus_settings', fs)
        made.append(a)
    shots = made + ([wide] if wide else [])
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(SEQ):
        lib.delete_asset(SEQ)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(SEQ.split('/')[-1], SEQ.rsplit('/', 1)[0],
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    end = SHOT_LEN * len(shots)
    seq.set_display_rate(unreal.FrameRate(30, 1)); seq.set_playback_start(0); seq.set_playback_end(end)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    for i, a in enumerate(shots):
        b = seq.add_possessable(a)
        cs = cut.add_section(); cs.set_range(i * SHOT_LEN, (i + 1) * SHOT_LEN)
        cs.set_camera_binding_id(seq.get_binding_id(b))
    lib.save_loaded_asset(seq, False)
    print('LS_Far_Test:', [a.get_actor_label() for a in shots], end, 'frames')
    return seq


# ---------------- этап 1: небо и воздух ----------------

SKY = dict(
    # облака: ниже и кучевее, чем по умолчанию (5 + 10 км) — нижняя кромка 1,6 км, слой 4 км
    cloud_bottom=1.6, cloud_height=4.0, coverage=-0.05, density=0.008, wind=(1.0, 0.35),
    # тени облаков на земле и в воздухе
    cloud_shadows=True, cloud_shadow_strength=0.9,
    # воздушная перспектива: дали «толще», дымка с высоты
    ap_scale=1.6, mie=0.010, mie_exp=1.2,
    # высотный туман: у земли плотность прежняя (её ставит пресет света), но слой тоньше — спадает вдвое за ~10 м,
    # а не за ~50 м (falloff 0.2): с высоты дали не тонут в тумане, у стоянки почти без изменений. Объёмный — свет в дымке
    fog_falloff=1.0, volumetric=True, vol_dist=8000.0,
    # 09.12 (этап 2): основание тумана — на уровне стоянки (было −68,5 м). Плотность растёт вниз экспоненциально:
    # долина реки (−56 м) при спаде 1,0 стала бы молоком. Спад 0,4 — вдвое за ~25 м
    fog_z=0.0,
    # 09.12 (облака): форма облаков. scale — размер узора облачности, км (движок 256 — на 40 км почти ровно,
    # отсюда пелена). Остальное None = не трогать значение материала: cloud_type (вектор Layout_CloudType),
    # noise (Noise_Strength), bias (Noise_Bias), albedo (Cloud_AlbedoColor), profile (текстура профиля высоты)
    scale=256.0, cloud_type=None, noise=None, bias=None, albedo=None, profile=None,
    # карта теней облаков: охват (км) и разрешение; длина трассировки тени сквозь слой (км)
    shadow_extent=150.0, shadow_res=1.0, shadow_trace=15.0,
)


def sky(**kw):
    s = dict(SKY); s.update(kw)
    backup()
    cs = _comps()
    cl = cs['VolumetricCloudComponent']
    mi = cloud_material()
    MEL = unreal.MaterialEditingLibrary
    MEL.set_material_instance_scalar_parameter_value(mi, 'Cloud_GlobalCoverage', s['coverage'])
    MEL.set_material_instance_scalar_parameter_value(mi, 'Cloud_GlobalDensity', s['density'])
    MEL.set_material_instance_scalar_parameter_value(mi, 'Layout_CloudGlobalScale', s['scale'])
    for key, par in (('cloud_type', 'Layout_CloudType'), ('noise', 'Noise_Strength'), ('bias', 'Noise_Bias'),
                     ('albedo', 'Cloud_AlbedoColor')):
        if s.get(key) is not None:
            MEL.set_material_instance_vector_parameter_value(mi, par, unreal.LinearColor(*s[key]))
    if s.get('profile'):
        MEL.set_material_instance_texture_parameter_value(mi, 'Layout_CloudHeightProfile', unreal.load_asset(s['profile']))
    wc = MEL.get_material_instance_vector_parameter_value(mi, 'Layout_WindControls')
    MEL.set_material_instance_vector_parameter_value(mi, 'Layout_WindControls',
                                                     unreal.LinearColor(s['wind'][0], s['wind'][1], wc.b, wc.a))
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    _set(cl, 'material', mi)
    _set(cl, 'layer_bottom_altitude', s['cloud_bottom'])
    _set(cl, 'layer_height', s['cloud_height'])
    sun = cs['DirectionalLightComponent']
    _set(sun, 'cast_cloud_shadows', s['cloud_shadows'])
    _set(sun, 'cloud_shadow_strength', s['cloud_shadow_strength'])
    _set(sun, 'cloud_shadow_on_surface_strength', 1.0)
    _set(sun, 'cloud_shadow_extent', s['shadow_extent'])
    _set(sun, 'cloud_shadow_map_resolution_scale', s['shadow_res'])
    _set(cl, 'shadow_tracing_distance', s['shadow_trace'])
    _set(sun, 'cloud_shadow_on_atmosphere_strength', 1.0)
    _set(sun, 'cast_shadows_on_clouds', True)
    _set(sun, 'per_pixel_atmosphere_transmittance', True)
    at = cs['SkyAtmosphereComponent']
    _set(at, 'aerial_pespective_view_distance_scale', s['ap_scale'])
    _set(at, 'mie_scattering_scale', s['mie'])
    _set(at, 'mie_exponential_distribution', s['mie_exp'])
    fog = cs['ExponentialHeightFogComponent']
    _set(fog, 'fog_height_falloff', s['fog_falloff'])
    fa = fog.get_owner(); fa.modify()
    loc = fa.get_actor_location(); fa.set_actor_location(unreal.Vector(loc.x, loc.y, s['fog_z'] * 100.0), False, False)
    _set(fog, 'enable_volumetric_fog', s['volumetric'])
    _set(fog, 'volumetric_fog_distance', s['vol_dist'])
    sl = cs['SkyLightComponent']
    try:
        _set(sl, 'cloud_ambient_occlusion', True)
    except Exception as e:
        print('! skylight cloud AO', e)
    print('sky', s)
    return s


def state():
    cs = _comps()
    for k, c in cs.items():
        print('==', k)
        for p in PROPS[k]:
            try:
                print('  ', p, c.get_editor_property(p))
            except Exception as e:
                print('  ', p, '?', e)


# ---------------- свет ----------------
# день и закат — как в gf_fire_shot.LIGHT; «золотой час» — солнце на ~9°, предложение для всего ролика 1
LIGHTS = {
    'day': dict(pitch=-40.0, yaw=110.0, lux=10.0, kelvin=5800.0, sky=1.0, fog=0.006),
    'golden': dict(pitch=-9.0, yaw=110.0, lux=7.0, kelvin=4300.0, sky=0.8, fog=0.015),
    'sunset': dict(pitch=-2.5, yaw=110.0, lux=4.0, kelvin=3800.0, sky=0.6, fog=0.03),
}


def light(mode, **kw):
    v = dict(LIGHTS[mode]); v.update(kw)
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
    print('light', mode, v)


# «золотой час» ролика 1 — принятые значения (09.12): воздух g7, облака c4 (кучевые «хорошей погоды»),
# тени облаков на лесу — light function (gf_cloudshadow, c11)
GOLDEN_SKY = dict(coverage=-0.33, density=0.06, fog_falloff=0.3, fog_z=0.0, scale=48.0)
GOLDEN_LIGHT = dict(fog=0.004)
GOLDEN_CS = dict(tile=250000.0, stretch=0.5, coverage=0.45)


def golden(cloud_shadows=True):
    import gf_cloudshadow as CS
    sky(**GOLDEN_SKY)
    light('golden', **GOLDEN_LIGHT)
    CS.apply(on=cloud_shadows, **GOLDEN_CS)   # после light(): SunDir берётся из поворота солнца


# ---------------- рендер ----------------

def render(tag, w=1280, h=720, spatial=2, warmup=60):
    import luzhok_render as R
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    d = OUT + '/' + tag
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    return R.render(seq=SEQ, out_dir=d, w=w, h=h, temporal=2, spatial=spatial, warmup=warmup, mp4=False, png=True,
                    level=LEVEL)


def collect(tag):
    d = OUT + '/' + tag
    files = sorted(f for f in os.listdir(d) if f.endswith('.png'))
    os.makedirs(PREVIEW, exist_ok=True)
    out = []
    names = [c[0] for c in CAMS] + [GROUND_SHOT]
    for i, nm in enumerate(names):
        fr = (i + 1) * SHOT_LEN - 1
        cand = [f for f in files if f.endswith('.%04d.png' % fr)]
        if cand:
            dst = '%s/far_%s_%s.png' % (PREVIEW, tag, nm.replace('Cine_', ''))
            shutil.copy2(d + '/' + cand[0], dst)
            out.append(dst)
    print(len(files), 'frames;', out)
    return out


# ---------------- этап 2: дальняя земля и река ----------------
# Файлы — генератор gen_far_ground.py (облако, numpy): C:/Polyana/Export/Far/far_ground.obj, far_river.obj, far_mask.png.
# Координаты файла = координаты Unreal (см). Маска: строка 0 = +X (север), столбец 0 = −Y (запад), ±40 км.
FAR_SRC = 'C:/Polyana/Export/Far'
FAR_DIR = '/Game/Polyana/Far'
MASK_HALF = 4000000.0                         # см
RIVER_M = '/Game/Polyana/Sky/M_Far_River'


def _import(path, dest, name):
    t = unreal.AssetImportTask()
    t.filename = path; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return [p for p in t.get_editor_property('imported_object_paths')]


def _expr(m, cls, x, y, **props):
    e = unreal.MaterialEditingLibrary.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def far_ground_material():
    """M_Far_Ground: лес (тёмная хвоя с пятнами) и пойма-луг по маске T_Far_Mask (R) в мировых XY."""
    MEL = unreal.MaterialEditingLibrary
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(GROUND_M):
        lib.delete_asset(GROUND_M)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(GROUND_M.split('/')[-1], GROUND_M.rsplit('/', 1)[0],
                                                                 unreal.Material, unreal.MaterialFactoryNew())
    mask = unreal.load_asset(FAR_DIR + '/T_Far_Mask')
    wp = _expr(m, unreal.MaterialExpressionWorldPosition, -1400, 0)
    # uv маски: u = (Y + H) / 2H, v = (H − X) / 2H
    mx = _expr(m, unreal.MaterialExpressionComponentMask, -1200, -60, r=True, g=False, b=False, a=False)
    my = _expr(m, unreal.MaterialExpressionComponentMask, -1200, 60, r=False, g=True, b=False, a=False)
    MEL.connect_material_expressions(wp, '', mx, ''); MEL.connect_material_expressions(wp, '', my, '')
    u = _expr(m, unreal.MaterialExpressionAdd, -1050, 60, const_b=MASK_HALF)
    MEL.connect_material_expressions(my, '', u, 'A')
    v = _expr(m, unreal.MaterialExpressionSubtract, -1050, -60, const_a=MASK_HALF)
    MEL.connect_material_expressions(mx, '', v, 'B')
    ap = _expr(m, unreal.MaterialExpressionAppendVector, -900, 0)
    MEL.connect_material_expressions(u, '', ap, 'A'); MEL.connect_material_expressions(v, '', ap, 'B')
    sc = _expr(m, unreal.MaterialExpressionDivide, -760, 0, const_b=2 * MASK_HALF)
    MEL.connect_material_expressions(ap, '', sc, 'A')
    ts = _expr(m, unreal.MaterialExpressionTextureSample, -600, 0, texture=mask,
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    MEL.connect_material_expressions(sc, '', ts, 'UVs')
    # пятна леса: шум в мировых координатах (две частоты)
    n1 = _expr(m, unreal.MaterialExpressionNoise, -900, 300, scale=0.0004, levels=4, output_min=0.0, output_max=1.0,
               noise_function=unreal.NoiseFunction.NOISEFUNCTION_VALUE_ALU)
    MEL.connect_material_expressions(wp, '', n1, 'Position')
    fA = _expr(m, unreal.MaterialExpressionVectorParameter, -600, 250, parameter_name='ForestA',
               default_value=unreal.LinearColor(0.009, 0.014, 0.008, 1))
    fB = _expr(m, unreal.MaterialExpressionVectorParameter, -600, 400, parameter_name='ForestB',
               default_value=unreal.LinearColor(0.018, 0.024, 0.012, 1))
    fl = _expr(m, unreal.MaterialExpressionLinearInterpolate, -350, 300)
    MEL.connect_material_expressions(fA, '', fl, 'A'); MEL.connect_material_expressions(fB, '', fl, 'B')
    MEL.connect_material_expressions(n1, '', fl, 'Alpha')
    md = _expr(m, unreal.MaterialExpressionVectorParameter, -350, 500, parameter_name='Meadow',
               default_value=unreal.LinearColor(0.035, 0.050, 0.022, 1))   # 09.12: темнее (было 0.10/0.11/0.05) — светлый луг сливался с рекой
    bc = _expr(m, unreal.MaterialExpressionLinearInterpolate, -150, 200)
    MEL.connect_material_expressions(fl, '', bc, 'A'); MEL.connect_material_expressions(md, '', bc, 'B')
    MEL.connect_material_expressions(ts, 'R', bc, 'Alpha')
    ro = _expr(m, unreal.MaterialExpressionScalarParameter, -150, 450, parameter_name='Roughness', default_value=1.0)
    MEL.connect_material_property(bc, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def far_river_material():
    MEL = unreal.MaterialEditingLibrary
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(RIVER_M):
        lib.delete_asset(RIVER_M)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(RIVER_M.split('/')[-1], RIVER_M.rsplit('/', 1)[0],
                                                                 unreal.Material, unreal.MaterialFactoryNew())
    bc = _expr(m, unreal.MaterialExpressionVectorParameter, -400, 0, parameter_name='BaseColor',
               default_value=unreal.LinearColor(0.006, 0.010, 0.010, 1))
    ro = _expr(m, unreal.MaterialExpressionScalarParameter, -400, 200, parameter_name='Roughness', default_value=0.06)
    sp = _expr(m, unreal.MaterialExpressionScalarParameter, -400, 300, parameter_name='Specular', default_value=0.5)
    m.set_editor_property('two_sided', True)   # 09.12: грани реки из OBJ смотрят вниз — с одной стороной реки не было видно вовсе
    MEL.connect_material_property(bc, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def import_far():
    """Меши и маска из C:/Polyana/Export/Far → /Game/Polyana/Far; акторы Far_Ground, Far_River (слой DL_Far)."""
    lib = unreal.EditorAssetLibrary
    out = {}
    out['mask'] = _import(FAR_SRC + '/far_mask.png', FAR_DIR, 'T_Far_Mask')
    tx = unreal.load_asset(FAR_DIR + '/T_Far_Mask')
    tx.set_editor_property('srgb', False)
    tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
    tx.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
    tx.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    lib.save_loaded_asset(tx, False)
    out['ground'] = _import(FAR_SRC + '/far_ground.obj', FAR_DIR, 'SM_Far_Ground')
    out['river'] = _import(FAR_SRC + '/far_river.obj', FAR_DIR, 'SM_Far_River')
    gm = far_ground_material(); rm = far_river_material()
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    made = []
    for nm, mesh, mat, nan in (('Far_Ground', 'SM_Far_Ground', gm, True), ('Far_River', 'SM_Far_River', rm, False)):
        sm = unreal.load_asset(FAR_DIR + '/' + mesh)
        ns = sm.get_editor_property('nanite_settings'); ns.enabled = nan
        sm.set_editor_property('nanite_settings', ns)
        sm.set_material(0, mat)
        lib.save_loaded_asset(sm, False)
        if nm in acts:
            eas.destroy_actor(acts[nm])
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
        a.set_actor_label(nm); a.set_folder_path('Far')
        c = a.static_mesh_component
        c.set_static_mesh(sm); c.set_material(0, mat)
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        try:
            a.set_editor_property('is_spatially_loaded', False)
        except Exception as e:
            print('! spatially', e)
        made.append(a)
    _to_layer(made, FAR_DL)
    for k in list(acts):
        if k.startswith('Far_TempGround'):
            eas.destroy_actor(acts[k])
    for a in made:
        o, e = a.get_actor_bounds(False)
        print(a.get_actor_label(), 'centre', [round(v) for v in (o.x, o.y, o.z)], 'ext', [round(v) for v in (e.x, e.y, e.z)])
    print(out)
    return made


# ---------------- этап 3: лес-ковёр ----------------
# Статичные копии Megaplants (Geometry Script из скелетных, Nanite с вокселизацией как у исходников):
# /Game/Polyana/Far/Trees/SM_Far_<Spruce_A..D, Pine_A..D>. Расстановка — gen_far_forest.py → far_forest.json.
TREES_DIR = '/Game/Polyana/Far/Trees'


def far_forest(path=FAR_SRC + '/far_forest.json', shadows=True, rt=False, max_dist=None):
    """Актор Far_Forest (слой DL_Far): по компоненту InstancedStaticMesh на породу, экземпляры из JSON.
    rt=False — не участвует в трассировке лучей: 09.12 с трассировкой 284 тыс. деревьев видеокарта упала
    на разогреве рендера (GPU crash, D3D12). max_dist (м) — ставить только ближе этого (для проб по шагам)."""
    data = json.load(open(path))
    if max_dist is not None:
        lim = (max_dist * 100.0) ** 2
        data = {k: [r for r in v if r[0] * r[0] + r[1] * r[1] < lim] for k, v in data.items()}
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if 'Far_Forest' in acts:
        eas.destroy_actor(acts['Far_Forest'])
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    a.set_actor_label('Far_Forest'); a.set_folder_path('Far')
    try:
        a.set_editor_property('is_spatially_loaded', False)
    except Exception as e:
        print('! spatially', e)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(a)[0]
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    total = 0
    for mesh, rows in data.items():
        sm = unreal.load_asset(TREES_DIR + '/SM_Far_' + mesh)
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root,
                                                                     new_class=unreal.InstancedStaticMeshComponent))
        c = BFL.get_object(BFL.get_data(h))
        sds.rename_subobject(h, unreal.Text('ISM_' + mesh))
        c.set_static_mesh(sm)
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        c.set_editor_property('cast_shadow', shadows)
        c.set_editor_property('visible_in_ray_tracing', rt)
        tr = [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0, pitch=0, yaw=yw),
                               scale=unreal.Vector(s, s, s)) for x, y, z, yw, s in rows]
        for i in range(0, len(tr), 20000):
            c.add_instances(tr[i:i + 20000], False, True)
        total += c.get_instance_count()
        print(mesh, c.get_instance_count())
    _to_layer([a], FAR_DL)
    print('Far_Forest', total)
    return a


# ---------------- этап 3 (v2): лес кольцами, скелетные экземпляры без ветра ----------------
# 09.12: статичная выгрузка PVE (и копия Geometry Script) в 5.8 теряет хвою — она в Nanite-сборке скелетного дерева
# (части SKM_Branch_*, SKM_Decoration_*). Поэтому дальний лес — InstancedSkinnedMesh из скелетных Megaplants
# (как GF_WindTrees у лагеря), без Transform Provider: стоит в исходной позе, ветра нет.
# Кольца — отдельные акторы и слои: включаются по отдельности (FAR.far()).
SKEL = {
    'Spruce_A': '/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_A',
    'Spruce_B': '/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_B',
    'Spruce_C': '/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_C',
    'Spruce_D': '/Game/Megaplant_Library/Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_D',
    'Pine_A': '/Game/Megaplant_Library/Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_A',
    'Pine_B': '/Game/Megaplant_Library/Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_B',
    'Pine_C': '/Game/Megaplant_Library/Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_C',
    'Pine_D': '/Game/Megaplant_Library/Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_D',
}
RINGS = [(1, 68.0, 500.0), (2, 500.0, 1500.0), (3, 1500.0, 3000.0), (4, 3000.0, 6000.0)]   # (номер, от м, до м)
RING_FILE = {4: 'far_forest4.json'}      # кольцо 4 — своя расстановка (gen_far_forest.py … ring4), реже, к 6 км на нет
RING_SHADOW = {4: False}                 # дальнее кольцо — без теней (виртуальные тени на 3–6 км не видны, а стоят)
RING_DL = '/Game/Polyana/DataLayers/DL_Far_Forest%d'


def _ensure_layer(path, state=unreal.DataLayerRuntimeState.ACTIVATED):
    lib = unreal.EditorAssetLibrary
    if not lib.does_asset_exist(path):
        lib.duplicate_asset('/Game/Polyana/DataLayers/DL_Palatka', path)
    inst = _dl(path)
    if inst is None:
        prm = unreal.DataLayerCreationParameters()
        prm.set_editor_property('data_layer_asset', unreal.load_asset(path))
        inst = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem).create_data_layer_instance(prm)
        inst.set_editor_property('initial_runtime_state', state)
    return inst


def far_forest_rings(rings=(1, 2, 3, 4), path=FAR_SRC + '/far_forest.json', shadows=True):
    """Far_Forest_<n> по кольцам RINGS: по компоненту InstancedSkinnedMesh на породу. Старый Far_Forest удаляется."""
    cache = {}

    def load(n):
        f = FAR_SRC + '/' + RING_FILE[n] if n in RING_FILE else path
        if f not in cache:
            cache[f] = json.load(open(f))
        return cache[f]
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if 'Far_Forest' in acts:
        eas.destroy_actor(acts['Far_Forest'])
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    out = {}
    for n, r0, r1 in RINGS:
        if n not in rings:
            continue
        lab = 'Far_Forest_%d' % n
        if lab in acts:
            eas.destroy_actor(acts[lab])
        a = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
        a.set_actor_label(lab); a.set_folder_path('Far')
        try:
            a.set_editor_property('is_spatially_loaded', False)
        except Exception as e:
            print('! spatially', e)
        root = sds.k2_gather_subobject_data_for_instance(a)[0]
        a0, a1 = (r0 * 100) ** 2, (r1 * 100) ** 2
        tot = 0
        for mesh, rows in load(n).items():
            sel = [rw for rw in rows if a0 <= rw[0] * rw[0] + rw[1] * rw[1] < a1]
            if not sel:
                continue
            h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root,
                                                                         new_class=unreal.InstancedSkinnedMeshComponent))
            c = BFL.get_object(BFL.get_data(h))
            c.set_skinned_asset_and_update(unreal.load_asset(SKEL[mesh]))
            c.set_editor_property('cast_shadow', shadows and RING_SHADOW.get(n, True))
            c.set_editor_property('visible_in_ray_tracing', False)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            tr = [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0, pitch=0, yaw=yw),
                                   scale=unreal.Vector(s, s, s)) for x, y, z, yw, s in sel]
            for i in range(0, len(tr), 20000):
                part = tr[i:i + 20000]
                c.add_instances(part, [0] * len(part), False, True)
            tot += len(tr)
        inst = _ensure_layer(RING_DL % n)
        _to_layer([a], RING_DL % n)
        out[lab] = tot
    print('rings', out)
    return out


def far(on=True, rings=(1, 2, 3, 4), ground=True):
    """Включить/выключить дальний фон: слой DL_Far (земля, река, гора) и кольца леса DL_Far_Forest<n>.
    Меняет и видимость в редакторе, и состояние для рендера (MRQ берёт initial_runtime_state)."""
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    st = unreal.DataLayerRuntimeState.ACTIVATED if on else unreal.DataLayerRuntimeState.UNLOADED
    paths = ([FAR_DL] if ground else []) + [RING_DL % n for n in rings]
    for p in paths:
        d = _dl(p)
        if d is None:
            continue
        d.set_editor_property('initial_runtime_state', st)
        dls.set_data_layer_visibility(d, on)
        try:
            dls.set_data_layer_is_loaded_in_editor(d, on, True)
        except Exception as e:
            print('! loaded in editor', p, e)
    print('far', 'on' if on else 'off', paths)


# ---------------- этап 4: далёкая гора ----------------
MOUNTAIN_M = '/Game/Polyana/Sky/M_Far_Mountain'
# снеговая линия в мировой Z (см) — с учётом кривизны: на 70 км опускание ~385 м, снег от ~2,6 км над уровнем → ~2,2 км
SNOW_Z, SNOW_BLEND, SNOW_SLOPE = 220000.0, 35000.0, 0.55


def far_mountain_material():
    MEL = unreal.MaterialEditingLibrary
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(MOUNTAIN_M):
        lib.delete_asset(MOUNTAIN_M)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(MOUNTAIN_M.split('/')[-1], MOUNTAIN_M.rsplit('/', 1)[0],
                                                                 unreal.Material, unreal.MaterialFactoryNew())
    wp = _expr(m, unreal.MaterialExpressionWorldPosition, -1500, 0)
    wz = _expr(m, unreal.MaterialExpressionComponentMask, -1300, 0, r=False, g=False, b=True, a=False)
    MEL.connect_material_expressions(wp, '', wz, '')
    nz = _expr(m, unreal.MaterialExpressionNoise, -1300, 200, scale=0.00002, levels=5, output_min=-1.0, output_max=1.0,
               noise_function=unreal.NoiseFunction.NOISEFUNCTION_VALUE_ALU)
    MEL.connect_material_expressions(wp, '', nz, 'Position')
    sl = _expr(m, unreal.MaterialExpressionScalarParameter, -1300, -150, parameter_name='SnowZ', default_value=SNOW_Z)
    sb = _expr(m, unreal.MaterialExpressionScalarParameter, -1300, -250, parameter_name='SnowBlend', default_value=SNOW_BLEND)
    nm = _expr(m, unreal.MaterialExpressionMultiply, -1100, 200)
    MEL.connect_material_expressions(nz, '', nm, 'A'); MEL.connect_material_expressions(sb, '', nm, 'B')
    z1 = _expr(m, unreal.MaterialExpressionAdd, -950, 0)
    MEL.connect_material_expressions(wz, '', z1, 'A'); MEL.connect_material_expressions(nm, '', z1, 'B')
    z2 = _expr(m, unreal.MaterialExpressionSubtract, -800, 0)
    MEL.connect_material_expressions(z1, '', z2, 'A'); MEL.connect_material_expressions(sl, '', z2, 'B')
    z3 = _expr(m, unreal.MaterialExpressionDivide, -650, 0)
    MEL.connect_material_expressions(z2, '', z3, 'A'); MEL.connect_material_expressions(sb, '', z3, 'B')
    hgt = _expr(m, unreal.MaterialExpressionSaturate, -500, 0)
    MEL.connect_material_expressions(z3, '', hgt, '')
    # крутизна: нормаль Z; снег держится, где положе
    vn = _expr(m, unreal.MaterialExpressionVertexNormalWS, -1100, 400)
    vz = _expr(m, unreal.MaterialExpressionComponentMask, -950, 400, r=False, g=False, b=True, a=False)
    MEL.connect_material_expressions(vn, '', vz, '')
    ss = _expr(m, unreal.MaterialExpressionScalarParameter, -950, 500, parameter_name='SnowSlope', default_value=SNOW_SLOPE)
    s1 = _expr(m, unreal.MaterialExpressionSubtract, -800, 400)
    MEL.connect_material_expressions(vz, '', s1, 'A'); MEL.connect_material_expressions(ss, '', s1, 'B')
    s2 = _expr(m, unreal.MaterialExpressionMultiply, -650, 400, const_b=6.0)
    MEL.connect_material_expressions(s1, '', s2, 'A')
    slope = _expr(m, unreal.MaterialExpressionSaturate, -500, 400)
    MEL.connect_material_expressions(s2, '', slope, '')
    snow = _expr(m, unreal.MaterialExpressionMultiply, -350, 200)
    MEL.connect_material_expressions(hgt, '', snow, 'A'); MEL.connect_material_expressions(slope, '', snow, 'B')
    rock = _expr(m, unreal.MaterialExpressionVectorParameter, -350, -200, parameter_name='Rock',
                 default_value=unreal.LinearColor(0.075, 0.072, 0.068, 1))
    low = _expr(m, unreal.MaterialExpressionVectorParameter, -350, -350, parameter_name='Forest',
                default_value=unreal.LinearColor(0.025, 0.035, 0.022, 1))
    sn = _expr(m, unreal.MaterialExpressionVectorParameter, -350, -50, parameter_name='Snow',
               default_value=unreal.LinearColor(0.80, 0.82, 0.86, 1))
    # подножие — лес до ~1,2 км над уровнем (в мировой Z ~0,8 км)
    fz = _expr(m, unreal.MaterialExpressionScalarParameter, -650, -450, parameter_name='ForestZ', default_value=80000.0)
    f1 = _expr(m, unreal.MaterialExpressionSubtract, -500, -450)
    MEL.connect_material_expressions(z1, '', f1, 'A'); MEL.connect_material_expressions(fz, '', f1, 'B')
    f2 = _expr(m, unreal.MaterialExpressionDivide, -400, -450, const_b=30000.0)
    MEL.connect_material_expressions(f1, '', f2, 'A')
    fs = _expr(m, unreal.MaterialExpressionSaturate, -300, -450)
    MEL.connect_material_expressions(f2, '', fs, '')
    c1 = _expr(m, unreal.MaterialExpressionLinearInterpolate, -150, -300)
    MEL.connect_material_expressions(low, '', c1, 'A'); MEL.connect_material_expressions(rock, '', c1, 'B')
    MEL.connect_material_expressions(fs, '', c1, 'Alpha')
    c2 = _expr(m, unreal.MaterialExpressionLinearInterpolate, 0, -100)
    MEL.connect_material_expressions(c1, '', c2, 'A'); MEL.connect_material_expressions(sn, '', c2, 'B')
    MEL.connect_material_expressions(snow, '', c2, 'Alpha')
    ro = _expr(m, unreal.MaterialExpressionScalarParameter, 0, 150, parameter_name='Roughness', default_value=0.75)
    MEL.connect_material_property(c2, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def import_mountain():
    lib = unreal.EditorAssetLibrary
    _import(FAR_SRC + '/far_mountain.obj', FAR_DIR, 'SM_Far_Mountain')
    mat = far_mountain_material()
    sm = unreal.load_asset(FAR_DIR + '/SM_Far_Mountain')
    ns = sm.get_editor_property('nanite_settings'); ns.enabled = True
    sm.set_editor_property('nanite_settings', ns)
    sm.set_material(0, mat)
    lib.save_loaded_asset(sm, False)
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if 'Far_Mountain' in acts:
        eas.destroy_actor(acts['Far_Mountain'])
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    a.set_actor_label('Far_Mountain'); a.set_folder_path('Far')
    a.set_actor_scale3d(unreal.Vector(1, -1, 1))          # импорт OBJ зеркалит Y
    c = a.static_mesh_component
    c.set_static_mesh(sm); c.set_material(0, mat)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property('visible_in_ray_tracing', False)
    try:
        a.set_editor_property('is_spatially_loaded', False)
    except Exception as e:
        print('! spatially', e)
    _to_layer([a], FAR_DL)
    o, e = a.get_actor_bounds(False)
    print('Far_Mountain centre km', round(o.x / 1e5, 1), round(o.y / 1e5, 1), 'top m', round((o.z + e.z) / 100))
    return a


# ---------------- хребет выше (09.12, gen_far_ridge.py) ----------------
# Отдельный меш поверх дальней земли: +150/260/380 м к грядам 13–21 км, седловина на азимуте горы.
# Материал — экземпляр горного без снега. Снять: ridge(False).
MOUNTAIN_MI = '/Game/Polyana/Sky/MI_Far_Mountain'
RIDGE_MI = '/Game/Polyana/Sky/MI_Far_Ridge'
MOUNTAIN_SNOW = dict(SnowZ=160000.0, SnowSlope=0.35)


def _mi(path, parent, scal=None, vec=None):
    lib = unreal.EditorAssetLibrary
    if not lib.does_asset_exist(path):
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(path.split('/')[-1], path.rsplit('/', 1)[0],
                                                                     unreal.MaterialInstanceConstant,
                                                                     unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property('parent', unreal.load_asset(parent))
    mi = unreal.load_asset(path)
    MEL = unreal.MaterialEditingLibrary
    for k, v in (scal or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    lib.save_loaded_asset(mi, False)
    return mi


def import_ridge(forest_z=55000.0):
    lib = unreal.EditorAssetLibrary
    _import(FAR_SRC + '/far_ridge.obj', FAR_DIR, 'SM_Far_Ridge')
    mi = _mi(RIDGE_MI, MOUNTAIN_M, dict(SnowZ=1.0e8, ForestZ=forest_z))
    sm = unreal.load_asset(FAR_DIR + '/SM_Far_Ridge')
    ns = sm.get_editor_property('nanite_settings'); ns.enabled = True
    sm.set_editor_property('nanite_settings', ns)
    sm.set_material(0, mi)
    lib.save_loaded_asset(sm, False)
    acts = _acts()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if 'Far_Ridge' in acts:
        eas.destroy_actor(acts['Far_Ridge'])
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    a.set_actor_label('Far_Ridge'); a.set_folder_path('Far')
    a.set_actor_scale3d(unreal.Vector(1, -1, 1))          # импорт OBJ зеркалит Y
    c = a.static_mesh_component
    c.set_static_mesh(sm); c.set_material(0, mi)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property('visible_in_ray_tracing', False)
    try:
        a.set_editor_property('is_spatially_loaded', False)
    except Exception as e:
        print('! spatially', e)
    _to_layer([a], FAR_DL)
    o, e = a.get_actor_bounds(False)
    print('Far_Ridge centre km', round(o.x / 1e5, 1), round(o.y / 1e5, 1), 'top m', round((o.z + e.z) / 100))
    return a


def ridge(on=True):
    a = _acts().get('Far_Ridge')
    if a is None:
        return import_ridge() if on else None
    if not on:
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(a)
        print('Far_Ridge removed')
