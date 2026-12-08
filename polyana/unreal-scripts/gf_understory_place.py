# gf_understory_place.py - rasstanovka podleska iz gf_understory.json (schitaet Blender: gf_understory.py)
import json, unreal
SRC = 'C:/Polyana/Export/Terrain/gf_understory.json'
LIB = '/Game/Megaplant_Library/'
ASSET = {
    'hazel': LIB + 'Tree_Common_Hazel/Tree_Common_Hazel_01/Tree_Common_Hazel_01_',
    'sapling': LIB + 'Tree_Baltic_Pine/Tree_Baltic_Pine_Saplings_01/Tree_Baltic_Pine_Sapling_01_',
    'spruce_y': LIB + 'Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_',
    'willow_b': LIB + 'Tree_Goat_Willow/Tree_Goat_Willow_01/Tree_Goat_Willow_01_',
}
PREFIX = 'GF_U_'

def clear():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(PREFIX):
            eas.destroy_actor(a); n += 1
    return n

def place():
    items = json.load(open(SRC, encoding='utf-8'))['items']
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cache, made = {}, []
    for k, o in enumerate(items):
        path = ASSET[o['kind']] + o['var']
        if path not in cache:
            cache[path] = unreal.load_asset(path)
        s = o['s']
        loc = unreal.Vector(o['x'] * 100.0, o['y'] * 100.0, o['z'] * 100.0 - 5.0 * s)
        rot = unreal.Rotator(roll=o['tilt'] * 0.5, pitch=o['tilt'], yaw=o['yaw'])
        a = eas.spawn_actor_from_object(cache[path], loc, rot)
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_actor_label('%s%s_%03d' % (PREFIX, o['kind'], k))
        a.set_folder_path('Forest/Understory/' + ('CampEdge' if o.get('ring') else o['kind']))
        made.append(a)
    return made
