import bpy,sys,math,random,json,struct
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,hypot
# Reuse importer and shader definitions without clearing the opened model source.
script=Path(__file__).with_name('build.py')
exec(compile(script.read_text('utf8').split('for name in models:build(name)')[0].replace('bpy.ops.wm.read_factory_settings(use_empty=True)',''),str(script),'exec'))
for n in models:
    allparts[n]={o.name.split('_',1)[1]:o for o in bpy.data.collections[n].objects}
    for o in allparts[n].values():o.location=(0,0,0)
sc.render.engine='CYCLES'
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.get_devices()
for d in pref.devices:d.use=(d.type=='OPTIX')
sc.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
sc.cycles.use_denoising=True;sc.cycles.samples=7 if 'proof' in args else 28
sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.039
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.23
world=bpy.data.worlds.new('Heavy sky');sc.world=world;world.use_nodes=True
sky=world.node_tree.nodes.get('Background')
sky.inputs[0].default_value=(.46,.547,.641,1);sky.inputs[1].default_value=.72
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,typ,point,power,color,size=1,aimpoint=(0,0,1.4)):
    bpy.ops.object.light_add(type=typ,location=point);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.color=color
    if typ=='SUN':o.data.angle=size
    if typ=='AREA':o.data.shape='DISK';o.data.size=size
    if typ=='POINT':o.data.shadow_soft_size=size
    aim(o,aimpoint);return o
lamp('Break in clouds','SUN',(-7,1,10),1.19,(1,.879,.773),.34)
lamp('West light','AREA',(2,9,12),1635,(.859,.936,1),8.37)
lamp('Canopy','AREA',(-1,-10,10.3),1280,(.96,.936,.87),10.85)
rng.seed(721)
stage=bpy.data.collections.new('Hillside');sc.collection.children.link(stage)
def geo(k,V,F,val=1):return (V,F,k,None,val)
def floorz(x,y):return -.003+min(1,max(0,(hypot(x,y)-7)*.14))*(.145*sin(x*.93)*sin(y*1.27)+.14*sin(.39*x))+max(0,y-9)*.082
V=[];F=[]
for j in range(161):
    for i in range(201):
        x=(i-100)*.53;y=(j-80)*.53
        V.append((x,y,floorz(x,y)+r(-.011,.011)))
        a=len(V)-1
        if j*i:F.extend([(a-202,a-201,a),(a-202,a,a-1)])
ground=make('Rutted earth',[geo('mud',V,F)],stage)
# Broad wet patches on the compacted soil.
m=materials['mud'];nd=m.node_tree.nodes;wire=m.node_tree.links.new;bs=nd.get('Principled BSDF')
coords=nd.new('ShaderNodeTexCoord');noise=nd.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.74;noise.inputs['Detail'].default_value=7
wire(coords.outputs['Object'],noise.inputs['Vector']);ramp=nd.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position=.28;ramp.color_ramp.elements[0].color=(.065,.065,.065,1);ramp.color_ramp.elements[1].position=.57
wire(noise.outputs[0],ramp.inputs[0]);wire(ramp.outputs[0],bs.inputs['Roughness'])
mult=nd.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=.71
wire(bs.inputs['Base Color'].links[0].from_socket,mult.inputs[1]);wire(ramp.outputs[0],mult.inputs[2]);wire(mult.outputs[0],bs.inputs['Base Color'])
rocks=[]
for i in range(8):
    _,v,f=next(glb(base/f'rim{i}.glb'))
    ob=make('Bank %d'%i,[geo('rock',v,f,r(.65,1.09))],stage);rocks.append(ob)
def place(i,x,y,sx,sy,sz,z=0):
    a=rocks[i%8]
    if i>=8:a=a.copy();stage.objects.link(a)
    a.location=(x,y,floorz(x,y)+z);a.scale=(sx,sy,sz);a.rotation_euler.z=r(-pi,pi)
for i in range(61):
    x=r(-36,36);y=r(16.9,31)
    place(i,x,y,r(2.81,5.123),r(2.3,4.6),r(.43,2.77))
for i in range(33):place(100+i,r(-21,21),r(9.7,13.3),r(.54,1.1),r(.55,1.16),r(.26,1.03))
for i in range(46):
    x=r(13.7,20.6)*rng.choice([-1,1]);y=r(-6,8);v=r(.46,1.9);place(200+i,x,y,v,v*.68,v*.68)
