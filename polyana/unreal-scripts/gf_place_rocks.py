# Полянка «Великий лес» — расстановка валунов по gf_rocks.json (наш алгоритм, 08.12.2026).
# Места, размеры, утопленность и наклон считает great_forest_flora.py (Blender, по плану и высотам земли).
# Здесь — выбор меша по размеру, масштаб по радиусу, посадка в землю. Запуск: import gf_place_rocks as R; R.place()
import json, math
import unreal

JSON = r'C:/Polyana/Export/Terrain/gf_rocks.json'
FOLDER = 'Forest/Rocks'
M3 = '/Game/Fab/Megascans/3D'
MESH = {
    'A': f'{M3}/Mossy_Forest_Boulder_wfstcdnaw/High/wfstcdnaw_tier_1/StaticMeshes/wfstcdnaw_tier_1',      # высокий 2×2×1.3 м
    'B': f'{M3}/Mossy_Forest_Boulder_2_wfstchwaw/High/wfstchwaw_tier_1/StaticMeshes/wfstchwaw_tier_1',    # высокий 2.3×2.1×1.5 м
    'C': f'{M3}/Mossy_Forest_Boulder_3_wc1kedt/High/wc1kedt_tier_1/StaticMeshes/wc1kedt_tier_1',          # плоский 1.1×1.2×0.5 м
    'N': f'{M3}/Nordic_Forest_Cluster_Rock_Small_xjijdiz/High/xjijdiz_tier_1/StaticMeshes/xjijdiz_tier_1',  # россыпь 2×1.7×0.4 м
}
FLAT = {'N'}


def choose(o):
    if o['role'] == 'frog':
        return 'C'                                   # плоская макушка — сесть лягушке
    r = o['r']
    # 'N' (Nordic Cluster) в кадре выглядел блестящей синей плитой — пока не используем
    pool = ['A', 'B', 'C'] if r >= 0.6 else (['C', 'A', 'B'] if r >= 0.35 else ['C'])
    return pool[o['pick'] % len(pool)]


def place(json_path=JSON):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if str(a.get_folder_path()) == FOLDER:
            sub.destroy_actor(a)
    rocks = json.load(open(json_path, encoding='utf-8'))['rocks']
    info = {}
    for k, p in MESH.items():
        m = unreal.load_asset(p)
        bb = m.get_bounding_box()
        info[k] = (m, bb)
    out = []
    for i, o in enumerate(rocks):
        k = choose(o)
        m, bb = info[k]
        cx = (bb.min.x + bb.max.x) / 2; cy = (bb.min.y + bb.max.y) / 2
        r_mesh = ((bb.max.x - bb.min.x) + (bb.max.y - bb.min.y)) / 4
        s = o['r'] * 100 / r_mesh
        sz = s * (1.0 if k in FLAT else o['squash'])
        H = (bb.max.z - bb.min.z) * sz
        if o['role'] == 'frog':
            z = o['top_z'] * 100 - bb.max.z * sz              # макушка на заданной высоте над водой
        else:
            bottom = o['ground_z'] * 100 - o['sink'] * H         # подошва ниже самой низкой земли под камнем
            z = bottom - bb.min.z * sz
        yaw = o['yaw']; td = math.radians(o['tilt_dir']); t = o['tilt']
        rot = unreal.Rotator(roll=t * math.sin(td), pitch=t * math.cos(td), yaw=yaw)
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        ox = (cx * c - cy * sn) * s; oy = (cx * sn + cy * c) * s      # центр рамки меша — в точку плана
        loc = unreal.Vector(o['x'] * 100 - ox, o['y'] * 100 - oy, z)
        a = sub.spawn_actor_from_object(m, loc, rot)
        a.set_actor_scale3d(unreal.Vector(s, s, sz))
        a.set_actor_label(f"GF_Rock_{o['role']}_{i:02d}")
        a.set_folder_path(FOLDER)
        smc = a.get_component_by_class(unreal.StaticMeshComponent)
        smc.set_editor_property('mobility', unreal.ComponentMobility.STATIC)
        a.modify()
        out.append((a.get_actor_label(), k, round(s, 2), round(H), round(o.get('sink', 0), 2)))
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    print('GF_ROCKS', len(out), out[:6])
    return out
