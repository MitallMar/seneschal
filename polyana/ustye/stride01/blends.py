"""Layer named actions in a new copy of the exact source armature. No reskin."""
import bpy,sys,numpy as np,json
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kosohod01'))
from core import read,write,source,digest,decode,bones,norm,ROT,mv,buf

def animation(rig,name,motion,names,parents):
    a=bpy.data.actions.new(name)
    a.use_fake_user=True
    slot=a.slots.new(id_type='OBJECT',name=rig.name)
    lay=a.layers.new('Movement')
    strip=lay.strips.new(type='KEYFRAME')
    bag=strip.channelbag(slot,ensure=True)
    time=np.arange(1.,len(motion)+1.)
    for j,key in enumerate(names):
        b=rig.pose.bones[key]
        assert b.rotation_mode=='QUATERNION',(key,b.rotation_mode)
        M=np.array(b.bone.matrix_local)
        glob=motion[:,j]
        delta=glob if j==0 else np.linalg.inv(motion[:,parents[j]])@glob
        basis=np.linalg.inv(M)@delta@M
        q=np.array([list(Matrix(m).to_quaternion()) for m in basis])
        q[1:]*=np.cumprod(np.where((q[1:]*q[:-1]).sum(-1,keepdims=True)<0,-1.,1.),axis=0)
        for tag,arr in [('location',basis[:,:3,3]),('rotation_quaternion',q),('scale',np.ones((len(q),3)))]:
            for i,channel in enumerate(arr.T):
                curve=bag.fcurves.new(b.path_from_id(tag),index=i)
                curve.keyframe_points.add(len(q))
                curve.keyframe_points.foreach_set('co',np.column_stack([time,channel]).astype('f').ravel())
                for p in curve.keyframe_points:p.interpolation='LINEAR'
                curve.update()
    return a

def rig_obj():
    rig,=[obj for obj in bpy.context.scene.objects if obj.type=='ARMATURE']
    return rig

def activate(rig,action):
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]

def check(packet,names,r,first):
    s=bpy.context.scene
    rig=rig_obj()
    assert len(bpy.data.actions)==len(r['clips']) and set(rig.data.bones.keys())==set(names)
    assert any(o.type=='MESH' and any(d.type=='ARMATURE' for d in o.modifiers) for o in s.objects)
    assert len([im for im in bpy.data.images if im.packed_file])>=3
    err=0.
    frames=0
    rest=np.array([list(map(list,rig.data.bones[k].matrix_local)) for k in names])
    for a in bpy.data.actions:
        act=a.name
        activate(rig,a)
        m=packet[act]
        assert abs(a.frame_range[1]-a.frame_range[0]+1-len(m))<.001
        for n in range(len(m)):
            s.frame_set(int(a.frame_range[0])+n)
            obs=np.array([list(map(list,rig.pose.bones[k].matrix)) for k in names])
            pred=m[n]@rest
            err=max(err,float(np.max(abs(pred-obs))))
            frames+=1
    assert err<.00005,(first,err)
    return dict(clips=len(r['clips']),samples=frames,matrix_error=err)

def bake(work,base,dst,key):
    src=source(work,key,'rig' if key in ['K01','K02'] else 'master')
    path=dst/key/(key+'.blend')
    assert not path.exists()
    path.parent.mkdir(parents=True,exist_ok=True)
    folder=base/key
    packet=np.load(folder/'poses.npz')
    r=read(folder/'route.json')
    names,parents=bones(decode(folder/(key+'.glb'))[0])
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    rig=rig_obj()
    for a in bpy.data.actions:a.use_fake_user=True
    for name,row in r['clips'].items():
        if row['source']:assert name in bpy.data.actions
        else:animation(rig,name,packet[name],names,parents)
    example=dict(K01='Poise',K02='Draw',K03='Strain',K04='Press')[key]
    active=bpy.data.actions[r['roles'][example]]
    activate(rig,active)
    s=bpy.context.scene
    s.frame_start=1
    s.frame_end=int(active.frame_range[1])
    s.frame_set(1)
    s.render.filepath='//'+key+'-preview.png'
    rig['Start_action']=active.name
    rig['Route']='route.json'
    rig['Parent_scale_in_game']=r['parent_scale']
    for o in s.objects:
        if o.type=='ARMATURE':
            o.hide_set(False)
            o.show_in_front=False
            o.select_set(True)
            bpy.context.view_layer.objects.active=o
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.overlay.show_overlays=False
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    blend=check(packet,names,r,'blend')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps=30
    f=folder/(key+'.glb')
    assert bpy.ops.import_scene.gltf(filepath=str(f),bone_heuristic='BLENDER',merge_vertices=False)=={'FINISHED'}
    rig=rig_obj()
    for track in rig.animation_data.nla_tracks:track.mute=True
    glb=check(packet,names,r,'glb')
    ob,=[o for o in bpy.context.scene.objects if o.type=='MESH' and any(d.type=='ARMATURE' for d in o.modifiers)]
    assert len(ob.data.uv_layers)>0 and all(abs(sum(g.weight for g in v.groups)-1.)<.0001 for v in ob.data.vertices)
    g,raw=decode(f)
    att=g['meshes'][0]['primitives'][0]['attributes']
    loc=buf(g,raw,att['POSITION'])@ROT
    owner=buf(g,raw,att['JOINTS_0'])[:,0]
    assert len(loc)==len(ob.data.vertices)
    err=0.
    for a in bpy.data.actions:
        activate(rig,a)
        m=packet[a.name]
        for j in sorted(set([0,len(m)//2,len(m)-1])):
            bpy.context.scene.frame_set(int(a.frame_range[0])+j)
            deps=bpy.context.evaluated_depsgraph_get()
            mesh=ob.evaluated_get(deps).data
            p=np.empty(3*len(loc),'f')
            mesh.vertices.foreach_get('co',p)
            delta=p.reshape(-1,3)-(mv(m[j,owner,:3,:3],loc)+m[j,owner,:3,3])
            err=max(err,float(norm(delta).max()))
    assert err<.00003,err
    write(folder/'blender.json',dict(blend=blend,glb=glb,skin_mm=err*1000,sha256=digest(path)))
    print('BAKED',key,blend,glb,'skin mm',err*1000,flush=True)

args=sys.argv[sys.argv.index('--')+1:]
for key in args[3:]:bake(*map(Path,args[:3]),key)
