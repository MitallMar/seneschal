# gf_deadwood_place.py - valezhnik iz gf_deadwood.json (schitaet Blender: gf_deadwood.py)
import json, math, unreal
SRC = 'C:/Polyana/Export/Terrain/gf_deadwood.json'
LOG = '/Game/Fab/Megascans/3D/Fallen_Log_rjjw2/High/rjjw2_tier_1/StaticMeshes/rjjw2_tier_1'
HEAP = '/Game/Fab/Megascans/3D/Fallen_Pine_Branches_rfnth/High/rfnth_tier_1/StaticMeshes/rfnth_tier_1'
PREFIX = 'GF_D_'

def clear():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(PREFIX):
            eas.destroy_actor(a)

def place():
    items = json.load(open(SRC, encoding='utf-8'))['items']
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    meshes = {'log': unreal.load_asset(LOG), 'heap': unreal.load_asset(HEAP)}
    made = []
    for k, o in enumerate(items):
        pitch = 0.0
        if o['kind'] == 'log':                     # naklon po sosedyam v tom zhe brevne
            same = [p for p in items if p['kind'] == 'log' and p['name'].split('_')[0] == o['name'].split('_')[0]]
            i = same.index(o)
            a, b = same[max(0, i - 1)], same[min(len(same) - 1, i + 1)]
            d = math.hypot(b['x'] - a['x'], b['y'] - a['y'])
            if d > 0:
                pitch = math.degrees(math.atan2(b['z'] - a['z'], d))
        loc = unreal.Vector(o['x'] * 100.0, o['y'] * 100.0, o['z'] * 100.0 - o['sink'] * 100.0)
        rot = unreal.Rotator(roll=o['roll'], pitch=pitch, yaw=o['yaw'])
        act = eas.spawn_actor_from_object(meshes[o['kind']], loc, rot)
        act.set_actor_scale3d(unreal.Vector(o['sx'], o['s'], o['s']))
        act.set_actor_label(PREFIX + o['name'])
        act.set_folder_path('Forest/Deadwood')
        made.append(act)
    return made
