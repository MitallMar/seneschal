"""Generate, then key and re-open the editable scene independently in Blender."""
import sys,math,hashlib
import numpy as np
from pathlib import Path
src,out=map(Path,sys.argv[-2:])
sys.path.insert(0,str(Path(__file__).parent))
N=330
def generate():
    import motion as m,prey
    m.load(src)
    points=[];animal=[];wire=[]
    for i in range(N):
        b=m.pose(i/60);r=prey.rat(i/60,b)
        points.append([b[n] for n in m.names]);animal.append(list(r.values()))
        wire.append(np.vstack(prey.rings(r)))
    np.savez(out/'Score.npz',rig=points,rat=animal,names=m.names,limbs=list(r),
        rings=wire,counts=list(map(len,prey.rings(r))))
if '--make' in sys.argv:
    generate();sys.exit()
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sc=bpy.context.scene
score=np.load(out/'Score.npz')
names=score['names'].tolist();limbs=score['limbs'].tolist()
rig=bpy.data.objects['Хлопун • скелет']
bed=bpy.data.objects['Ложе • пять выемок']
ref=src/'ClapperFrame.blend'
assert hashlib.sha256(ref.read_bytes()).hexdigest().startswith('9189f2ddbbee')
def rat_parent(n):
    p={'Thorax':'','Chest':'Thorax','Neck':'Chest','Head':'Neck','Sternum':'Thorax','Rump':'Thorax'}
    if n in p:return p[n]
    if n.startswith('Tail'):return 'Tail%02d'%(int(n[-2:])-1) if n!='Tail00' else 'Rump'
    if n.startswith('Ear'):return 'Head'
    if n.endswith('Socket'):return 'Chest' if n.startswith('Fore') else 'Thorax'
    for k,j in [('Upper','Socket'),('Lower','Upper'),('Paw','Lower')]:
        if n.endswith(k):return n[:-len(k)]+j
    raise KeyError(n)
def animal():
    a=bpy.data.armatures.new('Скребок • 20 см')
    obj=bpy.data.objects.new('Скребок • каркас',a)
    sc.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True);obj.show_in_front=True;a.display_type='OCTAHEDRAL'
    bpy.ops.object.mode_set(mode='EDIT')
    for n,(x,y) in zip(limbs,score['rat'][0]):
        b=a.edit_bones.new(n);b.head=x*.01;b.tail=y*.01
        par=rat_parent(n)
        if par:
            b.parent=a.edit_bones[par];b.use_connect=(b.parent.tail-b.head).length<1.e-6
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in a.bones:
        b.color.palette='CUSTOM'
        b.color.custom.normal=(.99,.86,.61);b.color.custom.select=(1.,.55,.16);b.color.custom.active=(1,1,1)
    groups={};edges=[];offset=0
    for i,size in enumerate(score['counts'].tolist()):
        links=['Thorax']*size
        if i==3 or i in (4,7):links=['Head']*size
        if i in (5,8):links[:3]=['Head']*3
        if i in (6,9):links[:2]=['Head']*2
        for j,k in enumerate(links):
            groups.setdefault(k,[]).append(offset+j)
            if j:edges.append((offset+j-1,offset+j))
        offset+=size
    mesh=bpy.data.meshes.new('Обручи • мерка груди')
    mesh.from_pydata(score['rings'][0]*.01,edges,[]);mesh.update()
    wire=bpy.data.objects.new(mesh.name,mesh);sc.collection.objects.link(wire)
    wire.show_in_front=True;wire.hide_select=True
    for k,indices in groups.items():wire.vertex_groups.new(name=k).add(indices,1.,'REPLACE')
    wire.modifiers.new('Follow','ARMATURE').object=obj
    return obj
def action(obj,names,samples,title,moving=False):
    ad=obj.animation_data_create()
    if ad.action:ad.action.use_fake_user=True
    act=bpy.data.actions.new(title)
    slot=act.slots.new('OBJECT',obj.name)
    ad.action=act;ad.action_slot=slot
    bag=act.layers.new('Кости').strips.new(type='KEYFRAME').channelbags.new(slot)
    def write(pb,channel,samples):
        for j,values in enumerate(np.array(samples).T):
            curve=bag.fcurves.new(pb.path_from_id(channel),index=j)
            curve.keyframe_points.add(N)
            curve.keyframe_points.foreach_set('co',np.column_stack((np.arange(1,N+1),values)).astype('f').ravel())
            for p in curve.keyframe_points:p.interpolation='LINEAR'
            curve.update()
    rest={b.name:b.matrix_local.to_quaternion() for b in obj.data.bones}
    order=sorted(names,key=lambda n:len(obj.data.bones[n].parent_recursive))
    world={}
    for n in order:
        k=names.index(n);pb=obj.pose.bones[n];pb.rotation_mode='QUATERNION'
        b=pb.bone;mat=rest[n]
        r=b.tail_local-b.head_local
        world[n]=[];curves=[]
        last=r
        w=mat.copy()
        for i,(a,z) in enumerate(samples[:,k]):
            v=Vector(z-a)
            w=(last.rotation_difference(v) @ w).normalized()
            last=v
            world[n].append(w)
            q=mat.inverted() @ w
            if b.parent:
                par=b.parent.name
                q=mat.inverted() @ rest[par] @ world[par][i].inverted() @ w
            if curves and curves[-1].dot(q)<0:q.negate()
            curves.append(q)
        write(pb,'rotation_quaternion',curves)
        if moving and not b.parent:
            write(pb,'location',[mat.inverted() @ (Vector(pt)*.01-b.head_local) for pt in samples[:,k,0]])
