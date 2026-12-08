# gf_forest_trees.py - posadka derevev Velikogo lesa po planu great_forest_plan.json
# plan: +X north, +Y east, metres; Unreal X = plan x*100, Y = plan y*100 (posle zerkala zemli)
import json, math, random, unreal
PLAN = 'C:/Polyana/Export/Terrain/great_forest_plan.json'
LIB = '/Game/Megaplant_Library/'
PINE = LIB + 'Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_'
SPR = LIB + 'Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_'
DEAD = LIB + 'Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_'
ALDER = LIB + 'Tree_Black_Alder/Tree_Black_Alder_01/Tree_Black_Alder_01_'
WILLOW = LIB + 'Tree_Goat_Willow/Tree_Goat_Willow_01/Tree_Goat_Willow_01_'
BIRCH = LIB + 'Tree_Silver_Birch/Tree_Silver_Birch_01/Tree_Silver_Birch_01_'
PREFIX = 'GF_T_'
GIANTS_DONE = 10   # pervye 10 pine_giant uzhe stoyat (GF_Pine_00..09)

def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))

def choose(t, i):
    """(asset, scale, sink_cm, tilt_deg) dlya dereva t s nomerom i"""
    rnd = random.Random(7919 * i + 17)
    k, d = t['kind'], t['d']
    if k == 'pine_giant':
        a = PINE + rnd.choice('AB')
        s = lerp(1.5, 1.85, (d - 1.03) / 0.55) * rnd.uniform(0.96, 1.04)
        return a, s, 15 * s, 1.5
    if k == 'pine_mid':
        a = PINE + rnd.choice('AB')
        s = lerp(0.72, 1.15, (d - 0.27) / 0.42) * rnd.uniform(0.95, 1.05)
        return a, s, 12 * s, 2.0
    if k == 'pine_young':
        a = PINE + rnd.choice('CD')
        s = lerp(0.8, 1.25, (d - 0.28) / 0.42) * rnd.uniform(0.95, 1.05)
        return a, s, 8 * s, 2.5
    if k == 'spruce':
        if d < 0.38:
            a = SPR + rnd.choice('CD')
        else:
            a = SPR + rnd.choice('AB')
        s = lerp(0.85, 1.15, (d - 0.26) / 0.44) * rnd.uniform(0.95, 1.05)
        return a, s, 8 * s, 1.5
    if k == 'snag':
        v = rnd.choices('ABCDE', weights=[2, 2, 2, 2, 1.5])[0]
        s = lerp(0.9, 1.3, (d - 0.34) / 0.25) * rnd.uniform(0.95, 1.05)
        return DEAD + v, s, 10 * s, 4.0
    if k == 'alder':      # Black Alder A 16.5 m, B 11.7, C 15.3 (Megaplants, Fab 08.12)
        a = ALDER + (rnd.choice('AC') if d >= 0.45 else 'B')
        s = lerp(0.9, 1.3, (d - 0.26) / 0.43) * rnd.uniform(0.95, 1.05)
        return a, s, 8 * s, 3.0
    if k == 'willow':     # Goat Willow A 9.1 m
        return WILLOW + 'A', 1.1 * rnd.uniform(0.95, 1.05), 6, 3.0
    if k == 'birch':      # Silver Birch A 15.6 m, B 13.4
        return BIRCH + rnd.choice('AB'), 1.2 * rnd.uniform(0.95, 1.05), 8, 2.0
    return None

def load_plan():
    return json.load(open(PLAN, encoding='utf-8'))

def existing(kind=None):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    out = []
    for a in eas.get_all_level_actors():
        l = a.get_actor_label()
        if l.startswith(PREFIX) and (kind is None or l.startswith(PREFIX + kind + '_')):
            out.append(a)
    return out

def clear(kind=None):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in existing(kind):
        eas.destroy_actor(a); n += 1
    return n

def plant(kinds, dry=False):
    p = load_plan()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cache, made, giants = {}, [], 0
    for i, t in enumerate(p['trees']):
        k = t['kind']
        if k == 'pine_giant':
            giants += 1
            if giants <= GIANTS_DONE:
                continue
        if k not in kinds:
            continue
        c = choose(t, i)
        if c is None:
            continue
        path, s, sink, tilt = c
        rnd = random.Random(104729 * i + 3)
        loc = unreal.Vector(t['x'] * 100.0, t['y'] * 100.0, t['z'] * 100.0 - sink)
        rot = unreal.Rotator(roll=rnd.uniform(-tilt, tilt), pitch=rnd.uniform(-tilt, tilt), yaw=rnd.uniform(0, 360))
        if dry:
            made.append((i, k, path.split('_')[-1], round(s, 2), round(loc.z))); continue
        if path not in cache:
            cache[path] = unreal.load_asset(path)
        a = eas.spawn_actor_from_object(cache[path], loc, rot)
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_actor_label('%s%s_%03d' % (PREFIX, k, i))
        a.set_folder_path('Forest/Trees/' + k)
        made.append(a)
    return made
