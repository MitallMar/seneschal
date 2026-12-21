"""Generate a closed ring and four orthographic views in a disposable Blender scene."""
import bpy, bmesh, sys, math
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
assert not (out/'token.blend').exists()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.use_denoising=True
s.cycles.seed=42
s.cycles.max_bounces=3
s.render.resolution_x=s.render.resolution_y=1024
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.24,.26,.30,1)
s.view_settings.view_transform='AgX'
def mat(name,color,metal,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    p=tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    if metal>.5:
        noise=tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=145
        noise.location=(-570,0)
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.21
        bump.inputs['Distance'].default_value=.000055
        bump.location=(-240,0)
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
    return m
metal=mat('Satin brass',(.63,.32,.085),.78,.37)
rim=mat('Burnished edge',(.9,.58,.21),.82,.26)
groove=mat('Aged recess',(.17,.067,.021),.70,.47)
stripe=mat('Midnight enamel',(.01,.021,.041),.18,.32)
front=mat('Turquoise enamel',(.004,.37,.45),.09,.24)
back=mat('Red enamel',(.53,.012,.008),.08,.27)
# Radius, axial coordinate (mm), material of next strip. Rotate the section about Y.
profile=[(16,-4.8,1),(17.2,-6,1),(18.6,-6,2),(18.95,-5.7,2),(19.3,-6,0),
 (36.5,-6,2),(36.85,-5.7,2),(37.2,-6,1),(38.7,-6,1),(40,-4.7,0),
 (40,-1.7,1),(39.85,-1.5,3),(39.85,1.5,1),(40,1.7,0),(40,4.7,1),
 (38.7,6,1),(37.2,6,2),(36.85,5.7,2),(36.5,6,0),(19.3,6,2),
 (18.95,5.7,2),(18.6,6,1),(17.2,6,1),(16,4.8,0)]
n=192
verts=[(r*math.cos(math.tau*j/n)/1000,y/1000,r*math.sin(math.tau*j/n)/1000)
       for r,y,m in profile for j in range(n)]
def ix(k,j):return (k%len(profile))*n+j%n
faces=[(ix(k,j),ix(k+1,j),ix(k+1,j+1),ix(k,j+1)) for k in range(len(profile)) for j in range(n)]
mesh=bpy.data.meshes.new('Pierced disk')
mesh.from_pydata(verts,[],faces)
body=bpy.data.objects.new('Ferryman token',mesh)
s.collection.objects.link(body)
for m in (metal,rim,groove,stripe):mesh.materials.append(m)
for f in mesh.polygons:f.material_index=profile[f.index//n][2]
def enamel(x,z,sign,r,count,m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=count,radius=r*.001,depth=.00020,
        location=(x/1000,sign*.006,z/1000),rotation=(math.pi/2,0,0))
    o=bpy.context.object
    o.name=m.name
    o.parent=body
    o.data.materials.append(m)
    bevel=o.modifiers.new('Glaze','BEVEL')
    bevel.width=.000075
    bevel.segments=3
for angle in (-35,0,35):
    a=math.radians(angle)
    enamel(28*math.sin(a),28*math.cos(a),-1,4.6,64,front)
enamel(0,-28,1,7.3,4,back)
for o in [body,*body.children]:
    bm=bmesh.new()
    bm.from_mesh(o.data)
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
    bm.free()
def point(o):
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-.35,0))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=.094
cam.data.clip_start=.001
point(cam)
for pos,size,power in [((-.12,-.14,.15),.17,1.25),((.18,-.08,.03),.12,.65),((.01,-.17,-.19),.20,.85)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.data.energy=power
    lamp.data.size=size
    point(lamp)
s.render.filepath='//F.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'token.blend'))
for name,angle in zip('FLBR',(0,-90,180,90)):
    body.rotation_euler.z=math.radians(angle)
    bpy.context.view_layer.update()
    hit=s.ray_cast(bpy.context.evaluated_depsgraph_get(),cam.location,Vector((0,1,0)))[0]
    assert hit==(name in 'LR')
    print('CENTER_RAY',name,hit,flush=True)
    s.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
