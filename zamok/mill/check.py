"""После переоткрытия. BVH вычисленных поверхностей и кривые сохранённого действия."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
import numpy as np
from mathutils.bvhtree import BVHTree
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
inv=(M.Translation(O)@M.Rotation(a,4,'Z')).inverted()
def get(name):
    obj=s.objects[name if name.startswith('M03.') else 'M01.'+name].evaluated_get(dg)
    mat=np.array(inv@obj.matrix_world)
    mesh=obj.data
    v=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',v)
    v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    f=np.empty(len(mesh.loop_triangles)*3,np.int32)
    mesh.loop_triangles.foreach_get('vertices',f)
    f=f.reshape(-1,3)
    if name=='House':
        q=v[f]
        f=f[(q[:,:,0].min(axis=1)<1.17)&(q[:,:,0].max(axis=1)>-1.17)&(q[:,:,1].min(axis=1)<5.4)&(q[:,:,2].min(axis=1)<3.9)]
        indices,rev=np.unique(f.ravel(),return_inverse=True)
        v=v[indices];f=rev.reshape(-1,3)
    return v,f.tolist()
def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
static={}
for name in ['Bents','House','Floor','Headgate','Hoist','Gallery']:
    v,f=get(name)
    static[name]=(tree(v,f),v,f)
if path.stem.endswith(('v03','v04')):
    for ob in bpy.data.collections['M03 • Мельница · подвижные детали'].objects:
        v,f=get(ob.name)
        static[ob.name]=(tree(v,f),v,f)
def mover(name):
    ob=s.objects['M01.'+name]
    action=ob.animation_data.action
    fc=action.layers[0].strips[0].channelbag(action.slots[0]).fcurves[0]
    v,f=get(name)
    center=np.array(inv@ob.location)
    def position(frame):
        mat=M.Rotation(fc.evaluate(frame)-fc.evaluate(1),3,fc.array_index==1 and 'Y' or 'Z')
        points=(v-center)@np.array(mat).T+center
        return tree(points,f),points,f
    return position,fc
wheel,w=mover('Wheel')
grain,g=mover('Runner')
print('TURN',[(k,w.evaluate(k),g.evaluate(k)) for k in (1,61,121,181,241)],flush=True)
assert abs(w.evaluate(241)+math.tau)<.00001 and abs(g.evaluate(241)-g.evaluate(1)+4*math.tau)<.00001
assert max(abs(w.evaluate(i)+math.tau*(i-1)/240) for i in range(1,242))<1e-5
rmax=2.212
gap=min(2.02-math.sqrt(rmax*rmax-x*x)-hit(x,y) for x in np.linspace(-2.2,2.2,131) for y in np.linspace(-.69,.69,33))
print('BED',gap,'LEVEL',[hit(x,0,'valley_brook') for x in (-9,0,5.5)],'FOOT',min(hit(x,y) for x in np.linspace(-2.53,5.23,70) for y in np.linspace(3.07,9.63,60)),flush=True)
errors={}
def test(key,o,p):
    matches=o[0].overlap(p[0])
    if matches and key not in errors:
        i,j=matches[0]
        print('HIT',key,frame,len(matches),o[1][o[2][i]].round(3),p[1][p[2][j]].round(3),flush=True)
    if matches:errors[key]=errors.get(key,0)+1
for frame in range(1,242):
    wh=wheel(frame)
    gr=grain(frame)
    test('gears',wh,gr)
    for name,obj in static.items():
        test(name+' wheel',wh,obj)
        test(name+' stone',gr,obj)
print('RESULT',errors,flush=True)
assert not errors and gap>.03
# Сверяем локальную модель с преобразованиями реальных объектов после смены кадра.
from math import tau
for frame in (1,41,61,121,181,240,241):
    s.frame_set(frame)
    for name,pivot,axis,ratio in [('Wheel',(0,0,2.02),'Y',1),('Runner',(0,4.62,0),'Z',4)]:
        expected=M.Translation(V(pivot))@M.Rotation(-tau*(frame-1)*ratio/240,4,axis)
        real=inv@s.objects['M01.'+name].evaluated_get(dg).matrix_world
        assert np.max(np.abs(np.array(real)-np.array(expected)))<.0002
s.frame_set(1)
near=[]
for ob in bpy.data.collections['M01 • Берег'].objects:
    m=inv@ob.matrix_world
    corners=np.array([m@V(c) for c in ob.bound_box])
    if np.all(corners.max(axis=0)>[-2.22,-.69,-.2]) and np.all(corners.min(axis=0)<[2.22,.69,4.24]):
        near.append(ob.name)
print('SHORE near rotor',near,'POSE OK',flush=True)
assert not near
