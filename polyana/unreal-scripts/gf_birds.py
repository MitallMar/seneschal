# -*- coding: utf-8 -*-
"""Полянка — стая птиц вдали в начале ролика 1 (09.12.2026).

Клин из 11 крупных птиц (журавли/гуси, размах 2 м) пересекает небо слева направо в 250–400 м перед камерой
в первые ~12 с пролёта. Птица — меш-силуэт bird.obj (gen_bird.py), машет крыльями материал (WPO по UV.x =
доля размаха, фаза — PerInstanceRandom), птицы немного «гуляют» в строю. Стая — один актор с
InstancedStaticMesh; полёт — дорожка трансформа актора в LS_GF_Flight (ключи 0 и END_S).

    import gf_birds as B
    B.build()     # один раз: меш + материал
    B.place()     # актор Birds_Flock + дорожка в секвенции пролёта (после FL.build() — вызвать снова)
    B.remove()
"""
import math
import unreal

SRC = 'C:/Polyana/Export/Birds/bird.obj'
DIR = '/Game/Polyana/Birds'
MESH = DIR + '/SM_Bird'
MAT = DIR + '/M_Bird'
LABEL = 'Birds_Flock'
SEQ = '/Game/Polyana/Cinematics/LS_GF_Flight'
FPS = 30

# камера пролёта в начале (gf_flight: WELL, OPEN_AZ, OPEN_P): от WELL назад по курсу 140° на 200 м, высота 110 м
WELL = (-750.0, 2200.0)
COURSE = 140.0
CAM0 = (WELL[0] - 20000.0 * math.cos(math.radians(COURSE)), WELL[1] - 20000.0 * math.sin(math.radians(COURSE)), 11000.0)

FLOCK = dict(
    ahead=40000.0,       # см перед камерой (по курсу) в момент 0
    left=10000.0,        # см влево от курса в момент 0
    up=3000.0,           # см выше камеры
    speed=1200.0,        # см/с, летят вправо поперёк курса
    climb=40.0,          # см/с
    end_s=14.0,          # до какой секунды ключи (дальше камера ныряет — стаи не видно)
    n=11, spacing=500.0, spread=380.0, scale=1.0,
    # путь, рассчитанный по кадрам камеры v4c (birdpath.py): кадр 30 — слева вверху в 200 м,
    # кадр 270 — справа в 120 м, 11,6 м/с, лёгкое снижение; уходит из кадра на ~10,3 с
    # 09.12 17:55: пересчитано по v4c (камера в начале на Z 110 м; прежний путь был под 80 м)
    p0=(3106.0, 7185.0, 12143.0), p1=(-11097.0, -606.0, 7434.0),
    flap_hz=2.2, flap_amp=38.0, wander=120.0,
)

HLSL_WPO = r'''
float ph = T * FlapHz * 6.2831853 + R * 6.2831853;
float flap = sin(ph) * FlapAmp * pow(U, 1.3);
// вверх-вниз крыла в локальной Z; кончик чуть складывается на взмахе вверх
float3 local = float3(0, 0, flap);
// «гуляние» в строю (мировые см)
float3 wander = Wander * float3(sin(T * 0.31 + R * 21.0), sin(T * 0.23 + R * 13.0), 0.5 * sin(T * 0.47 + R * 7.0));
return mul(local, (float3x3)LocalToWorld) + wander;
'''


