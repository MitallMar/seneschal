import bpy as b,bmesh
from mathutils import Vector
from pathlib import Path
out=Path(b.data.filepath).parent
S=b.context.scene;D=b.data
cols={'WoodX':(.31,.15,.06),'WoodY':(.36,.18,.07),'WoodZ':(.26,.12,.038),'Iron':(.05,.07,.08),'Leather':(.13,.027,.014)}
for m in D.materials:
    m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*cols[m.name],1)
for o in S.objects:
    me=o.data;bm=bmesh.new();bm.from_mesh(me)
    print(o.name,len(bm.verts),sum(not e.is_manifold for e in bm.edges),sum(not e.is_contiguous for e in bm.edges),sum(f.calc_area()<1e-12 for f in bm.faces),round(bm.calc_volume(signed=True),5),[tuple(round(x,4) for x in o.matrix_world@Vector(o.bound_box[j])) for j in (0,6)],set(f.material_index for f in bm.faces))
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges),o.name
    assert min(f.calc_area() for f in bm.faces)>1e-12 and bm.calc_volume(signed=True)>0,o.name
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<.52
    bm.to_mesh(me);bm.free()
S.world=D.worlds.new('QA');S.world.color=(.5,.5,.5)
S.render.engine='CYCLES';S.cycles.samples=3;S.cycles.use_denoising=True
S.render.resolution_x,S.render.resolution_y,S.render.resolution_percentage=840,560,100
def aim(o,pos,t):
    o.location=pos;o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
for i,p in enumerate([(3,2,4),(-2,-3,3)]):
    li=D.lights.new('QA','AREA');li.energy=400 if i==0 else 175;li.size=3
    ob=D.objects.new('QA',li);S.collection.objects.link(ob)
    aim(ob,p,(0,0,.7))
cam=D.cameras.new('QA');cam.lens=48;ob=D.objects.new('Cam',cam);S.collection.objects.link(ob);S.camera=ob
for i,p in enumerate([(4.7,3.8,2.7),(4.5,-4.8,1.9)]):
    aim(ob,p,(0,-.94 if i else -.55,.61))
    S.render.filepath=str(out/f'cartQA{i}.png');b.ops.render.render(write_still=True)
