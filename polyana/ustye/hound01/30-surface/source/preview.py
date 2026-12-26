"""Reopen one game mesh, apply atlas and make a CPU studio proof."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
res=args[1]
size=int(args[2])
views=args[3:]
source=Path(bpy.data.filepath).stem
master=source=='Master'
suffix='-v08' if source=='Hound' else ''
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=8
sc.cycles.device='CPU'
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=False
sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.world=bpy.data.worlds.new('Studio sky')
sc.world.color=(.365,.355,.37)
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.film_transparent=False
if master:
    mat=bpy.data.materials.new('Hound')
    for o in sc.objects:
        if o.type!='MESH':continue
        mesh=o.data
        mesh.uv_layers.active=mesh.uv_layers['GameAtlas']
        mesh.uv_layers['GameAtlas'].active_render=True
        mesh.materials.clear()
        mesh.materials.append(mat)
else:
    mat=bpy.data.materials['Hound']
if not mat.use_nodes:mat.use_nodes=True
tree=mat.node_tree
nodes=tree.nodes
nodes.clear()
def node(kind,x,y):
    n=nodes.new(kind)
    n.location=(x,y)
    return n
uv=node('ShaderNodeUVMap',-1080,180)
uv.uv_map='GameAtlas' if master else 'UVMap'
def image(name,y):
    n=node('ShaderNodeTexImage',-840,y)
    file=out/'bake'/'paint-normal.png' if master and name=='normal' else out/'maps'/res/(name+'.png')
    n.image=bpy.data.images.load(str(file))
    tree.links.new(uv.outputs[0],n.inputs[0])
    if name!='albedo':n.image.colorspace_settings.name='Non-Color'
    n.interpolation='Linear'
    return n.outputs[0]
ln=tree.links.new
surf=node('ShaderNodeBsdfPrincipled',0,260)
surf.inputs['Specular IOR Level'].default_value=.32
ln(surf.outputs[0],node('ShaderNodeOutputMaterial',345,260).inputs[0])
rgb=image('albedo',470)
normal=image('normal',-185)
normal_map=node('ShaderNodeNormalMap',-320,-145)
normal_map.uv_map=uv.uv_map
ln(normal,normal_map.inputs['Color'])
ln(normal_map.outputs[0],surf.inputs['Normal'])
orm=image('orm',140)
sep=node('ShaderNodeSeparateColor',-510,112)
ln(orm,sep.inputs[0])
ln(sep.outputs[1],surf.inputs['Roughness'])
ln(sep.outputs[2],surf.inputs['Metallic'])
mix=node('ShaderNodeMixRGB',-265,376)
mix.blend_type='MULTIPLY'
mix.inputs[0].default_value=.46
ln(rgb,mix.inputs[1]);ln(sep.outputs[0],mix.inputs[2])
ln(mix.outputs[0],surf.inputs['Base Color'])
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,p,energy,scale,tint):
    l=bpy.data.lights.new(name,'AREA')
    o=bpy.data.objects.new(name,l)
    sc.collection.objects.link(o)
    o.location=p
    l.energy=energy;l.shape='DISK';l.size=scale;l.color=tint
    aim(o,(0,0,.7))
lamp('Large window',(-2.2,2.4,4.2),194,3.8,(1,.939,.86))
lamp('Sky',(1.4,0,3.1),84,2.8,(.78,.85,1))
lamp('Edge',(2.4,-3.1,2.6),150,2.,(1,.86,.72))
cam=bpy.data.cameras.new('Proof')
cam.type='ORTHO'
sc.camera=bpy.data.objects.new('Proof',cam)
sc.collection.objects.link(sc.camera)
camera=sc.camera
presets={'profile':((-4,0,.34),(0,0,.55),2.52,1.8),'turn':((-2.64,3.63,3.1),(0,.03,.597),2.23,1.15),
         'back':((3.1,-3.66,2.56),(0,.04,.62),2.19,1.32),
         'head':((-2.65,3.6,1.21),(0,.83,.797),.627,1.18),
         'plates':((-3.9,.45,2),(0,.34,.864),.91,1.44),
         'nose':((.488,3,.94),(0,.903,.782),.45,1.05),
         'foot':((-3,2.1,1.1),(0,.442,.119),.52,1.56),
         'top':((0,0,5),(0,0,.6),2.45,.46)}
for tag in views:
    if tag=='save':
        bpy.ops.file.make_paths_relative()
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(out/('Proof-'+source+suffix+'.blend')),compress=True)
        continue
    setup=tag.startswith('stage-')
    if setup:tag=tag[6:]
    d,p,span,aspect=presets[tag]
    cam.ortho_scale=span
    camera.location=Vector(p)+Vector(d)
    aim(camera,p)
    sc.render.resolution_x=round(size*min(aspect,1.))
    sc.render.resolution_y=round(size*min(1./aspect,1.))
    sc.render.filepath=str(out/(source+suffix+'-'+res+'-'+tag+'.png'))
    if not setup:bpy.ops.render.render(write_still=True)
