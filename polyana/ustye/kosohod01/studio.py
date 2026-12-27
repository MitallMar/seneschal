"""Blender 5.2. Run with the selected source .blend. Never save over an input."""
import bpy,sys,math
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *

def mesh_object(name,rig,parts,m,material=None,scope=None):
    if scope is None:scope=list(range(len(parts['parts'])))
    select=np.isin(m['part'],scope)
    points,inv=np.unique(m['f'][select].ravel(),return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata((m['v'][points]*.001).tolist(),[],inv.reshape(-1,3).tolist())
    mesh.update()
    assert not mesh.validate(),name
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    if rig:
        ob.parent=rig
        md=ob.modifiers.new('Skin','ARMATURE')
        md.object=rig
        for j,k in enumerate(parts['names']):
            group=ob.vertex_groups.new(name=k)
            ids=np.flatnonzero(m['owner'][points]==j)
            if len(ids):group.add(ids.tolist(),1.,'REPLACE')
    uv=mesh.uv_layers.new(name='Atlas')
    uv.data.foreach_set('uv',np.ascontiguousarray(m['uv'][select],dtype=np.float32).ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.normals_split_custom_set(m['n'][select].reshape(-1,3).tolist())
    attr=mesh.attributes.new('Cut','INT','FACE')
    attr.data.foreach_set('value',np.array(m['part'][select],dtype=np.int32))
    if material:mesh.materials.append(material)
    return ob

def tint(name,rgb,rough=.7):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    c=[((v/255+.055)/1.055)**2.4 for v in rgb]+[1.]
    m.diffuse_color=c
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=c
    bs.inputs['Roughness'].default_value=rough
    return m

def rig_setup(src,work,key):
    rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert Path(bpy.data.filepath).samefile(source(work,key,'master'))
    for ob in list(bpy.context.scene.objects):
        if ob.type=='MESH':bpy.data.objects.remove(ob,do_unlink=True)
    meta=read(src/'parts.json')
    assert set(meta['names'])==set(rig.data.bones.keys())
    for i,b in enumerate(meta['names']):
        link=rig.data.bones[b].parent
        assert (meta['names'].index(link.name) if link else -1)==meta['parent'][i]
    rig.show_in_front=False
    rig.data.display_type='STICK'
    rig.hide_render=True
    rig.hide_set(True)
    return rig,meta

def aim(ob,at):
    ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()

def stage(scene,key,quick=False):
    scene.world=bpy.data.worlds.new('Overcast')
    world=scene.world
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.30,.356,.46,1.)
    bg.inputs['Strength'].default_value=.55
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=6 if quick else 24
    scene.cycles.max_bounces=3
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.render.use_persistent_data=True
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_x=760 if quick else 1600
    scene.render.resolution_y=630 if quick else 1300
    scene.view_settings.exposure=-.25
    s=SCALE[key]
    def light(name,pos,power,rgb,size):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.energy=power*s*s
        lamp.shape='DISK'
        lamp.size=size*s
        lamp.color=rgb
        thing=bpy.data.objects.new(name,lamp)
        bpy.context.collection.objects.link(thing)
        thing.location=Vector(pos)*s
        aim(thing,(0,0,.24*s))
    light('North',(-1.6,-1.7,3.4),225,(1.,.88,.75),2.3)
    light('Fill',(2.,-2.,1.4),92,(.78,.86,1.),2.6)
    light('Edge',(-.4,1.9,1.9),213,(1.,.88,.69),1.75)
    data=bpy.data.cameras.new('Studio')
    data.type='ORTHO'
    data.clip_start=.01
    camera=bpy.data.objects.new('Camera',data)
    bpy.context.collection.objects.link(camera)
    scene.camera=camera
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00015))
    plane=bpy.context.object
    plane.name='Floor'
    plane.data.materials.append(tint('Grey',(90,98,105),.85))
    return camera,plane

def angle(cam,floor,at,az,el,width):
    a,e=map(math.radians,(az,el))
    cam.data.ortho_scale=width
    cam.location=Vector(at)+5*Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    aim(cam,at)
    floor.hide_render=el<0

def pose_frame(rig,what,t):
    action,=[k for k in bpy.data.actions if k.name.endswith(what)]
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    scene=bpy.context.scene
    scene.frame_start=1
    scene.frame_end=round(action.frame_range[1])
    scene.frame_set(1+int(t*30),subframe=t*30-int(t*30))
    bpy.context.view_layer.update()

def show(rig,cam,floor,key,view):
    act='Sweep' if key=='K01' else 'Snatch'
    what,t=act,0.
    az,el=23,40
    at=(0,-.13,.24)
    width=1.99
    if view=='front':az,el=0,9
    elif view=='face':az,el,at,width=-12,5,(0,-.27,.234),.49
    elif view=='eye':az,el,at,width=15,22,(0,-.292,.238),.49
    elif view=='top':az,el=0,89.999
    elif view=='back':az,el=155,26
    elif view=='below':az,el=5,-55
    elif view=='side':az,el=-88,13
    elif view=='left':az,el=90,15
    elif view=='hidden':what,t='Ambush',0
    elif view=='wind':what,t='Ambush',.9
    elif view=='strike':what,t='Ambush',1.4
    elif view=='claw':az,el,at,width=-21,23,(-.42,-.57,.14),.516
    elif view=='grip':az,el,at,width=-36,8,(-.53,-.44,.72),.487
    elif view=='snap':az,el,at,width=2,12,(0,-.27,.34),2.14;t=.78
    elif view=='overview':az,el=24,49
    elif view!='cover': raise KeyError(view)
    pose_frame(rig,what,t)
    angle(cam,floor,at,az,el,width)

def sample(work,base,key,views):
    scene=bpy.context.scene
    root=base/key
    rig,meta=rig_setup(root,work,key)
    with np.load(root/'cage.npz') as data:m=dict(data)
    ob=mesh_object(key,rig,meta,m)
    cam,plane=stage(scene,key,True)
    swatches={'clay':(165,153,140),'dark':(78,66,59),'hide':(91,83,78),'eye':(29,22,18),
              'pupil':(10,9,8),'iris':(164,104,50),'glint':(255,235,180),'calcite':(233,219,191),
              'matrix':(103,85,72),'ivory':(235,209,161),'lid':(113,96,79),'bite':(220,172,111)}
    for k,color in swatches.items():
        ob.data.materials.append(tint(k,color,.16 if k in ('eye','pupil','iris') else .76))
    mat_id=np.array([list(swatches).index(p['mat']) if p['mat'] in swatches else 0 for p in meta['parts']],np.int32)
    ob.data.polygons.foreach_set('material_index',mat_id[m['part']])
    for view in views:
        if view=='mono':
            ob.data.polygons.foreach_set('material_index',np.zeros(len(m['f']),dtype=np.int32))
            show(rig,cam,plane,key,'cover')
        else:show(rig,cam,plane,key,view)
        scene.render.filepath=str(root/(view+'.png'))
        bpy.ops.render.render(write_still=True)
        print('VIEW',view,flush=True)

if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    sample(Path(a[0]),Path(a[1]),a[2],a[3:])