small=[];tufts=[]
for i in range(1890):
    x=r(-15,15);y=r(-14,11);z=floorz(x,y)
    if abs(x)<5.4 and abs(y)<3.15:continue
    rock=r(.013,.079) if abs(x)<6 else r(.028,.177)
    vs=[(x+rock*cos(j*pi/3)*r(.74,1.31),y+rock*sin(j*pi/3)*.65,z-.03) for j in range(6)]+[(x+rock*.23,y,rock*r(.25,1)+z)]
    small.append(geo('rock',vs,[(j,(j+1)%6,6) for j in range(6)],r(.51,1.61)))
for i in range(1800):
    x=r(-16,16);y=r(-13,10);z=floorz(x,y)-.015
    if abs(x)<6 and y<5 and (abs(x)<3 or r(0,1)<.88):continue
    if .64*cos(x*.9+y*.8)+.39*sin(y*2.7-x*1.59)+r(-1,1)<-.19:continue
    h=r(.119,.529);v=[];f=[]
    for j in range(16):
        X=x+r(-.17,.17);Y=y+r(-.17,.17);q=r(.4,1.3)*h;rr=r(-.21,.21)
        n=len(v);v.extend([(X-.014,Y-.007,z),(X+.012,Y+.007,z),(X+rr,Y+r(-.123,.12),z+q)])
        f.append((n,n+1,n+2))
    tufts.append(geo('grass',v,f,r(.57,2.1)))
make('Flint',small,stage);make('Bent grass',tufts,stage)
# Grouping stays outside every individual building.
trees=[]
for i in range(3):
    g=list(glb(base/f'tree{i}.glb'))
    ob=make('Ridge tree '+str(i),[geo('oak' if j==0 else ('birch' if i==1 else 'needles'),v,faces,.87) for j,(_,v,faces) in enumerate(g)],stage)
    trees.append(ob)
for i in range(59):
    t=i if i<3 else rng.choice([0,2,2,2,2,2])
    o=trees[t]
    if i>=3:
        o=o.copy();stage.objects.link(o)
    x=r(-41,41);y=r(19.8,37.5)
    if i<2:x=50
    if i>=50:x=r(26,33)*rng.choice([-1,1]);y=r(6,16)
    z=floorz(x,y);o.location=(x,y,z-.19)
    q=r(.81,1.74);o.scale=(q*.75,q*.75,q);o.rotation_euler.z=r(-pi,pi)
# Distant scenery fades into the overcast sky. The exported models keep their own materials.
for ob in trees+rocks:
    for slot in ob.material_slots:
        m=slot.material.copy();slot.material=m
        nd=m.node_tree.nodes;wire=m.node_tree.links.new
        shade=nd.get('Principled BSDF');output=nd.get('Material Output')
        tex=nd.new('ShaderNodeTexCoord');sep=nd.new('ShaderNodeSeparateXYZ')
        wire(tex.outputs['Object'],sep.inputs[0])
        dist=nd.new('ShaderNodeCameraData');curve=nd.new('ShaderNodeMapRange')
        curve.inputs[1].default_value=25;curve.inputs[2].default_value=78
        curve.inputs[3].default_value=.019 if ob in trees else .011
        curve.inputs[4].default_value=.49 if ob in trees else .35
        wire(dist.outputs['View Distance'],curve.inputs[0])
        mist=nd.new('ShaderNodeEmission');mist.inputs[0].default_value=(.296,.36,.432,1)
        mixer=nd.new('ShaderNodeMixShader')
        wire(curve.outputs[0],mixer.inputs[0]);wire(shade.outputs[0],mixer.inputs[1]);wire(mist.outputs[0],mixer.inputs[2]);wire(mixer.outputs[0],output.inputs[0])
# Damp cobbles and muddy edge independently lit from the clean models.
for i in range(125):
    x=r(-8.66,8.66);y=r(-8.31,-5.27)
    if abs(x)<3.8 and r(0,1)<.47:continue
    a=r(.078,.327);b=r(.12,.22)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,y,floorz(x,y)-.025))
    ob=bpy.context.object;ob.scale=(a,b,r(.046,.089));ob.rotation_euler.z=r(-pi,pi)
    # Omit colour attributes for these small dark worn stones.
    if not bpy.data.materials.get('Paving'):
        m=bpy.data.materials.new('Paving');m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.092,.078,.059,1);m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.44
    ob.data.materials.append(bpy.data.materials['Paving'])
