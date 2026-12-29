"""Cross-family visual review. Only import copies of the GLBs, into a clean scene per shot."""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'loop01'))
import bpy,numpy as np
from mathutils import Vector
import stage,render
from math import pi

def pull(obj):
    m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v=np.empty(3*len(m.data.vertices),dtype='f')
    m.data.vertices.foreach_get('co',v)
    xf=np.array(m.matrix_world)
    return v.reshape(-1,3)@xf[:3,:3].T+xf[:3,3]

def shot(path,folder,slug,clip,direction,samples):
    import frame,blender_capture
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.use_compositing=False;s.render.use_border=False
    s.render.fps=60;s.render.resolution_percentage=100
    s.render.engine='CYCLES';s.cycles.max_bounces=4
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    render.setup(s,samples,1000,800)
    bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True)
    meshes=[ob for ob in s.objects if ob.type=='MESH' and ob.find_armature() is not None]
    assert meshes, 'Missing the bound mesh'
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    if rig.animation_data:
        for track in rig.animation_data.nla_tracks:track.mute=True
        act=next(a for a in bpy.data.actions if a.name.startswith(clip))
        rig.animation_data.action=act
        if act.slots:rig.animation_data.action_slot=act.slots[0]
    s.frame_set(0)
    bpy.context.view_layer.update()
    pos=np.vstack([pull(ob) for ob in meshes])
    mid=(pos.max(0)+pos.min(0))*.5
    cam=stage.camera(s,'Studio',np.array(direction)*4+mid,mid,2.)
    s.camera=cam
    bpy.context.view_layer.update()
    local=pos@np.array(cam.matrix_world)[:3,:3]
    wh=np.ptp(local,axis=0)
    cam.data.ortho_scale=max(wh[0],wh[1]*1.25)*1.21
    delta=.5*(np.max(local,axis=0)+np.min(local,axis=0))-mid@np.array(cam.matrix_world)[:3,:3]
    cam.location+=cam.rotation_euler.to_matrix()@Vector((delta[0],delta[1],0))
    floor_z=pos[:,2].min()-.0002
    floor=bpy.data.materials.new('Studio | pumice');floor.use_nodes=True
    floor.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.235,.218,.186,1)
    stage.patch('Backdrop',[(a,b,floor_z) for a,b in [(-40,-40),(40,-40),(40,40),(-40,40)]],[(0,1,2,3)],floor,s.collection,False)
    s.world=bpy.data.worlds.new('Pale');s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.53,.61,.72,1)
    s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.31
    for name,offset,power,size,tint in [('Key',(-2.,-3.,4.7),443,3.8,(1.,.877,.71)),
            ('Bounce',(2.8,-1.7,2.4),99,2.8,(1.,.92,.8)),('Edge',(0.,2.8,3.7),305,2.,(.63,.82,1.))]:
        stage.light(s,name,mid+offset,mid,power,size,tint)
    bpy.context.view_layer.update()
    meta=blender_capture.snapshot(s,scene_id='Loop02 | '+slug,take=slug,seconds=0.,
        conditions=dict(light='Studio03',exposure=0,post=s.view_settings.look,warmup=0,lod=0,samples=samples,
            clip=clip,focus='individual framing'),objects=[slug])
    target=folder/(slug+'.png');s.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    frame.save(target,meta)
    print('STUDIO',slug,wh,flush=True)

if __name__=='__main__':
    cap,w,dest,*names=sys.argv[sys.argv.index('--')+1:]
    sys.path.insert(0,cap)
    w=Path(w);dest=w/dest;dest.mkdir(exist_ok=True,parents=True)
    for name in names:
        if name=='Hound':shot(w/'refs/Hound.glb',dest,name,'alert',(1.35,-.67,.85),14)
        elif name.startswith('K'):shot(w/('refs/'+name+'.glb'),dest,name,name+'_Idle',(.65,-1.3,1.04),14)
        else:shot(w/('source' if name=='Base' else 'lip')/'Petlya.glb',dest,name,'M5_Wait',(1.24,-.2,1.52),14)
