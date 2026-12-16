"""Blender 5.2.1, from a private copy of F6 with 12D hair. All calculations in mm."""
import bpy, hashlib, json, sys
import numpy as np
from pathlib import Path

wd=Path.cwd()
base=wd/'../base/Anna_F6_12D.blend'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='f0e9bb41f2567f06b31f8af79046c00732f1c530ec58bef4d6598cac06696fae'
scene=bpy.context.scene
face,=[o for o in scene.objects if o.type=='MESH' and o.data.shape_keys]
keys=face.data.shape_keys.key_blocks
assert keys['F6 | Rear'].value==1 and scene.unit_settings.scale_length==1
assert np.array_equal(np.array(face.matrix_world),np.eye(4)) and not face.modifiers

def co(block):
    v=np.empty((len(block.data),3),'f')
    block.data.foreach_get('co',v.ravel())
    return v.astype(float)*1000

def evaluated(o):
    bpy.context.view_layer.update()
    m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    m.calc_loop_triangles()
    v=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',v.ravel())
    t=np.array([p.vertices[:] for p in m.loop_triangles])
    return v.astype(float)*1000,t

def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()

def preserved():
    keep={}
    for key in keys:
        if not key.name.startswith('Chin 01'):
            keep[key.name]=[key.value,digest(co(key))]
    count=0
    for o in scene.objects:
        if o.type=='CURVES':
            n=len(o.data.position_data)
            a=np.empty(n*3,'f')
            r=np.empty(n,'f')
            o.data.position_data.foreach_get('vector',a)
            o.data.attributes['radius'].data.foreach_get('value',r)
            keep[o.name]=[digest(a),digest(r),o.active_material.name,list(map(list,o.matrix_world))]
            count+=len(o.data.curves)
        if o.type=='MESH' and o!=face:
            keep[o.name]=[digest(a) for a in evaluated(o)]
    assert count==83010
    return keep

def ease(a):
    a=np.clip(a,0,1)
    return a*a*(3-2*a)

def offsets(v):
    x,y,z=v.T
    x=x-3.1
    r=np.abs(x)
    # Blend the underside back into the submental region, before the neck.
    zone=ease((-y-52)/39)*ease((61-r)/31)*ease((z-108)/15)
    height=ease((152-z)/25)
    # Keep the underside sloping to the natural turn below the jaw.
    under=ease((-y-20+5*ease(r/26))/24)*ease((61-r)/31)*ease((z-94)/29)
    lift=under*height*(1+.20*ease(r/23))
    # Draw the front corners in, leaving the central projection of the chin.
    side=zone*ease((152-z)/17)*ease(r/26)
    return np.column_stack((-np.sign(x)*1.96*side,.93*side,3.2*lift))

def area(v,t):
    a,b,c=v[t].transpose(1,0,2)
    return np.cross(b-a,c-a)

def measure(src,v,t,f):
    delta=v-src
    mask=np.linalg.norm(delta,axis=1)>0
    assert np.max(abs(delta-offsets(src)*f))<.00005
    assert np.array_equal(v[src[:,2]>=152],src[src[:,2]>=152])
    if not mask.any():return
    tri=t[mask[t].any(1)]
    a,b=area(src,tri),area(v,tri)
    norm=lambda x:np.linalg.norm(x,axis=1)
    ratio=norm(b)/norm(a)
    ang=np.degrees(np.arccos(np.clip((a*b).sum(1)/norm(a)/norm(b),-1,1)))
    assert np.min(ratio)>.55 and np.max(ratio)<1.4 and np.max(ang)<26
    roi=(src[:,1]<-75)&(src[:,2]>118)&(src[:,2]<152)
    bottom=lambda verts:verts[roi,2].min()
    front=lambda verts:verts[roi,1].min()
    print('affected',mask.sum(),len(tri),'bounds',src[mask].min(0),src[mask].max(0),
          'bottom raise',bottom(v)-bottom(src),'front regression',front(v)-front(src),
          'peak xyz',abs(delta).max(0),'area ratio',ratio.min(),ratio.max(),'max degrees',ang.max(),flush=True)

levels={'A':.5,'B':1.,'C':1.5}
def build():
    assert Path(bpy.data.filepath).samefile(base)
    v,t=evaluated(face)
    assert v.shape==(24414,3) and t.shape==(48004,3)
    assert np.abs(v-co(keys['F6 | Rear'])).max()<1e-6
    np.savez('check/ref.npz',v=v,t=t)
    Path('check/fixed.json').write_text(json.dumps(preserved()))
    basis=co(keys[0])
    key=face.shape_key_add(name='Chin 01',from_mix=False)
    key.relative_key=keys[0]
    key.value=1
    for tag,f in levels.items():
        key.data.foreach_set('co',((basis+f*offsets(v))*.001).astype('f').ravel())
        face.data.update()
        face.update_tag()
        result,tri=evaluated(face)
        print(tag,flush=True)
        assert np.array_equal(t,tri)
        measure(v,result,t,f)
        scene.render.filepath='//Anna_Chin01'+tag+'_'
        out=wd/f'Anna_F6_12D_Chin01{tag}.blend'
        assert not out.exists()
        bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,copy=True)

def check(tag):
    data=np.load('check/ref.npz')
    v,t=evaluated(face)
    assert np.array_equal(data['t'],t)
    assert preserved()==json.loads(Path('check/fixed.json').read_text())
    measure(data['v'],v,t,levels.get(tag,0))
    if tag in levels:assert keys['Chin 01'].value==1
    print('verified',tag,flush=True)

if sys.argv[-1]=='build':build()
