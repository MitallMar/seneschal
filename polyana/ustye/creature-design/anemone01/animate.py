"""Add two optional actions to the packed 1K master. Original vertices and clips stay intact."""
from pathlib import Path
import numpy as np,sys,json,hashlib,time
import bpy
from math import radians
from mathutils import Quaternion
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'spitter01')]
from score import score,KEYS,LENGTHS,LIMIT
import model,pilot
from out import export
s=bpy.context.scene
rig=bpy.data.objects['Spitter']
objects={o.name:o for o in s.objects if o.type=='MESH'}
valve=rig.pose.bones['Valve']
sha=lambda b:hashlib.sha256(b).hexdigest()
def get_coords(pts):
    xyz=np.empty((len(pts),3),'f')
    pts.foreach_get('co',xyz.ravel())
    return xyz
def prop(b,k,v,frame):
    b[k]=float(v)
    b.keyframe_insert(data_path='["'+k+'"]',frame=frame,group=b.name)
def guard():
    def raw(c,k,n,t='f'):
        b=np.empty(len(c)*n,t)
        c.foreach_get(k,b)
        return b.tobytes()
    data={}
    for name,o in objects.items():
        m=o.data
        b=raw(m.vertices,'co',3)+raw(m.loops,'vertex_index',1,'i')+raw(m.polygons,'loop_start',1,'i')
        b+=raw(m.uv_layers.active.data,'uv',2)+raw(m.color_attributes['Wash'].data,'color',4)
        b+=str([[(g.group,g.weight)for g in v.groups]for v in m.vertices]).encode()
        if m.shape_keys:
            for k in m.shape_keys.key_blocks:
                if k.name not in KEYS:b+=k.name.encode()+raw(k.data,'co',3)
        data[name]=sha(b)
    data['rest']=sha(str([(b.name,b.parent.name if b.parent else '',list(map(list,b.matrix_local)))for b in rig.data.bones]).encode())
    for name in model.LENGTHS:
        a=bpy.data.actions[name]
        curves=[(f.data_path,f.array_index,[(k.interpolation,*k.co,*k.handle_left,*k.handle_right)for k in f.keyframe_points])
                for l in a.layers for st in l.strips for ch in st.channelbags for f in ch.fcurves
                if not any('["'+k+'"]' in f.data_path for k in KEYS)]
        data[name]=sha(str(curves).encode())
    for im in bpy.data.images:
        if im.name.startswith('M6_'):data[im.name]=sha(im.packed_file.data)
    return data
def setup():
    for k in KEYS:
        valve[k]=0.
        valve.id_properties_ui(k).update(min=0.,max=1.,default=0.)
    # Valve01 layout. No vertex on the shared back ring belongs to two drivers.
    for name,start,stride in [('Body',7227,488),('Teeth',0,12*12)]:
        obj=objects[name]
        keys=obj.data.shape_keys.key_blocks
        basis=get_coords(keys['Basis'].data)
        opened=get_coords(keys['Petals'].data)
        assert len(basis)==start+stride*5,(name,len(basis))
        assert not np.any(opened[:start]!=basis[:start])
        for i,k in enumerate(KEYS):
            mask=slice(start+i*stride,start+(i+1)*stride)
            v=basis.copy()
            v[mask]+=LIMIT*(opened[mask]-basis[mask])
            assert np.linalg.norm(v-basis,axis=1).max()>.01
            key=obj.shape_key_add(name=k,from_mix=False)
            key.data.foreach_set('co',v.ravel())
            d=key.driver_add('value').driver
            d.type='AVERAGE'
            var=d.variables.new();var.type='SINGLE_PROP'
            var.targets[0].id=rig
            var.targets[0].data_path='pose.bones["Valve"]["'+k+'"]'
    # Prevent a last twitch from sticking when changing Blender actions.
    for name,n in model.LENGTHS.items():
        model.activate(rig,name)
        for k in KEYS:
            for f in (1,n+1):prop(valve,k,0.,f)
