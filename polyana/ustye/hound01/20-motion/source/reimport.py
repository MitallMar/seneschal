"""Independent check in an empty Blender. Reopen GLB, inspect the evaluated skin."""
from pathlib import Path
import sys, json, math, bpy
import numpy as np
from mathutils import Vector, Matrix
import argparse
import struct
parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
parser.add_argument('--sub',type=int,default=3)
parser.add_argument('--only',nargs='+')
parser.add_argument('--strict',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
d=args.folder.resolve()
data=json.loads((d/'motion.json').read_text())
fps=data['fps']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=fps
sc.render.fps_base=1
raw=(d/'Hound.glb').read_bytes()
doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
for a in doc['animations']:
    tracks=[doc['accessors'][t['input']] for t in a['samplers']]
    assert all(t['count']==len(data['clips'][a['name']]['root']) for t in tracks)
assert len(doc['skins'])==1 and len(doc['skins'][0]['joints'])==32
primitives=[p for m in doc['meshes'] for p in m['primitives']]
if args.strict:assert all('TANGENT' in p['attributes'] for p in primitives)
print('triangles',sum(doc['accessors'][p['indices']]['count']//3 for p in primitives),'primitives',len(primitives))
assert bpy.ops.import_scene.gltf(filepath=str(d/'Hound.glb'),bone_heuristic='BLENDER')=={'FINISHED'}
rig,=[o for o in sc.objects if o.type=='ARMATURE']
mesh,=[o for o in sc.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
anim=rig.animation_data
anim.use_nla=False
assert len(rig.data.bones)==32
assert all(mesh.matrix_world==Matrix.Identity(4) for _ in [None])
assert set(data['clips'])==set(bpy.data.actions.keys())
def xyz(coords):
    x,y,z=coords
    return Vector((x,-z,y))
def co(o):
    r=np.empty(len(o.data.vertices)*3,dtype=np.float32)
    o.data.vertices.foreach_get('co',r)
    return r.reshape(-1,3)
rest=co(mesh)
soles={}
for l,p in data['sole_rest'].items():
    id0=mesh.vertex_groups['Paw'+l].index
    w=[x.index for x in mesh.data.vertices if any(g.group==id0 and g.weight>.99998 for g in x.groups)]
    soles[l]=np.array([j for j in w if abs(rest[j][2])<.00008],dtype=int)
    assert len(soles[l])>0
    assert min(np.linalg.norm(rest[soles[l]]-np.array(xyz(p)),axis=1))<.00001
print('sole samples',{k:len(v) for k,v in soles.items()},'bounds',rest.min(axis=0),rest.max(axis=0))
result={}
poses={}
for name,m in data['clips'].items():
    if args.only and name not in args.only:continue
    a=bpy.data.actions[name]
    anim.action=a
    anim.action_slot=a.slots[0]
    n=len(m['root'])-1
    assert abs(a.frame_range[1]-n)<.001
    floor=(1000,None)
    slip=(0,None)
    tilt=(0,None)
    err=(0,None)
    poses[name]=[]
    for k in range(n*args.sub+1):
        f=k/args.sub
        i=int(f)
        sc.frame_set(i,subframe=f-i)
        deps=bpy.context.evaluated_depsgraph_get()
        points=co(mesh.evaluated_get(deps))
        if points[:,2].min()<floor[0]:floor=(float(points[:,2].min()),f)
        loc=np.array(m['root'][i])*(1-f+i)+np.array(m['root'][min(i+1,n)])*(f-i)
        _,x,z,yaw=loc
        ca=math.cos(yaw)
        sa=math.sin(yaw)
        mat=np.array([[ca,sa,0],[-sa,ca,0],[0,0,1]])
        origin=np.array([x,-z,0])
        def check(key,actual,expected,old):
            e=float(np.linalg.norm(actual-expected))*1000
            return (e,(key,f)) if e>old[0] else old
        for l,pad in soles.items():
            if k%args.sub==0:
                target=xyz(m['paws'][l][i][1:])
                b='Paw'+l
                local=(rig.pose.bones[b].matrix @ rig.data.bones[b].matrix_local.inverted())@xyz(data['paw_rest'][l])
                err=check(l,np.array(local)@mat+origin,np.array(target),err)
            for begin,end in m['contacts'][l]:
                if begin*fps-1e-5<=f<=end*fps+1e-5:
                    coords=points[pad]@mat+origin
                    if abs(f-begin*fps)<1e-5:
                        # Store the actual orientation at the start of this contact.
                        result['_'+l]=coords
                    initial=result['_'+l]
                    shift=float(np.max(np.linalg.norm(coords-initial,axis=1)))*1000
                    if shift>slip[0]:slip=(shift,(l,f))
                    level=float(np.abs(coords[:,2]).max())*1000
                    if level>tilt[0]:tilt=(level,(l,f))
        if k%args.sub==0:
            for tag,bone in [('fang','Head'),('fangR','Head'),('chin','Jaw')]:
                local=(rig.pose.bones[bone].matrix @ rig.data.bones[bone].matrix_local.inverted())@xyz(data[tag+'_rest'])
                err=check(tag,np.array(local)@mat+origin,np.array(xyz(m[tag][i][1:])),err)
            poses[name].append(np.array([b.matrix[:] for b in rig.pose.bones]))
    result[name]={'floor_mm':[floor[0]*1000,floor[1]],'slip_mm':slip,'tilt_mm':tilt,'marker_error_mm':err}
    print(name,result[name],flush=True)
result={k:v for k,v in result.items() if not k.startswith('_')}
(out:=d/'measured.json').write_text(json.dumps(result,indent=2))
for a,b in [('prepare','strike'),('prepare','miss'),('start','run'),('run','stop'),('prepare','interrupt'),
            ('strike','alert'),('miss','alert'),
            ('alert','start'),('stop','prepare'),('alert','hit'),('hit','alert'),('alert','fall'),
            ('alert','left90'),('left90','alert'),('alert','left180'),('left180','alert'),
            ('alert','right90'),('right90','alert'),('alert','right180'),('right180','alert'),
            ('alert','walkIn'),('walkIn','walk'),('walk','walkOut'),('walkOut','alert'),
            ('alert','trotIn'),('trotIn','trot'),('trot','trotOut'),('trotOut','alert'),
            ('walk','walkTrot'),('walkTrot','trot'),('trot','trotWalk'),('trotWalk','walk'),
            ('trot','trotRun'),('trotRun','run'),('run','runTrot'),('runTrot','trot'),('stop','alert'),('alert','prepare'),('interrupt','alert')]+[(a,a) for a,b in data['clips'].items() if b['loop']]:
    if a not in poses or b not in poses:continue
    e=float(np.abs(poses[a][-1]-poses[b][0]).max())
    print('seam',a,b,e)
    if args.strict:assert e<.00005,(a,b,e)
if 'strike' in poses and 'miss' in poses:
    delta=np.abs(np.array(poses['strike'][:18])-np.array(poses['miss'][:18])).max()
    print('contact shared',delta)
    if args.strict:assert delta<.00005
if args.strict:
    for name,row in result.items():
        assert row['slip_mm'][0]<5 and row['tilt_mm'][0]<5 and row['floor_mm'][0]>-5 and row['marker_error_mm'][0]<.08,name
print('M2_MOTION_TESTED',len(result),'subsamples',args.sub)
