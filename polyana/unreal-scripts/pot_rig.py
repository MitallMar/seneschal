# pot_rig.py — котелок на треноге с физикой: цепь из 5 отрезков, крюк, дужка на шарнире (09.12.2026).
# Отрабатывается в лёгком уровне L_PotTest, затем ставится к костру «Великого леса» тем же build().
#
# Части (tripod_gen.py): SM_TripodFrame (жерди, обвязка, кольцо), SM_ChainSeg ×4 и SM_ChainSegHook (по 4 звена,
# начало координат — точка подвеса). Котелок — Megascans Old Metal Pot: дужка (_001) лежит в координатах котелка
# (_000) на проушинах, откинутая на бок; поднимаем её поворотом вокруг оси проушин.
#
# Шарниры (PhysicsConstraintActor, тело 1 — нижнее, тело 2 — верхнее; верх цепи — к миру):
#   цепь: шаровые, качание ±45°, кручение ±10°;  крюк — дужка: вращение вокруг проволоки свободно,
#   наклон вдоль проволоки ±40°, поворот в крюке ±15°;  дужка — котелок: петля по оси проушин.
# Массы выровнены (отрезок 0,2 кг, дужка 0,25, котелок 1,5), иначе Chaos растягивает и трясёт цепь.
#
# build(ground, yaw, tilt=(pitch, roll), physics=True) — поставить всё; tilt — отвести всю подвеску
#   вокруг точки подвеса (проверка качания: при старте симуляции отпускается).
# shot(...), go(tag, ...), frames(tag, step) — камера, рендер MRQ и кадры для проверки.
import math
import os
import shutil

import unreal

M3 = '/Game/Fab/Megascans/3D/Old_Metal_Pot_ufljdc2fa/High/ufljdc2fa_tier_1/StaticMeshes/ufljdc2fa_LOD0_TIER1_'
POT, HANDLE = M3 + '000', M3 + '001'
CAMP = '/Game/Polyana/Props/Campfire/'
FRAME, SEG, SEG_HOOK = CAMP + 'SM_TripodFrame', CAMP + 'SM_ChainSeg', CAMP + 'SM_ChainSegHook'
SEG_Z = [147.1, 131.9, 116.7, 101.5, 86.3]   # точки подвеса отрезков над основанием треноги, см
HOOK_IN = 63.65                              # дно крюка изнутри (на нём лежит дужка), см
PIV_Y, PIV_Z = -0.15, 18.24                  # ось проушин в координатах котелка
MID_Y, MID_Z = -13.44, 12.13                 # середина дужки (ось проволоки) в исходном положении
WIRE_R = 0.25                                # радиус проволоки дужки
MASS = dict(seg=0.2, handle=0.25, pot=1.5)
DAMP = dict(seg=(0.0, 0.03), handle=(0.0, 0.1), pot=(0.0, 0.05))    # линейное, угловое (0,2–0,5 гасили качание за 2 взмаха)
ITER = 16                                    # итерации решателя на тело (по умолчанию 8)
TWIST = 10                                   # кручение звеньев цепи, ±градусы (при 30 котелок за 4 с поворачивался на 90°)
PREFIX, FOLDER = 'Pot_', 'Pot'
LEVEL = '/Game/Polyana/Maps/L_PotTest'
SEQ = '/Game/Polyana/Cinematics/LS_PotTest'
OUT = 'C:/Polyana/Renders/PotTest'
PREVIEW = 'C:/Polyana/Export/_preview'
ONE = unreal.Vector(1, 1, 1)


def _sub():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _T(loc=(0, 0, 0), roll=0.0, pitch=0.0, yaw=0.0):
    return unreal.Transform(unreal.Vector(*loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), ONE)


def _then(a, b):
    """Сначала a, потом b."""
    return unreal.MathLibrary.compose_transforms(a, b)


def clear(prefix=PREFIX, keep=('Pot_Cam',)):
    for a in _sub().get_all_level_actors():
        lb = a.get_actor_label()
        if lb.startswith(prefix) and lb not in keep:
            _sub().destroy_actor(a)


def _place(path, label, t, folder=FOLDER):
    a = _sub().spawn_actor_from_object(unreal.load_asset(path), t.translation, t.rotation.rotator())
    a.set_actor_transform(t, False, False)
    a.set_actor_label(label); a.set_folder_path(folder)
    return a