def build():
    if bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    sc.frame_set(1);sc.render.fps=60;sc.frame_start=1;sc.frame_end=N
    sc.timeline_markers.clear()
    for f,title in [(1,'Шаг'),(84,'Бросок'),(119,'Край под грудью'),(127,'Подхват'),(161,'Отрыв'),(211,'Тяга'),(237,'Зев'),(280,'Хлопок')]:
        sc.timeline_markers.new(title,frame=f)
    rat=animal()
    action(rig,names,score['rig'],'M6-1 • Захват')
    action(rat,limbs,score['rat'],'Скребок • Подхват',True)
    sc.frame_set(1)
    for o in sc.objects:o.select_set(False)
    bpy.context.view_layer.objects.active=rig
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active.region_3d
            view.view_location=(.14,0,.03);view.view_distance=1.27
            view.view_rotation=Vector((.29,-1,1.05)).to_track_quat('Z','Y')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hunt.blend'))
def check():
    rat=bpy.data.objects['Скребок • каркас']
    w=bpy.data.objects['Тонкий контур • без обшивки']
    r=bpy.data.objects['Обручи • мерка груди']
    pts=[];prey=[]
    orig=bpy.data.meshes
    # The reference file is read as data only.
    with bpy.data.libraries.load(str(ref),link=False) as (source,dest):
        dest.meshes=source.meshes;dest.armatures=source.armatures
    for mesh in dest.meshes:
        actual=bed.data if len(mesh.polygons) else w.data
        assert np.array_equal([v.co[:] for v in mesh.vertices],[v.co[:] for v in actual.vertices])
        assert [e.vertices[:] for e in mesh.edges]==[e.vertices[:] for e in actual.edges]
        assert [p.vertices[:] for p in mesh.polygons]==[p.vertices[:] for p in actual.polygons]
    for b in dest.armatures[0].bones:
        j=rig.data.bones[b.name]
        assert j.matrix_local==b.matrix_local and j.length==b.length
        assert (j.parent.name if j.parent else '')==(b.parent.name if b.parent else '')
    tree=BVHTree.FromObject(bed,bpy.context.evaluated_depsgraph_get())
    def clearance(p):
        hit=tree.ray_cast((p[0],p[1],1.),(0,0,-1))[0]
        return 100*(p[2]-hit.z) if hit else 100*p[2]
    assert clearance((0,0,-.13))<-.4
    worst=10;dif=0
    def vert(obj):
        data=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        a=np.empty(3*len(data.vertices),dtype='f')
        data.vertices.foreach_get('co',a);return a.reshape(-1,3)
    idx=np.array([e.vertices[:] for e in w.data.edges])
    amounts=np.linspace(0,1,9)[None,:,None]
    for frame in range(1,N+1):
        sc.frame_set(frame)
        for obj,keys,arr in [(rig,names,pts),(rat,limbs,prey)]:
            bones=obj.pose.bones
            arr.append(np.array([[bones[n].head[:],bones[n].tail[:]] for n in keys])*100)
        dif=max(dif,np.abs(vert(r)*100-score['rings'][frame-1]).max())
        segs=np.concatenate((pts[-1]*.01,vert(w)[idx],prey[-1]*.01))
        samples=(segs[:,0:1]+amounts*(segs[:,1:2]-segs[:,0:1])).reshape(-1,3)
        low=samples[samples[:,2]<.006]
        if len(low):worst=min(worst,min(map(clearance,low.tolist())))
    print('Rest, stone and wires unchanged. Worst clearance (cm)',worst)
    for res,k in [(pts,'rig'),(prey,'rat')]:
        err=np.abs(res-score[k]).max()
        print(k,'peak cm',err,'at',np.unravel_index(np.abs(res-score[k]).argmax(),score[k].shape))
        assert err<.01
    print('Rat wire peak cm',dif)
    assert dif<.01 and worst>-.005
    np.savez(out/'Readback.npz',rig=pts,rat=prey,names=names,limbs=limbs)
if '--check' in sys.argv:check()
else:build()
