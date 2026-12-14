"""Сверка v04 с утверждённой планировкой v03 после переоткрытия."""
import json,sys,bpy,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
assert path.stem=='Bedzin mill v04'
def read(p):
    data=json.loads(p.read_text(encoding='utf8'))
    return {i['id']:i for k in ('modules','points','parts','paths','zones') for i in data[k]}
old=read(Path(__file__).with_name('bedzin_mill.json'))
ref=read(out/'bedzin_mill.json')
fixed=['mill','entry','entry.north','entry.south','cart_shelter','utility_shed','grain_store','flour_store','hitch',
       'yard.clear','unloading','yard.drop','cart.loop','approach','drive','lane','entry_north.axis','entry_south.axis',
       'mill.axle','road.in','prop.cart','garden_east','garden_west']
errors=[]
for key in fixed:
    f='points_m' if 'points_m' in ref[key] else 'origin_m'
    if f=='origin_m':errors.append(math.dist(ref[key][f],old[key][f]))
    else:
        assert len(ref[key][f])==len(old[key][f])
        errors.extend(math.dist(p,q) for p,q in zip(ref[key][f],old[key][f]))
    if 'x_axis' in ref[key]:
        assert math.dist(ref[key]['x_axis'],old[key]['x_axis'])<.0001
print('PLAN',len(fixed),'max delta m',max(errors))
assert max(errors)<.001
assert math.dist(ref['miller_home.door']['origin_m'][:2],old['miller_home.door']['origin_m'][:2])<.001
assert abs(ref['miller_home']['area_m2']-76.648)<.001
objects={o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
dg=bpy.context.evaluated_depsgraph_get()
cache={}
def bounds(o):
    if o.name not in cache:
        mesh=o.evaluated_get(dg)
        me=mesh.data
        verts=[mesh.matrix_world@v.co for v in me.vertices]
        cache[o.name]=BVHTree.FromPolygons(verts,[p.vertices[:] for p in me.polygons])
    return cache[o.name]
house=objects['miller_home']
pieces=[house]+[ob for ob in house.children if ob.type=='MESH']
neighbours=[objects[k] for k in ['garden_divider','garden_west','garden_east','utility_shed','cart_shelter']]
neighbours.append(s.objects['M03.Грядки · ориентир'])
checks=0
for a in pieces:
    for b in neighbours:
        assert not bounds(a).overlap(bounds(b)),(a.name,b.name)
        checks+=1
shutters=[o for o in pieces if o.get('motion')=='hinge_z']
for i,u in enumerate(shutters):
    for v in shutters[i+1:]:
        assert not bounds(u).overlap(bounds(v)),(u.name,v.name)
print('BUILDINGS',checks,'pairs, leaves',len(shutters),'OK')
