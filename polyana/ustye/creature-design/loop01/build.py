"""Build the editable Petlya rig and the portable game test GLB in a clean Blender."""
from pathlib import Path
import sys,json,time,struct
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import bpy
from mathutils import Matrix as M, Vector as V
import numpy as np
from form import Shell,joint
from spine import CLIPS,RATE,N,PAD,pose,STEP
import skin

def transform(p,F):
    m=M(F.tolist()).to_4x4()
    m.translation=V(p)
    return m

def targets(clip,t):
    p,F,gape=pose(clip,t)
    mats={'Root':M.Identity(4),'Heel':M.Translation(V(PAD))}
    for i in range(N+1):mats[joint(i)]=transform(p[i],F[i])
    for sign,label in [(-1,'A'),(1,'B')]:
        mats['Horn_'+label]=mats[joint(N)]@M.Translation(V((sign*.045,.035,0)))@M.Rotation(-sign*gape,4,'Z')
    return mats

def rig_for():
    data=bpy.data.armatures.new('SnareSkeleton')
    rig=bpy.data.objects.new('PetlyaRig',data)
    bpy.context.collection.objects.link(rig)
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    data.display_type='STICK'; rig.show_in_front=False
    bpy.ops.object.mode_set(mode='EDIT')
    base=targets('M5_Cinch',0)
    for k,m in base.items():
        parent=None
        if k.startswith('Coil'):
            i=int(k[-2:]);parent=joint(i-1) if i else 'Heel'
        elif k.startswith('Horn'):parent=joint(N)
        elif k=='Heel':parent='Root'
        b=data.edit_bones.new(k)
        b.head=m.translation
        length=STEP if k.startswith('Coil') else .129
        b.tail=m@V((0.,length,0.))
        b.align_roll(m.to_3x3()@V((0.,0.,1.)))
        if parent: b.parent=data.edit_bones[parent]
        b.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig

def surface(out,rig):
    sh=Shell().build()
    mesh=bpy.data.meshes.new('PetlyaSkin')
    mesh.from_pydata(sh.v,[],sh.faces)
    assert not mesh.validate(), 'invalid faces'
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    colors=mesh.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
    colors.data.foreach_set('color',np.array(sh.colors,dtype=np.float32).reshape(-1))
    mesh.color_attributes.active_color=colors
    uv=mesh.uv_layers.new(name='Grain')
    uv.data.foreach_set('uv',np.asarray(sh.uv,dtype=np.float32).reshape(-1))
    ob=bpy.data.objects.new('Petlya',mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent=rig
    mod=ob.modifiers.new('Skin','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
    groups={b.name:ob.vertex_groups.new(name=b.name) for b in rig.data.bones}
    for i,w in enumerate(sh.weights):
        assert abs(sum(w.values())-1)<1e-6
        for key,wt in w.items():groups[key].add([i],wt,'REPLACE')
    mesh.materials.append(skin.material(out))
    ob['sections']=json.dumps(sh.parts)
    (out/'parts.json').write_text(json.dumps(sh.parts,indent=2))
    return ob

def keys(rig):
    rest=targets('M5_Cinch',0)
    bind={b.name:b.matrix_local.copy() for b in rig.data.bones}
    parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
    pre={k:rest[k].inverted()@v for k,v in bind.items()}
    rig.animation_data_create()
    for b in rig.pose.bones:b.rotation_mode='QUATERNION'
    for name,count in CLIPS.items():
        act=bpy.data.actions.new(name);act.use_fake_user=True
        slot=act.slots.new('OBJECT',rig.name)
        strip=act.layers.new('Baked').strips.new(type='KEYFRAME')
        bag=strip.channelbag(slot,ensure=True)
        cache={k:[] for k in bind};prev={}
        for i in range(count+1):
            t=targets(name,i/count)
            placed={k:t[k]@pre[k] for k in bind}
            for k,parent in parents.items():
                m=bind[k].inverted()
                if parent: m=m@bind[parent]@placed[parent].inverted()
                m=m@placed[k]
                q=m.to_quaternion().normalized()
                if k in prev:q.make_compatible(prev[k])
                prev[k]=q
                cache[k].append((*m.translation,*q))
        for key,values in cache.items():
            b=rig.pose.bones[key]
            for i,column in enumerate(zip(*values)):
                typ='location' if i<3 else 'rotation_quaternion'
                curve=bag.fcurves.new(b.path_from_id(typ),index=i if i<3 else i-3,group_name=key)
                pts=curve.keyframe_points
                pts.add(count+1)
                pts.foreach_set('co',np.column_stack((np.arange(count+1)+1,column)).astype(np.float32).ravel())
                for pt in pts: pt.interpolation='LINEAR'
                curve.update()
        if name=='M5_Cinch':
            for n,i in [('Ready',1),('Open',53),('Reach',107),('Cinch',147),('Hold',180),('Release',217),('Ready again',301)]:
                marker=act.pose_markers.new(n);marker.frame=i
    rig.animation_data.action=bpy.data.actions['M5_Cinch']

def view(scene):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type='SOLID';sp.shading.color_type='VERTEX'
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=2.06;sp.region_3d.view_location=(0,0,.075)
            sp.region_3d.view_rotation=V((-.98,-.20,-1.34)).to_track_quat('-Z','Y')
    scene.frame_start=1; scene.frame_end=CLIPS['M5_Cinch']+1;scene.frame_set(1)

def run(out):
    start=time.monotonic()
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.render.fps=RATE;scene.unit_settings.system='METRIC'
    rig=rig_for()
    ob=surface(out,rig)
    keys(rig)
    view(scene)
    ob.select_set(True);rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    scene.frame_set(1);bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Petlya.blend'),compress=True)
    export(out,start)

def export(out,start):
    path=out/'Petlya.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_skins=True,
        export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_all_influences=False,
        export_force_sampling=True,export_frame_step=1,export_vertex_color='ACTIVE',export_anim_slide_to_zero=True,
        export_optimize_animation_size=False,export_morph=False,export_rest_position_armature=True,export_extras=False)
    buf=path.read_bytes()
    doc=json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])
    prim=[p for m in doc['meshes'] for p in m['primitives']]
    clips={a['name']:max(doc['accessors'][s['input']]['max'][0] for s in a['samplers']) for a in doc['animations']}
    info=dict(blender=bpy.app.version_string,joints=len(doc['skins'][0]['joints']),clips=clips,
        images=[im['name'] for im in doc.get('images',[])],materials=doc['materials'],
        triangles=sum(doc['accessors'][p['indices']]['count']//3 for p in prim),
        attrs=list(prim[0]['attributes']),seconds=round(time.monotonic()-start,3))
    (out/'build.json').write_text(json.dumps(info,indent=2))
    print('BUILD',json.dumps(info))
    assert len(info['images'])==2 and all(abs(clips[k]-v/RATE)<.00001 for k,v in CLIPS.items())
    assert all({'WEIGHTS_0','JOINTS_0','TEXCOORD_0','COLOR_0'}<=set(p['attributes']) for p in prim)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='export':
        export(Path(args[1]),time.monotonic())
    else:
        run(Path(args[0]))