def _expr(m, cls, x, y, **props):
    e = unreal.MaterialEditingLibrary.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def build_material():
    MEL = unreal.MaterialEditingLibrary
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(MAT):
        lib.delete_asset(MAT)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(MAT.split('/')[-1], DIR, unreal.Material,
                                                                unreal.MaterialFactoryNew())
    m.set_editor_property('two_sided', True)
    col = _expr(m, unreal.MaterialExpressionVectorParameter, -400, -200, parameter_name='Color',
                default_value=unreal.LinearColor(0.025, 0.022, 0.02, 1))
    MEL.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    ro = _expr(m, unreal.MaterialExpressionConstant, -400, -80, r=0.85)
    MEL.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
    tm = _expr(m, unreal.MaterialExpressionTime, -900, 0)
    tc = _expr(m, unreal.MaterialExpressionTextureCoordinate, -900, 100)
    u = _expr(m, unreal.MaterialExpressionComponentMask, -750, 100, r=True, g=False, b=False, a=False)
    MEL.connect_material_expressions(tc, '', u, '')
    pr = _expr(m, unreal.MaterialExpressionPerInstanceRandom, -900, 200)
    pars = {}
    for i, (nm, v) in enumerate((('FlapHz', FLOCK['flap_hz']), ('FlapAmp', FLOCK['flap_amp']),
                                 ('Wander', FLOCK['wander']))):
        pars[nm] = _expr(m, unreal.MaterialExpressionScalarParameter, -900, 300 + 100 * i, parameter_name=nm,
                         default_value=v)
    # локальное → мировое: базисы из TransformVector (Local→World) по осям
    axes = []
    for i, v in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        c = _expr(m, unreal.MaterialExpressionConstant3Vector, -1100, 600 + 120 * i,
                  constant=unreal.LinearColor(v[0], v[1], v[2], 0))
        t = _expr(m, unreal.MaterialExpressionTransform, -900, 600 + 120 * i,
                  transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                  transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        MEL.connect_material_expressions(c, '', t, '')
        axes.append(t)
    code = HLSL_WPO.replace('mul(local, (float3x3)LocalToWorld)', '(local.x * AX + local.y * AY + local.z * AZ)')
    cu = _expr(m, unreal.MaterialExpressionCustom, -500, 200, code=code,
               output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, description='BirdWPO')
    names = ['T', 'U', 'R', 'FlapHz', 'FlapAmp', 'Wander', 'AX', 'AY', 'AZ']
    ins = []
    for nm in names:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', nm); ins.append(ci)
    cu.set_editor_property('inputs', ins)
    for nm, e in zip(names, [tm, u, pr, pars['FlapHz'], pars['FlapAmp'], pars['Wander']] + axes):
        MEL.connect_material_expressions(e, '', cu, nm)
    MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    MEL.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def build():
    import gf_far as FAR
    FAR._import(SRC, DIR, 'SM_Bird')
    m = build_material()
    sm = unreal.load_asset(MESH)
    sm.set_material(0, m)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    print('bird mesh', sm.get_path_name(), 'material', m.get_path_name())


def _formation(n, spacing, spread):
    """Клин: вожак впереди, дальше пары по двум сторонам, лёгкая неровность."""
    import random
    rnd = random.Random(912)
    pts = [(0.0, 0.0, 0.0)]
    k = 1
    while len(pts) < n:
        for side in (1, -1):
            if len(pts) >= n:
                break
            pts.append((-k * spacing + rnd.uniform(-60, 60), side * k * spread + rnd.uniform(-50, 50),
                        rnd.uniform(-80, 80)))
        k += 1
    return pts


def _actor():
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == LABEL:
            return a
    return None


def remove():
    a = _actor()
    seq = unreal.load_asset(SEQ)
    if a is not None:
        for b in seq.get_bindings():
            if b.get_display_name() == LABEL:
                b.remove()
        unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(a)
    unreal.EditorAssetLibrary.save_loaded_asset(seq, False)
    print('birds removed')


def place(**kw):
    s = dict(FLOCK); s.update(kw)
    remove()
    f = (math.cos(math.radians(COURSE)), math.sin(math.radians(COURSE)))
    left = (math.cos(math.radians(COURSE - 90)), math.sin(math.radians(COURSE - 90)))
    right = (-left[0], -left[1])
    T = s['end_s']
    if s.get('p0') and s.get('p1'):
        # путь задан в мире (рассчитан по кадрам камеры, см. PATH); p1 — положение в момент end_s
        p0, p1 = tuple(s['p0']), tuple(s['p1'])
        yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    else:
        p0 = (CAM0[0] + f[0] * s['ahead'] + left[0] * s['left'], CAM0[1] + f[1] * s['ahead'] + left[1] * s['left'],
              CAM0[2] + s['up'])
        p1 = (p0[0] + right[0] * s['speed'] * T, p0[1] + right[1] * s['speed'] * T, p0[2] + s['climb'] * T)
        yaw = COURSE + 90.0
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(*p0), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(LABEL); a.set_folder_path('_Cine')
    so = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = so.k2_gather_subobject_data_for_instance(a)[0]
    h, fail = so.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root,
                                                                new_class=unreal.InstancedStaticMeshComponent))
    ism = a.get_components_by_class(unreal.InstancedStaticMeshComponent)[0]
    ism.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    ism.set_static_mesh(unreal.load_asset(MESH))
    ism.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    ism.set_editor_property('cast_shadow', False)
    for x, y, z in _formation(s['n'], s['spacing'], s['spread']):
        ism.add_instance(unreal.Transform(location=[x, y, z], rotation=[0, 0, 0],
                                          scale=[s['scale']] * 3))
    a.set_actor_location(unreal.Vector(*p0), False, False)
    a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)
    # дорожка в секвенции пролёта
    seq = unreal.load_asset(SEQ)
    b = seq.add_possessable(a)
    tr = b.add_track(unreal.MovieScene3DTransformTrack)
    sec = tr.add_section()
    dr = seq.get_display_rate()              # 10.12: кадры секвенции (30 или 60 к/с), а не зашитые 30
    end = int(round(T * dr.numerator / dr.denominator))
    sec.set_range(0, seq.get_playback_end())
    ch = sec.get_all_channels()
    vals0 = [p0[0], p0[1], p0[2], 0.0, 0.0, yaw, 1.0, 1.0, 1.0]
    vals1 = [p1[0], p1[1], p1[2], 0.0, 0.0, yaw, 1.0, 1.0, 1.0]
    for i, c in enumerate(ch[:9]):
        c.add_key(unreal.FrameNumber(0), vals0[i], 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE,
                  unreal.MovieSceneKeyInterpolation.LINEAR)
        c.add_key(unreal.FrameNumber(end), vals1[i], 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE,
                  unreal.MovieSceneKeyInterpolation.LINEAR)
    unreal.EditorAssetLibrary.save_loaded_asset(seq, False)
    print('birds', s['n'], 'from', [round(v) for v in p0], 'to', [round(v) for v in p1], 'yaw', yaw,
          'comps', [c.get_name() for c in a.get_components_by_class(unreal.SceneComponent)])
    return a
