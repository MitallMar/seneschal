# gf_props_place.py - obshchiy razmeshchatel' predmetov iz JSON (m, osi plana): mesh, x, y, z, yaw, pitch, roll, s=[sx,sy,sz], kind.
# place(SRC, PREFIX, FOLDER) - aktory PREFIX+kind_nomer v papke FOLDER/kind; clear(PREFIX).
import json, unreal

def clear(prefix):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(prefix):
            eas.destroy_actor(a); n += 1
    return n

def place(src, prefix, folder):
    items = json.load(open(src, encoding='utf-8'))['items']
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cache, made = {}, []
    for k, o in enumerate(items):
        if o['mesh'] not in cache:
            cache[o['mesh']] = unreal.load_asset(o['mesh'])
        a = eas.spawn_actor_from_object(cache[o['mesh']], unreal.Vector(o['x'] * 100.0, o['y'] * 100.0, o['z'] * 100.0),
                                        unreal.Rotator(roll=o.get('roll', 0.0), pitch=o.get('pitch', 0.0), yaw=o.get('yaw', 0.0)))
        a.set_actor_scale3d(unreal.Vector(*o['s']))
        a.set_actor_label('%s%s_%03d' % (prefix, o['kind'], k))
        a.set_folder_path('%s/%s' % (folder, o['kind']))
        made.append(a)
    return made
