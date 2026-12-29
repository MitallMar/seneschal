"""Only an isolated factory-startup process. Import the verified research GLB."""
import sys
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

assert bpy.app.background and not bpy.data.filepath
w = Path(sys.argv[sys.argv.index('--')+1])
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from extract import verified

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 60
bpy.ops.import_scene.gltf(filepath=str(verified(w,'glb')),merge_vertices=False)
arm, = [o for o in sc.objects if o.type=='ARMATURE']
print('MESHES',[(o.name,len(o.data.vertices)) for o in sc.objects if o.type=='MESH'][:6])
obj, = [o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)==26792]
ad = arm.animation_data
print('IMPORT',len(obj.data.vertices),len(arm.data.bones),len(bpy.data.actions),
      [(a.name,tuple(a.frame_range),len(a.slots)) for a in list(bpy.data.actions)[:5]])
print('ANIM',ad.action.name if ad.action else None,len(ad.nla_tracks),[(q.name,q.mute) for q in list(ad.nla_tracks)[:3]])

ad.use_nla = False
timeline = json.loads((w/'timeline.json').read_text())['offsets']
poses = np.load(w/'play.npz')['d']
raw = np.load(w/'bind.npz')
points = raw['xyz']
weights = raw['weights']
ids = raw['ids']
n = len(points)
assert len(obj.data.vertices)==n and len(arm.data.bones)==32
locations = np.empty((n,3),np.float32)


def gltf(vertices,matrix):
    vertices.foreach_get('co',locations.ravel())
    h = np.array(matrix)
    coords = locations@h[:3,:3].T+h[:3,3]
    return coords[:,[0,2,1]]*[1,1,-1]


def select(name,t):
    action = bpy.data.actions[name]
    if ad.action!=action:
        ad.action = action
        ad.action_slot = action.slots[0]
    sc.frame_set(int(t),subframe=t-int(t))
    bpy.context.view_layer.update()


def validate():
    import time
    start = time.perf_counter()
    assert abs(gltf(obj.data.vertices,obj.matrix_world)-points).max()<1e-5
    basis = np.zeros((n,len(arm.data.bones),4))
    np.add.at(basis,(np.arange(n)[:,None],ids),
              weights[:,:,None]*np.column_stack([points,np.ones(n)])[:,None,:])
    basis = basis.reshape(n,-1)
    records = []
    for name,(offset,count,loop) in timeline.items():
        ticks = list(range(0,count,4))
        if '--probe' in sys.argv:
            ticks = [count//8*4]
        if '--full' in sys.argv:
            ticks = list(range(count))
        for tick in ticks:
            select(name,tick/4)
            current = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            actual = gltf(current.data.vertices,current.matrix_world)
            expected = basis@poses[offset+tick,:,:3].transpose(0,2,1).reshape(-1,3)
            diff = np.linalg.norm(actual-expected,axis=1)*1000
            records.append([name,tick,int(diff.argmax()),float(diff.max())])
    worst = max(records,key=lambda item:item[-1])
    print('COMPARE',len(records),'max mm',worst,'seconds',round(time.perf_counter()-start,2))
    if '--probe' not in sys.argv:
        (w/'blender.json').write_text(json.dumps(records))
    assert max(r[3] for r in records if r[1]%4==0)<.1


if '--render' not in sys.argv:
    validate()


def render(target):
    sys.path.insert(0,str(here.parents[3]/'tools/capture01'))
    import blender_capture as capture
    import frame
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=8
    sc.cycles.use_denoising=True
    sc.cycles.seed=19
    sc.render.use_compositing=False
    sc.render.resolution_x=960
    sc.render.resolution_y=600
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.film_transparent=True
    sc.view_settings.view_transform='AgX'
    sc.world=bpy.data.worlds.new('Studio')
    sc.world.color=(.55,.61,.7)
    def light(p,power,size):
        l=bpy.data.lights.new('Softbox','AREA')
        l.energy=power
        l.shape='DISK'
        l.size=size
        o=bpy.data.objects.new(l.name,l)
        sc.collection.objects.link(o)
        o.location=p
        o.rotation_euler=(Vector((0,0,.5))-o.location).to_track_quat('-Z','Y').to_euler()
    light((2,2,4),310,3)
    light((-2,2,3),200,3)
    light((0,-2,2.4),240,2)
    cam=bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
    sc.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=2.58
    sc.camera=cam
    saved=obj.data.materials[0]
    part=np.load(w/'pieces.npz')['part']
    _,remap=np.unique(points,axis=0,return_inverse=True)
    mask=part[remap]
    attr=obj.data.color_attributes.new(name='Probe',type='FLOAT_COLOR',domain='POINT')
    diag=bpy.data.materials.new('Paired')
    diag.use_nodes=True
    tree=diag.node_tree
    col=tree.nodes.new('ShaderNodeVertexColor')
    col.layer_name=attr.name
    tree.links.new(col.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    target.mkdir(exist_ok=False)
    for name,t,a,b,s in [('runTrot',15.25,2,4,-1),('start',29,1,3,1),
                          ('miss',34,3,4,1),('leapLeft360',39.5,0,1,1)]:
        select(name,t)
        cur=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        x=gltf(cur.data.vertices,cur.matrix_world)
        center=Vector((0.,-float((x[:,2].max()+x[:,2].min())*.5),float((x[:,1].max()+x[:,1].min())*.5)))
        cam.location=center+Vector((s*4.,1.15,1.65))
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        colors=np.tile(np.array([.22,.27,.32,1],np.float32),(n,1))
        colors[mask==a]=[.03,.60,.77,1]
        colors[mask==b]=[1,.26,.04,1]
        attr.data.foreach_set('color',colors.ravel())
        for mode,mat in [('skin',saved),('pieces',diag)]:
            obj.data.materials[0]=mat
            bpy.context.view_layer.update()
            png=target/f'{name}-{mode}.png'
            meta=capture.snapshot(sc,scene_id='DI-0001@v11/'+name,take=png.stem,
                seconds=t/60,conditions=dict(light='studio 310/200/240 W',exposure=sc.view_settings.exposure,
                post='AgX denoise',warmup=0,lod=0,subframe=sc.frame_subframe,pass_name=mode,seed=19),
                objects=['Hound','Skeleton'])
            sc.render.filepath=str(png)
            bpy.ops.render.render(write_still=True)
            frame.save(png,meta)
        print('CAPTURE',name,t,flush=True)
        if '--one' in sys.argv:
            break


if '--render' in sys.argv:
    render(w/sys.argv[sys.argv.index('--render')+1])
