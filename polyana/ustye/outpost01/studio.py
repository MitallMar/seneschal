"""Independent Blender assembly. No links to source libraries or external packs in saved file."""
import bpy,sys,os,json,time,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from look import *
from wear import normals,norm
from finish import palette,projection,tint,shade_inputs
args=sys.argv[sys.argv.index('--')+1:]
R,W=map(Path,args[:2])
mode=args[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='Sunken Redoubt'
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.get_devices()
for d in pref.devices:d.use=(d.type=='OPTIX')
sc.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
sc.cycles.use_denoising=True;sc.cycles.samples=10
sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.026
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.41
sc.world=bpy.data.worlds.new('Reflected cavern light')
sc.world.use_nodes=True
sky=sc.world.node_tree.nodes.get('Background')
sky.inputs[0].default_value=(.24,.32,.49,1);sky.inputs[1].default_value=.087
base={'ash':(.245,.224,.2),'pave':(.329,.302,.257),'band':(.64,.512,.357),'voussoir':(.35,.298,.243),'trim':(.35,.322,.293),'step':(.39,.358,.32),'dark':(.042,.038,.03),'metal':(.119,.077,.037),'cliff':(.17,.18,.19),'stone':(.263,.24,.221),'soil':(.26,.185,.126),'water':(.061,.154,.173),'wet':(.153,.138,.119),'calcite':(.664,.562,.401),'grit':(.34,.315,.26),'gold':(.33,.155,.05),'lime':(.502,.446,.36)}
cols={};mats={}
def folder(name):
    if name not in cols:
        c=bpy.data.collections.new(name);sc.collection.children.link(c);cols[name]=c
    return cols[name]
def material(k):
    if k in mats:return mats[k]
    m=bpy.data.materials.new('Quarry · '+k);m.use_nodes=True
    m.diffuse_color=(*palette[k][2],1);mats[k]=m
    node=m.node_tree.nodes.new;wire=m.node_tree.links.new
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value={'wet':.3,'water':.13,'metal':.5,'calcite':.39}.get(k,.84)
    bs.inputs['Metallic'].default_value=.58 if k in ['metal','gold','bronze'] else .0
    if k=='water':bs.inputs['IOR'].default_value=1.36
    col=node('ShaderNodeVertexColor');col.layer_name='Stone';col.location=(-600,260)
    wire(col.outputs[0],bs.inputs['Base Color'])
    if mode!='block':shade_inputs(m,k,R)
    return m
def mesh(name,g,k,a,f,val,ids,ambient,skyvis):
    a=np.asarray(a,dtype='f');f=np.asarray(f,dtype='i')
    m=bpy.data.meshes.new(name)
    m.vertices.add(len(a));m.vertices.foreach_set('co',a.ravel())
    m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel())
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
    m.update(calc_edges=True)
    colors=np.empty((len(a),4),'f');colors[:,:3]=tint(k,a,val,ids);colors[:,3]=1
    colors[:,:3]*=(.696+.304*ambient[:,None])
    attr=m.color_attributes.new(name='Stone',type='FLOAT_COLOR',domain='POINT');attr.data.foreach_set('color',colors.ravel())
    m.shade_flat()
    if k in ('wool','cloak','wet','stone','cliff','water','calcite','lime','soil','grit'):
        m.shade_smooth()
        m.set_sharp_from_angle(angle=math.radians(38 if k in ('soil','water','lime','calcite') else 31))
    if g.startswith('01') and k in ('band','voussoir'):
        m.shade_smooth()
        m.set_sharp_from_angle(angle=math.radians(42))
    elif g[:2] not in ('14','15','16','21','22') and k in ('ash','band','pave','step','voussoir','trim','seal'):
        m.shade_smooth()
        n,weighted=normals(a,f)
        blended=norm(.79*weighted+.21*n)
        fn=norm(np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]))
        loop=blended[f]
        nd=(loop*fn[:,None,:]).sum(2)
        loop[nd<.405]=np.broadcast_to(fn[:,None,:],loop.shape)[nd<.405]
        m.normals_split_custom_set(loop.reshape(-1,3))
    uv=m.uv_layers.new(name='Surface')
    coords=projection(k,a,f,ids)
    if g=='Rack':
        # The four long faces cut separate portions of the scan in local space.
        tri=a[f]
        axis=norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
        j=np.argmax(abs(axis),axis=1)
        side=2*j+(axis[np.arange(len(axis)),j]<0)
        coords[:,:,0]+=(side[:,None]*.419753)%1
        coords[:,:,1]+=(side[:,None]*.67156)%1
    uv.data.foreach_set('uv',coords.ravel())
    m.materials.append(material(k))
    ob=bpy.data.objects.new(name,m);folder(g).objects.link(ob)
    return ob