def handle_local():
    """Дужка в координатах котелка: поворот вокруг оси проушин так, чтобы середина встала строго вверх."""
    ang = 90.0 - math.degrees(math.atan2(MID_Z - PIV_Z, MID_Y - PIV_Y))
    piv = unreal.Vector(0, PIV_Y, PIV_Z)
    best = None
    for sign in (1, -1):
        r = _T(roll=sign * ang)
        t = unreal.Transform(piv - r.transform_location(piv), r.rotation.rotator(), ONE)
        top = t.transform_location(unreal.Vector(0, MID_Y, MID_Z))
        if best is None or top.z > best[0]:
            best = (top.z, t, top)
    return best[1], best[2]


def layout():
    """Все части в координатах треноги (см): {имя: (ассет|None, Transform)} и шарниры."""
    L = math.hypot(MID_Y - PIV_Y, MID_Z - PIV_Z)
    pz = HOOK_IN + WIRE_R - (PIV_Z + L)                       # дно котелка
    pot = _T((0, 0, pz), yaw=90)                              # ось проушин (X котелка) поперёк плоскости крюка
    h_loc, top = handle_local()
    parts = {'Seg%d' % s: (SEG_HOOK if s == len(SEG_Z) - 1 else SEG, _T((0, 0, z))) for s, z in enumerate(SEG_Z)}
    parts['Handle'] = (HANDLE, _then(h_loc, pot))
    parts['Body'] = (POT, pot)
    vert = dict(pitch=90)                                     # ось кручения шарнира — вдоль цепи
    joints = [('J_Anchor', _T((0, 0, SEG_Z[0]), **vert), 'Seg0', None, ('LIM', TWIST), ('LIM', 45), ('LIM', 45))]
    for s in range(1, len(SEG_Z)):
        joints.append(('J_Seg%d' % s, _T((0, 0, SEG_Z[s]), **vert), 'Seg%d' % s, 'Seg%d' % (s - 1),
                       ('LIM', TWIST), ('LIM', 45), ('LIM', 45)))
    joints.append(('J_Hook', _T((0, 0, HOOK_IN), yaw=90), 'Handle', 'Seg%d' % (len(SEG_Z) - 1),
                   ('FREE', 0), ('LIM', 15), ('LIM', 40)))
    joints.append(('J_Lugs', _then(_T((0, PIV_Y, PIV_Z)), pot), 'Body', 'Handle', ('FREE', 0), ('LOCK', 0), ('LOCK', 0)))
    info = dict(pot_bottom=round(pz, 2), handle_top=round(_then(h_loc, pot).transform_location(
        unreal.Vector(0, MID_Y, MID_Z)).z, 2), handle_len=round(L, 2))
    return parts, joints, info


def _body(a, kind):
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    bi = c.get_editor_property('body_instance')
    bi.set_editor_property('position_solver_iteration_count', ITER)
    bi.set_editor_property('velocity_solver_iteration_count', 2)
    # засыпание: по умолчанию тела «замирали» посреди затухающего качания (рывком на ~0,5 см); порог в 50 раз ниже
    bi.set_editor_property('sleep_family', unreal.SleepFamily.CUSTOM)
    bi.set_editor_property('custom_sleep_threshold_multiplier', 0.02)
    c.set_editor_property('body_instance', bi)
    c.set_collision_profile_name('PhysicsActor')
    c.set_simulate_physics(True)
    c.set_mass_override_in_kg('', MASS[kind], True)
    c.set_linear_damping(DAMP[kind][0]); c.set_angular_damping(DAMP[kind][1])


def _joint(label, t, child, parent, twist, s1, s2, folder=FOLDER):
    M = dict(FREE=unreal.AngularConstraintMotion.ACM_FREE, LIM=unreal.AngularConstraintMotion.ACM_LIMITED,
             LOCK=unreal.AngularConstraintMotion.ACM_LOCKED)
    a = _sub().spawn_actor_from_class(unreal.PhysicsConstraintActor, t.translation, t.rotation.rotator())
    a.set_actor_transform(t, False, False)
    a.set_actor_label(label); a.set_folder_path(folder)
    c = a.constraint_comp
    c.set_editor_property('constraint_actor1', child)
    c.set_editor_property('constraint_actor2', parent)
    lock = unreal.LinearConstraintMotion.LCM_LOCKED
    c.set_linear_x_limit(lock, 0); c.set_linear_y_limit(lock, 0); c.set_linear_z_limit(lock, 0)
    c.set_angular_twist_limit(M[twist[0]], twist[1])
    c.set_angular_swing1_limit(M[s1[0]], s1[1])
    c.set_angular_swing2_limit(M[s2[0]], s2[1])
    c.set_disable_collision(True)
    return a


