# gf_camp_props.py — обжитое место у костра (Полянка, «Великий лес», L_TerrainTest), 08.12.2026.
# Брёвна-сиденья дугой со стороны шатра (тропка от входа к огню — свободна), дрова, колун, седло, миски.
# Акторы Camp_P_<что>, папка Camp/Props. Запуск: import gf_camp_props as P; P.place()   откат: P.clear()
# Высоты — лучами сверху по земле (мимо шатра, костра, штандарта и самих предметов); бревно ложится по склону.
import math
import unreal

FIRE = (-4.0, 484.0)                # центр кострища
FOLDER = 'Camp/Props'
IGNORE = ('Camp', 'Fire_', 'Std_', 'Cine', 'Cam_')
M = '/Game/Fab/Megascans/3D'
LOG_A = '/Game/Polyana/Props/Campfire/SM_SeatLog_A'   # своё бревно (campfire/seatlog_gen.py): 2 м, Ø 32 см, ось X, низ z=0
LOG_B = '/Game/Polyana/Props/Campfire/SM_SeatLog_B'   # 1,8 м, Ø 29 см
# сканы Fallen Log / Mossy Wooden Log с Fab — трухлявые и плоские, для сидений не годятся
BOWL = f'{M}/Wooden_Bowl_wgwneir/High/wgwneir_tier_1/StaticMeshes/wgwneir_tier_1'
SADDLE = f'{M}/Old_Saddle_ufmhecrga/High/ufmhecrga_tier_1/StaticMeshes/ufmhecrga_tier_1'
AXE = f'{M}/Old_Axe_wlkkdd3/High/SM_wlkkdd3_tier_1/StaticMeshes/SM_wlkkdd3_tier_1'
SHIELD = '/Game/Polyana/Props/Shield/SM_Shield_Wolf'   # свой меш (campfire/shield_gen.py), карты художника
STD_POLE = (-75.0, 40.0); STD_FACE_AZ = 80.9          # штандарт (gf_camp_scene.STD_XY, лицо = yaw + 90)
WOOD = '/Game/Fab/Firewood_Pile_Scan/firewoodpile'   # CC-BY, автор sixonetwo (Fab) — указать в титрах


def _world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def _ignored():
    return [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label().startswith(IGNORE)]


def ground(x, y, ign=None):
    ign = _ignored() if ign is None else ign
    h = unreal.SystemLibrary.line_trace_single(_world(), unreal.Vector(x, y, 2000), unreal.Vector(x, y, -2000),
                                               unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign, unreal.DrawDebugTrace.NONE, True)
    if h is None:
        return 0.0
    t = h.to_tuple()
    return t[4].z if t[0] else 0.0


def polar(az, r):
    return FIRE[0] + r * math.cos(math.radians(az)), FIRE[1] + r * math.sin(math.radians(az))


def _bounds(path):
    b = unreal.load_asset(path).get_bounding_box()
    return b.min, b.max


def _spawn(path, label, loc, rot, scale=1.0):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = sub.spawn_actor_from_object(unreal.load_asset(path), unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    if scale != 1.0:
        a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    return a


def clear():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label().startswith('Camp_P_'):
            sub.destroy_actor(a); n += 1
    return n


def log_seat(label, az, r, mesh, scale=1.0, sink=4.0):
    """Бревно по касательной к кругу у костра; наклон по земле под концами, низ утоплен на sink см."""
    ign = _ignored()
    cx, cy = polar(az, r)
    yaw = az + 90.0
    mn, mx = _bounds(mesh)
    half = 0.5 * (mx.x - mn.x) * scale * 0.9
    dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    z1 = ground(cx + dx * half, cy + dy * half, ign); z0 = ground(cx - dx * half, cy - dy * half, ign)
    zc = ground(cx, cy, ign)
    pitch = math.degrees(math.atan2(z1 - z0, 2 * half))
    z = 0.5 * (z0 + z1) * 0.5 + zc * 0.5 - mn.z * scale - sink
    a = _spawn(mesh, label, (cx, cy, z), (0.0, pitch, yaw), scale)
    top = z + mx.z * scale
    return a, (cx, cy, top, yaw, pitch)


def place():
    clear()
    ign = None
    out = {}
    # 1. Брёвна-сиденья: по обе стороны от тропки шатёр → костёр (азимут от огня на вход ~245°)
    out['logA'] = log_seat('Camp_P_LogA', 195.0, 165.0, LOG_A)
    out['logB'] = log_seat('Camp_P_LogB', 295.0, 160.0, LOG_B)
    ign = _ignored()
    # 2. Дрова — у внешнего конца бревна A (у меша смещённая опора: ставим по центру рамки)
    mn, mx = _bounds(WOOD)
    ox, oy = 0.5 * (mn.x + mx.x), 0.5 * (mn.y + mx.y)
    wx, wy = polar(170.0, 250.0); yaw = 100.0
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    px, py = wx - (ox * c - oy * s), wy - (ox * s + oy * c)
    _spawn(WOOD, 'Camp_P_Firewood', (px, py, ground(wx, wy, ign) - mn.z - 3.0), (0.0, 0.0, yaw))
    # 3. Колун лежит на земле у дров
    mn, mx = _bounds(AXE)
    ax, ay = polar(158.0, 200.0)
    _spawn(AXE, 'Camp_P_Axe', (ax, ay, ground(ax, ay, ign) - mn.z - 0.5), (0.0, 0.0, 40.0))
    # 4. Седло — за концом бревна B, «спинкой» к бревну
    mn, mx = _bounds(SADDLE)
    sx, sy = polar(342.0, 180.0)          # за концом бревна B (конец ~ на 324°), не задевая его
    _spawn(SADDLE, 'Camp_P_Saddle', (sx, sy, ground(sx, sy, ign) - mn.z - 2.0), (0.0, 0.0, 342.0 + 180.0))
    # 5. Миски: две на бревне B, одна у огня на ровной полочке
    cx, cy, top, lyaw, lpitch = out['logB'][1]
    mn, mx = _bounds(BOWL)
    dx, dy = math.cos(math.radians(lyaw)), math.sin(math.radians(lyaw))
    ign_b = [a for a in _ignored() if a.get_actor_label() != 'Camp_P_LogB']     # луч должен попасть в бревно
    for i, off in enumerate((-35.0, -12.0)):
        bx, by = cx + dx * off, cy + dy * off
        bz = ground(bx, by, ign_b) - mn.z - 0.8
        _spawn(BOWL, f'Camp_P_Bowl{i + 1}', (bx, by, bz), (0.0, 0.0, 30.0 * i))
    bx, by = polar(300.0, 100.0)
    _spawn(BOWL, 'Camp_P_Bowl3', (bx, by, ground(bx, by, ign) - mn.z - 0.5), (0.0, 0.0, 70.0))
    # 6. Щит прислонён к древку штандарта, лицом туда же, куда полотнище (к костру)
    d = 24.0
    bx = STD_POLE[0] + d * math.cos(math.radians(STD_FACE_AZ)); by = STD_POLE[1] + d * math.sin(math.radians(STD_FACE_AZ))
    tilt = math.degrees(math.asin(d / 78.0))       # верх щита (~78 см) касается древка
    _spawn(SHIELD, 'Camp_P_Shield', (bx, by, ground(bx, by, ign) - 1.5), (-tilt, 0.0, STD_FACE_AZ - 90.0))
    print('props placed:', [a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()
                            if a.get_actor_label().startswith('Camp_P_')])