exec(compile(Path(__file__).with_name('racklib.py').read_text('utf8'),'racklib.py','exec'))
if mode=='rack':
    make_library()
    sys.exit(0)
instances()
raw=np.load(W/'build'/('lite.npz' if mode=='lite' else 'ready.npz'))
for i,(g,k) in enumerate(raw['keys']):
    if g.endswith('/ Kit'):continue
    a,f,val=[raw[x+str(i)] for x in 'vfc']
    o=mesh(f'{g} · {k}',g,k,a,f,val,raw['i'+str(i)],raw['a'+str(i)],raw['s'+str(i)])
def lamp(name,typ,loc,at,color,power,size):
    data=bpy.data.lights.new(name,typ);data.energy=power;data.color=color
    obj=bpy.data.objects.new(name,data);folder('98 Lights').objects.link(obj);obj.location=loc
    if at:obj.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if typ=='AREA':data.shape='DISK';data.size=size
    if typ=='POINT':data.shadow_soft_size=size
    return obj
lamp('Vein','AREA',(-7.74,16.1,16.62),(-2.2,21.8,1.24),(.77,.85,1),2310,6.32)
lamp('High slit','AREA',(8.91,31.31,13.2),(-2.3,25.1,2.1),(.62,.79,1),1390,4.76)
lamp('Breach','AREA',(4.51,3.23,11.31),(-2,8.8,.3),(.74,.82,1),624,6.8)
lamp('Far light','AREA',(-7,40,9.3),(-3,30,4.2),(.42,.64,1),1640,6)
lamp('Seep','AREA',(-1,23.7,0),(2,24.4,-3),(.46,.69,.89),66,3.4)
lamp('Rear crypt','POINT',(2.67,25.16,-1.47),None,(.72,.811,.873),29,.31)
lamp('Milk','AREA',(-11.74,13.78,9.81),(-12.28,19.41,5.46),(.76,.91,1),116,3.7)
lamp('Gallery','AREA',(2.98,20.71,7.53),(8.62,24.5,4.2),(.87,.86,.87),345,5.45)
lamp('Cold fissure','AREA',(-4.27,29.24,11.1),(2.64,31.21,6.71),(.68,.84,1),319,4.27)
lamp('Buried vault','AREA',(1.29,18.96,2.57),(-1.64,24.84,-1.34),(.74,.89,1),144,2.6)
def move(o,g):
    for c in list(o.users_collection):c.objects.unlink(o)
    folder(g).objects.link(o)
def figures():
    p=Path('C:/Polyana/Dolya/art/Gear26/scene/team_lod.glb')
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='a86440a0a0bc47f6b6291dbd70bc271547dfe5832a7b317fba697c4fb1c5e75d'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(p))
    src=list(bpy.context.selected_objects)
    bpy.context.view_layer.update()
    points=[o.matrix_world@Vector(v) for o in src if o.type=='MESH' for v in o.bound_box]
    lo=min(q.z for q in points);hi=max(q.z for q in points)
    print('FIGURE',hi-lo,flush=True)
    for j,(x,y,a) in enumerate(party):
        rig=bpy.data.objects.new('Expedition '+str(j+1),None);folder('91 Seekers').objects.link(rig)
        rig.location=(x,y,h(y)-lo);rig.rotation_euler.z=pi+a
        for model in src:
            o=model if not j else model.copy()
            if j:folder('91 Seekers').objects.link(o)
            else:move(o,'91 Seekers')
            o.parent=rig
            if o.name.startswith('E02'):o.hide_render=True;o.hide_viewport=True
        loc=tip(x,y,a)
        lamp('Pitch '+str(j+1),'POINT',loc,None,(1,.282,.045),93,.185)