def apply(controls,f):
    for i,name in enumerate(('Mantle','Flex','Bend','Arch','Crown')):
        pb=rig.pose.bones[name]
        pitch,roll,yaw=controls['wave'][i]
        q=Quaternion((0,0,1),radians(yaw))@Quaternion((0,1,0),radians(roll))@Quaternion((1,0,0),radians(pitch))
        if i==4:q=q@Quaternion(model.tube(model.TIP)[2].tolist(),radians(controls['twist']))
        local=pb.bone.matrix_local.to_quaternion()
        pb.rotation_quaternion=(local.inverted()@q@local).normalized()
        pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
    valve.scale=(controls['scale'],1.,controls['scale'])
    valve.keyframe_insert(data_path='scale',frame=f,group=valve.name)
    prop(valve,'Petals',controls['petals'],f)
    for k,v in zip(KEYS,controls['lips']):
        assert 0<=v<=LIMIT
        prop(valve,k,v/LIMIT,f)
    for side in 'LR':
        pb=rig.pose.bones['Socket.'+side]
        for k in model.MORPHS:prop(pb,k,controls[side] if k=='Inflate' else 0.,f)
def add_action(name,n):
    a=bpy.data.actions.new(name)
    rig.animation_data.action=a
    for tick in range(n+1):apply(score(name,tick),tick+1)
    for group in a.layers[0].strips[0].channelbags:
        for fc in group.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    a.use_fake_user=True
    a.use_frame_range=True;a.frame_start=1;a.frame_end=n+1
    cues=([('Drift',0),('Left lip',176),('Listen',407),('Release',494),('Right lip',720),('Hold',785),('Return',934)]
          if name=='Anemone' else [('Left',70),('Right',169),('Return',242)])
    for label,tick in cues:a.pose_markers.new(label).frame=tick+1
def build(out):
    assert sha(Path(bpy.data.filepath).read_bytes())=='7e4dd412a43f8574a0a999420c9e6a39ede65c2c110a4ce71ffdd5b1b8dbecad'
    out.mkdir(exist_ok=False)
    before=guard()
    (out/'basis.json').write_text(json.dumps(before))
    setup()
    for name,n in LENGTHS.items():add_action(name,n)
    model.activate(rig,'Anemone')
    assert before==guard()
    note=bpy.data.texts.new('Актиния')
    note.write('Anemone — 18 секунд покоя, Attend — 5 секунд осмотра. 60 Гц.\nНа кости Valve общий ключ Petals и пять локальных Lip1–Lip5. Для атаки локальные каналы обнулены.\nМатериал мешков Б+ работает в сцене Godot. В Blender видна основа Б 1К.')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Anemone.blend'),compress=True)
def poses(name,steps):
    model.activate(rig,name)
    for tick in steps:
        s.frame_set(int(tick)+1,subframe=float(tick-int(tick)))
        g=bpy.context.evaluated_depsgraph_get()
        yield tick,{k:model.evaluated(o,g) for k,o in objects.items()}