# The player figure is the existing equipped LOD, unchanged except for placement.
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.import_scene.gltf(filepath='C:/Polyana/Dolya/art/Gear26/scene/team_lod.glb')
party=list(bpy.context.selected_objects)
rig=bpy.data.objects.new('Walker',None);stage.objects.link(rig)
for o in party:
    if not o.parent:o.parent=rig
bpy.context.view_layer.update()
points=[rig.matrix_world.inverted()@o.matrix_world@Vector(v) for o in party if o.type=='MESH' for v in o.bound_box]
lo=min(q.z for q in points);hi=max(q.z for q in points)
print('REFERENCE HEIGHT',lo,hi,flush=True)
lamp('Side fill','AREA',(7.1,-6.8,4.5),257,(.71,.815,.98),4.3)
lights={'forge':[((-2.27,-1.13,1.63),102),((-.1,-3.39,2.17),39),((-5.62,-.911,.74),44)],'inn':[((2.43,-5.27,2.13),64),((4.92,-5.27,2.1),66),((-3.9,-5.67,2.31),53)],'scales':[((-2.39,-3.91,2.54),65),((5.27,-3.91,2.54),57)]}
lamps={key:[lamp('Oil '+key,'POINT',pos,w,(1,.241,.046),.29) for pos,w in vals] for key,vals in lights.items()}
def shot(n,mode,key,loc,at,lens=45,partypos=None,sz=1840):
    configure(n,mode)
    for name,L in lamps.items():
        for i,o in enumerate(L):
            o.hide_render=name!=n or (n=='forge' and (mode not in ['full','start','repair'] or (i==2 and mode!='full')))
    rig.location=(*(partypos or (40,-4)),-lo);rig.rotation_euler.z=pi-.36 if loc[0]<0 else pi+.49
    for ob in stage.objects:
        if ob.name.startswith(('Bank ','Ridge tree ')):
            ob.hide_render=loc[1]>0 and ob.location.y>5 or (loc[0]*ob.location.x>0 and abs(ob.location.x)>10 and ob.location.y<2)
    cam.data.dof.use_dof=True;cam.data.dof.focus_distance=(Vector(loc)-Vector(at)).length-(.46 if lens>50 else 1.6);cam.data.dof.aperture_fstop=.42 if lens<50 else 1.65
    cam.data.lens=lens;cam.location=loc;aim(cam,at)
    width=920 if 'proof' in args else sz
    sc.render.resolution_x=width;sc.render.resolution_y=round(width*.656)
    sc.render.filepath=str((root/'work' if 'proof' in args else views)/(key+'.png'))
    print('SHOT',key,flush=True)
    bpy.ops.render.render(write_still=True)
frames=[
 ('forge','foot','foot',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('forge','posts','posts',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('forge','rafters','rafters',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('forge','repair','repair',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('forge','full','forge',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('inn','full','inn',(-14.21,-29.45,9.12),(-1.22,-.89,4.62),44,(.19,-7.39)),
 ('scales','full','scales',(12.81,-31.97,9.12),(-.31,-.27,5.91),44,(2.93,-6.59)),
 ('forge','start','first',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('forge','building','building',(-12.93,-22.05,7.24),(.64,-.12,3.15),43,(1.59,-5.91)),
 ('forge','ruin','ruin',(-12.93,-22.05,7.24),(.64,-.12,3.15),43),
 ('inn','start','inn0',(-14.21,-29.45,9.12),(-1.22,-.89,4.62),44,(.19,-7.39)),
 ('forge','full','grind',(10.73,-10.67,4.87),(5.321,-.79,1.96),43),
 ('scales','full','balance',(7.71,-10.61,4.01),(3.631,-2.77,2.38),59),
 ('inn','full','gallery',(-6.18,-15.27,5.61),(-1.64,-3.29,3.73),39),
 ('forge','full','coals',(-4.456,-10.821,2.56),(-2.187,-2,1.71),56),
 ('inn','full','above',(15,-18.31,23.5),(-1.4,-1.2,3.81),42),
 ('scales','full','back',(-15.98,23.42,13),(0,0,6.14),40),
 ('forge','full','backsmith',(12.4,19.3,11.2),(1,0,3.17),41),
 ('inn','full','backinn',(13.5,26.42,11.82),(-1,0,4.48),43)]
for F in frames:
    if 'each' in args or F[2] in args:shot(*F)
