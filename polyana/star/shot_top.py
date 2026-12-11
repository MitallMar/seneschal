import bpy, numpy as np, sys
from mathutils import Vector
from pathlib import Path
src = Path(sys.argv[sys.argv.index('--')+1])
out = Path(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine='CYCLES'; s.cycles.samples=14; s.cycles.use_denoising=True
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-0.55
s.render.image_settings.media_type='IMAGE'; s.render.image_settings.file_format='PNG'
s.world=bpy.data.worlds.new('W'); s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.05,0.055,0.06,1)
d=np.load(src); V=d['V'].astype('f')*0.001; F=d['F'].astype('i')
me=bpy.data.meshes.new('M'); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel())
me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel())
me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype='i'))
me.polygons.foreach_set('use_smooth',np.ones(len(F),dtype=bool)); me.update()
mat=bpy.data.materials.new('К'); mat.use_nodes=True
pr=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
pr.inputs['Base Color'].default_value=(0.52,0.40,0.28,1); pr.inputs['Roughness'].default_value=0.62
me.materials.append(mat)
ob=bpy.data.objects.new('Звезда',me); s.collection.objects.link(ob)
fl=bpy.data.meshes.new('П'); fl.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[],[(0,1,2,3)]); fl.update()
fm=bpy.data.materials.new('Ф'); fm.use_nodes=True
next(n for n in fm.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(0.06,0.065,0.07,1)
fl.materials.append(fm); s.collection.objects.link(bpy.data.objects.new('П',fl))
for nm,pos,size,e in (('K',(-0.12,-0.16,0.265),0.21,1.25),('R',(0.185,-0.15,0.12),0.19,0.55),('C',(0.065,0.20,0.165),0.17,1.25)):
    a=bpy.data.lights.new(nm,'AREA'); a.energy=e; a.size=size
    o=bpy.data.objects.new(nm,a); s.collection.objects.link(o)
    o.location=Vector(pos); o.rotation_euler=(Vector((0,0,0.006))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
c=bpy.data.cameras.new('C'); c.lens=80; co=bpy.data.objects.new('C',c); s.collection.objects.link(co)
co.location=Vector((0,0,0.43)); co.rotation_euler=(0,0,0); s.camera=co
s.render.resolution_x=700; s.render.resolution_y=700
s.render.filepath=str(out); bpy.ops.render.render(write_still=True)
print('SHOT', out)