def build(ground=(0.0, 0.0, 0.0), yaw=0.0, tilt=(0.0, 0.0), physics=True, frame=True, folder=FOLDER,
          pot_tags=('collider',)):
    """Поставить треногу и подвеску. tilt=(pitch, roll) — отвести подвеску вокруг точки подвеса, градусы.
    pot_tags — метки котелка (collider — для столкновений огня Niagara Fluids).
    ВАЖНО: PlayerStart не ставить на подвеску — в рендере MRQ там появляется невидимая пешка и толкает котелок."""
    clear()
    base = _T(ground, yaw=yaw)
    anchor = base.transform_location(unreal.Vector(0, 0, SEG_Z[0]))
    sw = _then(_then(_T((-anchor.x, -anchor.y, -anchor.z)), _T(pitch=tilt[0], roll=tilt[1])),
               _T((anchor.x, anchor.y, anchor.z)))
    parts, joints, info = layout()
    if frame:
        f = _place(FRAME, PREFIX + 'Frame', base, folder)
        f.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    A = {}
    for k, (path, t) in parts.items():
        A[k] = _place(path, PREFIX + k, _then(_then(t, base), sw), folder)
        if physics:
            _body(A[k], 'seg' if k.startswith('Seg') else ('handle' if k == 'Handle' else 'pot'))
        else:
            A[k].static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if physics:
        for label, t, child, parent, tw, s1, s2 in joints:
            _joint(PREFIX + label, _then(_then(t, base), sw), A[child], A[parent] if parent else None, tw, s1, s2, folder)
    A['Body'].set_editor_property('tags', [unreal.Name(x) for x in pot_tags])
    info['anchor'] = [round(anchor.x, 1), round(anchor.y, 1), round(anchor.z, 1)]
    return info


def shot(dist=340.0, az=270.0, h=95.0, target=(0.0, 0.0, 85.0), focal=24.0, frames=90):
    lib = unreal.EditorAssetLibrary
    for a in _sub().get_all_level_actors():
        if a.get_actor_label() == 'Pot_Cam':
            _sub().destroy_actor(a)
    tx, ty, tz = target
    a = math.radians(az)
    p = unreal.Vector(tx + dist * math.cos(a), ty + dist * math.sin(a), h)
    d = unreal.Vector(tx, ty, tz) - p
    cam = _sub().spawn_actor_from_class(unreal.CineCameraActor, p, unreal.Rotator(
        roll=0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x))))
    cam.set_actor_label('Pot_Cam'); cam.set_folder_path(FOLDER)
    cc = cam.get_cine_camera_component()
    cc.set_editor_property('current_focal_length', focal)
    fs = cc.get_editor_property('focus_settings')
    fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property('manual_focus_distance', dist)
    cc.set_editor_property('focus_settings', fs)
    cc.set_editor_property('current_aperture', 11.0)
    if lib.does_asset_exist(SEQ):
        lib.delete_asset(SEQ)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(SEQ.split('/')[-1], SEQ.rsplit('/', 1)[0],
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(30, 1)); seq.set_playback_start(0); seq.set_playback_end(frames)
    b = seq.add_possessable(cam)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section(); cs.set_range(0, frames); cs.set_camera_binding_id(seq.get_binding_id(b))
    lib.save_loaded_asset(seq, False)


def go(tag, w=960, h=1080, warmup=3, mp4=True):
    import luzhok_render as R
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    d = OUT + '/' + tag
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    return R.render(SEQ, d, w, h, temporal=1, warmup=warmup, mp4=mp4, png=True, level=LEVEL)


def frames(tag, step=10):
    """Каждый step-й кадр рендера — в _preview/pot_<tag>/ (для просмотра)."""
    d = OUT + '/' + tag
    files = sorted(f for f in os.listdir(d) if f.endswith('.png'))
    dst = PREVIEW + '/pot_' + tag
    shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    for f in files[::step]:
        shutil.copy2(d + '/' + f, dst + '/' + f)
    mp4 = [f for f in os.listdir(d) if f.endswith('.mp4')]
    for f in mp4:
        shutil.copy2(d + '/' + f, dst + '/' + f)
    return dst, len(files), mp4