def collision(x,faces):
    trees={k:pilot.tree(v,faces[k])for k,v in x.items()}
    faults=[]
    for k in ['Body','Teeth','Bellows.L','Bellows.R']:
        hits=pilot.hits(trees[k],faces[k])
        if hits:faults.append([k,len(hits),hits[0]])
    count=len(set(j//15 for _,j in trees['Body'].overlap(trees['Teeth'])))
    if count!=60:faults.append(['loose',60-count])
    for key in ['Bellows.L','Bellows.R','Hood.L','Hood.R']:
        if trees[key].overlap(trees['Teeth']):faults.append(['teeth',key])
        contacts=trees['Body'].overlap(trees[key])
        if contacts and key.startswith('Bellows'):faults.append(['body',key,len(contacts)])
        if any(i>=85*81 for i,j in contacts):faults.append(['lip',key])
    for side in 'LR':
        hit=trees['Bellows.'+side].overlap(trees['Hood.'+side])
        if hit:faults.append(['hood',side,len(hit)])
    return faults
def inspect(out,quick):
    assert guard()==json.loads((out/'basis.json').read_text())
    faces={k:[tuple(p.vertices)for p in o.data.polygons]for k,o in objects.items()}
    rest=get_coords(objects['Body'].data.vertices)
    support=rest[:,2]<.1
    stats={}
    for name,n in LENGTHS.items():
        steps=sorted(set(list(range(0,n+1,19))+[n])) if quick else range(n+1)
        issues=[];slip=dev=0.;pos=[];old=None;vel=acc=0.;prev=None
        if not quick:
            stream={k:np.lib.format.open_memmap(out/(name+'-'+k+'.npy'),mode='w+',dtype='f',shape=(n+1,len(o.data.vertices),3))for k,o in objects.items()}
        for f,x in poses(name,steps):
            if f==0:start=x
            errs=collision(x,faces)
            if errs:issues.append([f,errs])
            if not quick:
                for k,v in x.items():stream[k][f]=v
            slip=max(slip,float(np.linalg.norm(x['Body'][support]-rest[support],axis=1).max()))
            p,d=model.muzzle(rig)
            values=score(name,f)
            expected=[values['petals']]+[v/LIMIT for v in values['lips']]
            for k in ('Body','Teeth'):
                actual=[v.value for v in objects[k].data.shape_keys.key_blocks][1:]
                dev=max(dev,float(abs(np.array(actual)-expected).max()))
            pos.append([f,*p.tolist(),*d.tolist(),*actual,values['L'],values['R']])
            if old is not None:
                vels={k:(x[k]-old[k])*60/(f-last)for k in x}
                vel=max(vel,max(float(np.linalg.norm(v,axis=1).max())for v in vels.values()))
                if prev:acc=max(acc,max(float(np.linalg.norm(v-prev[k],axis=1).max())*60/(f-last)for k,v in vels.items()))
                prev=vels
            old=x;last=f
        loop=max(float(abs(start[k]-v).max())for k,v in x.items())
        stats[name]=dict(count=len(steps),drift=slip,peak_mps=vel,peak_acc=acc,loop=loop,max_weight_error=dev,errors=issues,samples=pos)
        print(name,len(steps),'FAULTS',len(issues),issues[:2],'slip',slip,'weights',dev,'loop',loop,'v',vel,'acc',acc,flush=True)
    (out/('pilot.json' if quick else 'check.json')).write_text(json.dumps(stats))
    assert all(not x['errors'] and x['drift']<1e-6 and x['max_weight_error']<.0001 and x['loop']<1e-6 for x in stats.values())
    if not quick:
        perturbed={k:v.copy()for k,v in start.items()}
        perturbed['Teeth']+=np.array([0.,0.,.6])
        assert any(p[0]=='loose' for p in collision(perturbed,faces))
        print('NEGATIVE OK')
def between(out):
    assert guard()==json.loads((out/'basis.json').read_text())
    faces={k:[tuple(p.vertices)for p in o.data.polygons]for k,o in objects.items()}
    rest=get_coords(objects['Body'].data.vertices)
    support=rest[:,2]<.1
    stats={}
    for name,n in LENGTHS.items():
        errors=[];peak=0.;slip=0.
        for f,x in poses(name,(i+.5 for i in range(n))):
            faults=collision(x,faces)
            if faults:errors.append([f,faults])
            slip=max(slip,float(np.linalg.norm(x['Body'][support]-rest[support],axis=1).max()))
            a,b=(objects[key].data.shape_keys.key_blocks for key in ('Body','Teeth'))
            peak=max(peak,max(abs(a[k].value-b[k].value) for k in ['Petals']+KEYS))
        print(name,n,'FAULTS',len(errors),'slip',slip,'linked',peak,flush=True)
        stats[name]=dict(count=n,errors=errors,slip=slip,delta=peak)
    (out/'between.json').write_text(json.dumps(stats))
    assert all(not x['errors'] and x['slip']<1e-6 and x['delta']<1e-6 for x in stats.values())
def save_glb(out):
    assert guard()==json.loads((out/'basis.json').read_text())
    model.activate(rig,'Anemone')
    info=export(out,rig,True)
    assert len(info['clips'])==10 and info['morphs']==20 and info['triangles']==28114
if __name__=='__main__':
    dest,mode=sys.argv[-2:]
    out=Path(dest)
    if mode=='build':build(out)
    elif mode=='export':save_glb(out)
    elif mode=='between':between(out)
    else:inspect(out,mode=='pilot')
    print('ANEMONE OK',mode)
