"""Apply the M2 armature to the artist's current .blend. Blender 5.2 in background."""
from pathlib import Path
import sys
import bpy
import numpy as np
import argparse
import time
sys.path.insert(0,str(Path(__file__).parent))
from clips import *

sc=bpy.context.scene
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path)
parser.add_argument('--full',action='store_true')
parser.add_argument('--controls',action='store_true',help='Include optional Dog baseline actions')
parser.add_argument('--rest',type=Path)
parser.add_argument('--scale',type=float,default=1,help='Bake uniform form scale into joints, mesh and routes')
parser.add_argument('--reference',type=Path,help='Use the same fall height as the reference H level')
parser.add_argument('--only',nargs='+')
parser.add_argument('--no-join',action='store_true')
parser.add_argument('--plates',action='store_true',help='Use matched shoulder and blade roots')
parser.add_argument('--no-export',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
if args.rest:R.update({k:V(d) for k,d in json.loads(args.rest.read_text()).items()})
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
sc.render.fps=FPS
sc.render.fps_base=1
sc.frame_start=0
sc.frame_end=N
B=layout()
start_time=time.perf_counter()

def active(obj):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)

def setup():
    data=bpy.data.armatures.new('HoundRig')
    rig=bpy.data.objects.new('Skeleton',data)
    sc.collection.objects.link(rig)
    active(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(h,t,p) in B.items():
        b=data.edit_bones.new(name)
        b.head=h*args.scale
        b.tail=t*args.scale
        if p:b.parent=data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.show_in_front=False
    data.display_type='STICK'
    return rig

def mix(x,stops):
    """C1 weights across anatomical rings."""
    if x<=stops[0][0]:return {stops[0][1]:1.}
    for (a,A),(b,B) in zip(stops,stops[1:]):
        if x<=b:
            t=fade(x,a,b)
            if A==B:return {A:1.}
            return {A:1-t,B:t}
    return {stops[-1][1]:1.}

def weights(part,p):
    x,y,z=p
    part,_,l=part.partition('.')
    if part in ('Head','Jaw'):return {part:1}
    if part=='Ear':return {part+l:1}
    if part=='Plate':return {'Scap'+l:.25,'Chest':.75}
    if part in ('Body','Ridge'):
        return mix(y,[(-1.07,'Tail3'),(-.92,'Tail2'),(-.756,'Tail1'),(-.63,'Tail0'),(-.485,'Pelvis'),
            (-.285,'Pelvis'),(-.106,'Lumbar'),(.148,'Ribs'),(.30,'Chest'),(.427,'Chest'),
            (.572,'Neck'),(.73,'Head')])
    if part.startswith('Paw'):return {'Paw'+part[3]+l:1}
    if part=='Fore':
        w=mix(z,[(.085,'PawF'),(.128,'Carpus'),(.14,'Carpus'),(.208,'Radius'),(.384,'Radius'),
            (.562,'Arm'),(.62,'Arm'),(.788,'Scap'),(.946,'Scap')])
        w={k+l:a for k,a in w.items()}
        t=fade(z,.75,.98)*.73
        if t:w={**{k:a*(1-t) for k,a in w.items()},'Chest':t}
        if args.plates:
            # The keratin lip and the skin under it travel together.
            f=fade(z,.572,.742)*fade(y,.118,.324)
            if f:
                w={k:a*(1-f) for k,a in w.items()}
                for k,amount in [('Scap'+l,.25),('Chest',.75)]:w[k]=w.get(k,0)+f*amount
        return w
    if part=='Hind':
        w=mix(z,[(.085,'PawH'),(.147,'Tarsus'),(.247,'Tarsus'),(.347,'Shin'),(.417,'Shin'),(.584,'Thigh'),(.72,'Thigh')])
        w={k+l:a for k,a in w.items()}
        t=fade(z,.629,.93)*.94
        if t:w={**{k:a*(1-t) for k,a in w.items()},'Pelvis':t}
        return w
    raise ValueError(part)

def skin(rig):
    meshes=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
    print('Mesh objects',[(o.name,len(o.data.vertices)) for o in meshes])
    soles={}
    for o in meshes:
        assert o.matrix_world==M.Identity(4)
        groups={key:o.vertex_groups.new(name=key) for key in B}
        assert all(g.name==k for k,g in groups.items())
        for vert in o.data.vertices:
            w=weights(o.name,vert.co)
            assert len(w)<=4 and abs(sum(w.values())-1)<.00001
            for key,amount in w.items():
                if amount>1e-6:groups[key].add([vert.index],amount,'REPLACE')
        if o.name.startswith('Paw'):
            l=o.name[3]+o.name[-1]
            candidates=sorted((vert.co.copy() for vert in o.data.vertices if abs(vert.co.z)<.00008),key=lambda p:(p-ball(l)).length)
            assert candidates, o.name
            soles[l]=gd(candidates[0]*args.scale)
        if args.scale!=1:
            o.data.transform(M.Diagonal((args.scale,args.scale,args.scale,1.)))
        if args.scale!=1 and any(len(p.vertices)>4 for p in o.data.polygons):
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()
    if not args.no_join:
        active(meshes[0])
        for o in meshes:o.select_set(True)
        bpy.ops.object.join()
        meshes=[bpy.context.object]
        meshes[0].name='Hound'
        meshes[0].data.name='Hound'
    for o in meshes:
        o.parent=rig
        mod=o.modifiers.new('Skin','ARMATURE')
        mod.object=rig
        mod.use_deform_preserve_volume=False
    return soles

def build_floor_model():
    """Limit the roll by the lowest actual skinned vertex at each key."""
    table={key:[] for key in B}
    count=0
    for o in sc.objects:
        if o.type!='MESH' or o.hide_render: continue
        vg={g.index:g.name for g in o.vertex_groups if g.name in B}
        for vert in o.data.vertices:
            for g in vert.groups:
                if g.group in vg and g.weight>0:
                    key=vg[g.group]
                    entry=[count,g.weight,*(vert.co-B[key][0])]
                    table[key].append(entry)
            count+=1
    prepared={}
    for key,rows in table.items():
        if rows:
            a=np.asarray(rows,dtype='d')
            prepared[key]=(a[:,0].astype(int),a[:,1],a[:,2:])
    def floor(pose):
        z=np.zeros(count)
        for key,(idx,w,pts) in prepared.items():
            pos,rot=pose[key]
            row=rot.to_matrix()[2]
            height=pos.z+pts[:,0]*row[0]+pts[:,1]*row[1]+pts[:,2]*row[2]
            z[idx]+=w*height
        return float(z.min())
    return floor

def action_data(rig,name):
    a=bpy.data.actions.new(name)
    a.use_fake_user=True
    slot=a.slots.new('OBJECT',rig.name)
    strip=a.layers.new('Motion').strips.new(type='KEYFRAME')
    bag=strip.channelbag(slot,ensure=True)
    return a,slot,bag

def push(bag,key,values):
    a=np.array(values,dtype='f')
    xs=np.arange(len(a),dtype='f')
    for j in range(a.shape[1]):
        fc=bag.fcurves.new(data_path=key,index=j)
        fc.keyframe_points.add(len(a))
        fc.keyframe_points.foreach_set('co',np.stack([xs,a[:,j]],axis=1).ravel())
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        fc.update()

def seconds(i): return round(i/FPS,8)
def fill(rig,clip,n,fn,loop,events):
    a,slot,bag=action_data(rig,clip)
    meta=dict(duration=seconds(n),loop=loop,root=[],fang=[],fangR=[],chin=[],paws={l:[] for l in LEGS},
        events=[dict(t=seconds(i),name=name) for i,name in events],contacts={l:[] for l in LEGS})
    rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
    channels={key:([],[]) for key in B}
    previous={}
    hold={}
    measure=build_floor_model() if clip=='fall' else None
    ref=json.loads(args.reference.read_text())['clips']['fall']['roll_z'] if measure and args.reference else None
    if measure:meta['roll_z']=[]
    for i in range(n+1):
        p=fn(i)
        table=p.pose()
        if measure:
            dz=0.
            if p.collapse>0:
                bank=Y(p.collapse)
                center=v(0,0,.46)
                for key,(pos,rot) in table.items():
                    if key!='Root':table[key]=(center+bank@(pos-center),bank@rot)
                dz=ref[i] if ref else round(-measure(table),7)
                for key,(pos,rot) in table.items():
                    if key!='Root':pos.z+=dz
                p.root.x=.355*sin(radians(p.collapse))
            meta['roll_z'].append(round(dz,7))
        t=seconds(i)
        meta['root'].append([t,round(p.root.x,7),round(-p.root.y,7),round(radians(p.yaw),8)])
        for k,b,point in [('fang','Head',R['fang']),('fangR','Head',spt('fang',1)),('chin','Jaw',R['chin'])]:
            meta[k].append([t,*gd(p.world(p.mapped(b,point)))])
        for l,g in p.goals.items():
            pos=p.world(p.mapped('Paw'+l,v(ball(l).x,ball(l).y,0)))
            meta['paws'][l].append([t,*gd(pos)])
            if g.g:
                assert abs(pos.z)<.00003,(clip,i,l,pos)
                if l not in hold:
                    hold[l]=(i,pos)
                assert (pos-hold[l][1]).length<.00002,(clip,i,l,pos,hold[l])
            if l in hold and (not g.g or i==n):
                meta['contacts'][l].append([seconds(hold.pop(l)[0]),seconds(i-int(not g.g))])
        actual={}
        for key,(h,d,parent) in B.items():
            target,rot=table[key]
            m=rot.to_matrix().to_4x4()@rest[key]
            m.translation=target*args.scale
            actual[key]=m
            if parent:
                basis=rest[key].inverted()@rest[parent]@actual[parent].inverted()@m
            else:
                basis=rest[key].inverted()@m
            q=basis.to_quaternion().normalized()
            if key in previous and previous[key].dot(q)<0:q.negate()
            previous[key]=q.copy()
            channels[key][0].append(tuple(basis.translation))
            channels[key][1].append(tuple(q))
    for key,(loc,rot) in channels.items():
        path=rig.pose.bones[key].path_from_id()
        push(bag,path+'.location',loc)
        push(bag,path+'.rotation_quaternion',rot)
    print(clip,'contacts',meta['contacts'],'end',meta['root'][-1],flush=True)
    return (a,slot),meta

def make():
    rig=setup()
    soles=skin(rig)
    print('rigged after',round(time.perf_counter()-start_time,3),flush=True)
    meta={'fps':FPS,'sole_rest':soles,'paw_rest':{l:gd(v(ball(l).x,ball(l).y)) for l in LEGS},
          'fang_rest':gd(R['fang']),'fangR_rest':gd(spt('fang',1)),'chin_rest':gd(R['chin']),'clips':{}}
    lib=library(args.full,args.controls)
    if args.only:lib={k:lib[k] for k in args.only}
    actions={}
    for key,defs in lib.items():actions[key],meta['clips'][key]=fill(rig,key,*defs)
    if args.full:
        from gaits import BRIDGES
        seams={name:[a,b] for name,(a,b,_,_) in BRIDGES.items()}
        seams.update(start=['stand','run'],stop=['run','stand'],prepare=['stand','hold'],
                     interrupt=['hold','stand'],strike=['hold','stand'],miss=['hold','stand'],
                     fall=['stand','fallen'])
        for key in meta['clips']:
            same=key if key in ['walk','run','trot'] else 'stand'
            meta['clips'][key]['states']=seams.get(key,[same,same])
    if args.scale!=1:
        assert 'fall' not in meta['clips'] and args.scale>0
        meta['scale_baked']=args.scale
        def scaled(p):return [round(x*args.scale,7) for x in p]
        for k in ['fang_rest','fangR_rest','chin_rest']:meta[k]=scaled(meta[k])
        for l,p in meta['paw_rest'].items():meta['paw_rest'][l]=scaled(p)
        for clip in meta['clips'].values():
            for row in clip['root']:row[1:3]=scaled(row[1:3])
            for seq in [clip['fang'],clip['fangR'],clip['chin'],*clip['paws'].values()]:
                for row in seq:row[1:]=scaled(row[1:])
    (out/'motion.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    anim=rig.animation_data_create()
    first=next(iter(lib))
    anim.action,anim.action_slot=actions[first]
    sc.frame_end=lib[first][0]
    sc.frame_set(0)
    active(rig)
    print('keyed after',round(time.perf_counter()-start_time,3),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hound.blend'),compress=True)
    if not args.no_export:
        ok=bpy.ops.export_scene.gltf(
            filepath=str(out/'Hound.glb'),export_format='GLB',export_normals=True,export_tangents=True,
            export_vertex_color='NONE',export_texcoords=True,export_materials='EXPORT',
            export_animation_mode='ACTIONS',export_animations=True,export_frame_range=False,
            export_force_sampling=True,export_optimize_animation_size=False,
            export_anim_single_armature=True,export_skins=True,export_influence_nb=4,
            export_leaf_bone=False,export_all_influences=False,export_yup=True,export_morph=False)
        assert ok=={'FINISHED'}
    print('M2_MOTION_WRITTEN',len(meta['clips']),len(B),round(time.perf_counter()-start_time,3))
make()