figures()
def atmosphere():
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,22.64,6.3))
    fog=bpy.context.object;fog.scale=(21,22.3,12.03);fog.display_type='WIRE';fog.name='Subterranean haze'
    move(fog,'98 Lights')
    m=bpy.data.materials.new('Diffusion');m.use_nodes=True
    nd=m.node_tree;nd.nodes.remove(nd.nodes.get('Principled BSDF'))
    node=nd.nodes.new('ShaderNodeVolumeScatter')
    node.inputs['Density'].default_value=.0027;node.inputs['Anisotropy'].default_value=.28
    node.inputs['Color'].default_value=(.51,.68,.91,1)
    nd.links.new(node.outputs[0],nd.nodes.get('Material Output').inputs['Volume'])
    fog.data.materials.append(m)
    sc.cycles.volume_bounces=1
if mode!='block':atmosphere()
cams={}
for n,(loc,at,lens,aspect) in shots.items():
    c=bpy.data.cameras.new(n);cam=bpy.data.objects.new(n,c);folder('99 Perspectives').objects.link(cam)
    cam.location=loc;cam.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    c.lens=lens;c.sensor_fit='HORIZONTAL';c.clip_end=185;c.clip_start=.035
    cams[n]=cam
def shoot(label,dest,width=1200,spp=9):
    sc.cycles.samples=spp
    sc.camera=cams[label]
    for key in ['23 Deep vault','24 Approach rock','18 Ceiling']:
        if key in cols:cols[key].hide_render=label=='Plan' or (key.startswith('24') and shots[label][0][1]<-4.8)
    sc.render.resolution_x=width;sc.render.resolution_y=round(width/shots[label][3])
    sc.render.filepath=str(dest/(label+'.png'))
    bpy.ops.render.render(write_still=True)
sc.camera=cams['Vista']
def glow():
    tree=bpy.data.node_groups.new('Pitch · diffusion','CompositorNodeTree');sc.compositing_node_group=tree
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    out=tree.nodes.new('NodeGroupOutput');out.location=(440,0)
    view=tree.nodes.new('CompositorNodeRLayers');view.location=(-300,0)
    view.scene=sc
    aura=tree.nodes.new('CompositorNodeGlare')
    aura.inputs['Type'].default_value='Fog Glow'
    aura.inputs['Strength'].default_value=.57
    aura.inputs['Threshold'].default_value=1.47
    aura.inputs['Size'].default_value=.24
    tree.links.new(view.outputs[0],aura.inputs[0]);tree.links.new(aura.outputs[0],out.inputs[0])
glow()
def select_for(sets):
    bpy.ops.object.select_all(action='DESELECT')
    for g,c in cols.items():
        if g[:2] in sets:
            for o in c.objects:
                if o.type=='MESH' and not o.hide_render:o.select_set(True)
def release():
    bpy.context.preferences.filepaths.save_version=0
    (R/'Models').mkdir(exist_ok=True)
    (R/'Views').mkdir(exist_ok=True)
    # A separately exportable clean site and a separately toggleable expedition.
    for title,sets in [('Redoubt',[f'{i:02}' for i in range(1,90)]),('Expedition',['91','93','94'])]:
        select_for(sets)
        print('EXPORT',title,len(bpy.context.selected_objects),flush=True)
        bpy.ops.export_scene.gltf(filepath=str(R/'Models'/(title+'.glb')),use_selection=True,export_format='GLB',export_apply=True,export_image_format='AUTO',export_animations=False,export_cameras=False,export_lights=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False)
    bpy.ops.object.select_all(action='DESELECT')
    for c in bpy.data.screens:
        for a in c.areas:
            if a.type=='VIEW_3D':
                space=a.spaces.active;v=space.region_3d
                v.view_distance=40;v.view_location=Vector((0,18,1.73))
                v.view_rotation=cams['Vista'].rotation_euler.to_quaternion()
                v.view_perspective='CAMERA';space.overlay.show_overlays=False
                space.shading.type='MATERIAL';space.clip_end=508
    if '24 Approach rock' in cols:cols['24 Approach rock'].hide_render=True;cols['24 Approach rock'].hide_viewport=True
    sc.render.resolution_x=2460;sc.render.resolution_y=1800;sc.cycles.samples=48
    sc.render.filepath='//../Views/Redoubt.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(R/'Models'/'Redoubt.blend'),compress=True)
if mode in ('release','publish'):release()
for n in args[3:]:
    if mode=='publish':
        shoot(n,R/'Views',2880 if n in ('Vista','Gap') else 2048 if n!='Plan' else 1620,48 if n in ('Vista','Threshold','Tablet','Gate','Socket','LeftSocket','Gap','Wear','Watch') else 30)
    else:shoot(n,W/'views',1400 if n in ('Vista','Crossing') else 1100,14)
