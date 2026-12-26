"""Standalone Blender build. Leaves originals and the catalogue untouched."""
from pathlib import Path
import sys,json,time,math,hashlib
import bpy,bmesh,numpy as np
from mathutils import Matrix as M,Vector as V
sys.path.insert(0,str(Path(__file__).parent))
from study import open_source,centre,read
from anatomy import Person,DATA,SIDES
from weights import weights
from motion import animate,CLIPS,FPS
def setup(A,source):
    open_source(source)
    o=bpy.data.objects[A.name]
    for b in list(bpy.data.objects):
        if b!=o:bpy.data.objects.remove(b,do_unlink=True)
    for c in list(o.users_collection):c.objects.unlink(o)
    sc=bpy.context.scene
    sc.collection.objects.link(o)
    for c in list(bpy.data.collections):bpy.data.collections.remove(c)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    sc.name='Fitting'
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
    sc.render.fps=FPS;sc.render.fps_base=1
    sc.frame_start=0;sc.frame_end=max(CLIPS['Bend'])
    assert abs(centre(o)-A.h)<.05
    # Keep the source triangulation fixed while testing different skinning weights.
    o.name='Body'
    p,f=read(o)
    mesh=o.data
    inds=np.array([t.loops[:] for t in mesh.loop_triangles])
    uv=np.array([d.uv[:] for d in mesh.uv_layers.active.data])[inds]
    nrm=np.array([n.vector[:] for n in mesh.corner_normals])[inds]
    q=p[f];area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=-1)*.5
    ok=area>1e-6
    _,uniq=np.unique(np.sort(f,axis=1),axis=0,return_index=True)
    ok&=np.isin(np.arange(len(f)),uniq)
    me=bpy.data.meshes.new(A.name+'_P2')
    me.from_pydata((p/1000).tolist(),[],f[ok].tolist())
    me.materials.append(mesh.materials[0])
    lay=me.uv_layers.new(name='Surface')
    lay.data.foreach_set('uv',np.ascontiguousarray(uv[ok],np.float32).ravel())
    me.polygons.foreach_set('use_smooth',np.ones(ok.sum(),dtype=bool))
    me.normals_split_custom_set(nrm[ok].reshape(-1,3).tolist())
    me.update();o.data=me
    bpy.data.meshes.remove(mesh)
    print('BR_BODY',A.name,len(p),len(f),int((~ok).sum()),len(me.polygons))
    return sc,o
def skeleton(A,o,edition):
    bpy.ops.object.select_all(action='DESELECT')
    data=bpy.data.armatures.new('Common')
    rig=bpy.data.objects.new('Fit',data)
    bpy.context.scene.collection.objects.link(rig)
    rig.show_in_front=True;data.display_type='STICK'
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for k,(a,b,parent) in A.bones.items():
        eb=data.edit_bones.new(k);eb.head=a*.001;eb.tail=b*.001
        if parent:
            eb.parent=data.edit_bones[parent]
            eb.use_connect=(eb.head-eb.parent.tail).length<1.e-6
        # The local Z is the projection of the forward vector for hanging bones.
        vec=(b-a).normalized()
        eb.align_roll(V((0,-1,0)) if abs(vec.y)<.95 else V((0,0,1)))
    bpy.ops.object.mode_set(mode='OBJECT')
    assert len(data.bones)==len(A.bones)
    for k in ('Body','Arms','Fingers','Mounts'):
        data.collections.new(k)
    for b in data.bones:
        key=b.name.split('.')[0]
        group=('Mounts' if key in ['Sleeve','Grip'] else 'Fingers' if key[-1].isdigit() else
               'Arms' if key in ['Clavicle','UpperArm','Forearm','Turn','Hand','Elbow'] else 'Body')
        data.collections[group].assign(b)
    rig['source']=A.spec()['id']
    rig['edition']=edition
    p,f=read(o)
    names,ids,vals=weights(A,p,f,edition)
    groups=[o.vertex_groups.new(name=n) for n in names]
    for i in range(len(p)):
        for j,u in zip(ids[i],vals[i]):
            if u>0:groups[j].add([i],float(u),'REPLACE')
    o.parent=rig
    arm=o.modifiers.new('Skin','ARMATURE');arm.object=rig
    arm.use_deform_preserve_volume=False
    return rig
def export(out):
    ok=bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_normals=True,export_tangents=True,
        export_vertex_color='NONE',export_texcoords=True,export_materials='EXPORT',
        export_animation_mode='ACTIONS',export_animations=True,export_frame_range=False,
        export_force_sampling=True,export_optimize_animation_size=False,
        export_anim_single_armature=True,export_skins=True,export_influence_nb=4,
        export_leaf_bone=False,export_all_influences=False,export_yup=True,export_morph=False)
    assert ok=={'FINISHED'}
def build(name,src,dest,edition,publish):
    A=Person(name,edition)
    dest.mkdir(exist_ok=False,parents=True)
    sc,o=setup(A,src)
    rig=skeleton(A,o,edition)
    actions=animate(A,rig)
    if edition>=4:
        from transfer import transfer
        mapping=transfer(A,rig,src.parents[3]/'decoded',o)
        (dest/'mapping.json').write_text(json.dumps(mapping,indent=2),encoding='utf8')
    sc.frame_set(0)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active;space.overlay.show_overlays=True
                space.shading.type='SOLID';space.shading.color_type='TEXTURE'
                space.region_3d.view_distance=A.h*.00185
                space.region_3d.view_location=(0,0,A.h*.00052)
                space.region_3d.view_rotation=V((.28,1,-.10)).to_track_quat('-Z','Y')
                space.region_3d.view_perspective='ORTHO'
    (dest/'bind.json').write_text(json.dumps({**A.spec(),'edition':edition,'fps':FPS,'clips':CLIPS},indent=1),encoding='utf8')
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    assert all(im.packed_file for im in bpy.data.images if im.type=='IMAGE')
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'master.blend'),compress=True,relative_remap=False)
    if publish:export(dest/'body.glb')
    print("BR_BUILD",name,len(A.bones),len(bpy.data.actions),len(bpy.data.images))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    w,d,edition,mode,*people=args
    for name in people:
        build(name,Path(w)/'selected/base/Tripo03/Bodies_P2.blend',Path(d)/name,int(edition),mode=='export')
