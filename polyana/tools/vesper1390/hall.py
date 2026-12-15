"""Dress the Baku set in Blender 5.2 and place it beside Vesper."""
import bpy as b, bmesh, sys
from pathlib import Path
from mathutils import Vector
D,S=b.data,b.context.scene
out=Path(D.filepath).parent.parent/'Hall'
final=sys.argv[-1]=='final'
b.context.preferences.filepaths.save_version=0
wood=D.images.load(str(out/'wood.jpg'));wood.pack()
for name,base,col in [('Oak','Leather',None),('Beam','Leather',None),('Iron','Dark',(.045,.047,.05)),('Cord','Leather',(.108,.015,.008)),('Lacquer','Leather',(.19,.006,.012)),('Gesso','Ochre',(.84,.5,.136))]:
    ma=D.materials[base].copy();ma.name=name
    nt=ma.node_tree;ns=nt.nodes;bs=ns.get('Principled BSDF')
    if col:
        ramp=next(n for n in ns if n.type=='VALTORGB')
        for el,v in zip(ramp.color_ramp.elements,[.63,1.18]):
            el.color=(*(i*v for i in col),1)
        if name=='Lacquer':
            bs.inputs['Coat Weight'].default_value=.21
            bs.inputs['Coat Roughness'].default_value=.49
    else:
        def new(typ,x,y):
            o=ns.new('ShaderNode'+typ);o.location=(x,y);return o
        def put(a,c):
            nt.links.new(a,c)
        uv=new('TexCoord',-1480,750);mp=new('Mapping',-1150,750)
        mp.inputs['Scale'].default_value=(1.34,1.34,1.34)
        if name=='Beam':mp.inputs['Rotation'].default_value[1]=1.5708
        tex=new('TexImage',-840,750);tex.image=wood;tex.projection='BOX';tex.projection_blend=.16
        put(uv.outputs['Object'],mp.inputs[0]);put(mp.outputs[0],tex.inputs[0])
        hue=new('HueSaturation',-490,730);hue.inputs['Saturation'].default_value=.73;hue.inputs['Value'].default_value=1.65
        put(tex.outputs[0],hue.inputs['Color']);put(hue.outputs[0],bs.inputs['Base Color'])
        bump=new('Bump',-300,510);bump.inputs['Distance'].default_value=.0015;bump.inputs['Strength'].default_value=.55
        put(tex.outputs[0],bump.inputs['Height']);put(bump.outputs[0],bs.inputs['Normal'])
    ma.diffuse_color=(*(col or (.16,.065,.028)),1)
with D.libraries.load(str(out/'gallery.blend')) as (src,dst):
    dst.objects=src.objects
root=D.collections.new('Vesper | Display');S.collection.children.link(root)
parents={}
for ob in dst.objects:
    g,n,m,k=ob.name.split('|')
    if g not in parents:
        c=D.collections.new(g);root.children.link(c)
        p=D.objects.new(g,None);c.objects.link(p);p.empty_display_size=.06
        parents[g]=(c,p)
    c,p=parents[g];c.objects.link(ob)
    ob.name=g+' | '+n;me=ob.data;me.materials.append(D.materials[m])
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for f in bm.faces:f.smooth=k not in ('block','facet')
    if k in ('shield','flap','decal') and sum(f.normal.y for f in bm.faces)>0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    if k in ('shield','flap','decal'):
        mod=ob.modifiers.new('Depth','SOLIDIFY');mod.thickness={'shield':.019,'flap':.005,'decal':.002}[k];mod.offset=-1
    if k in ('block','facet','shield'):
        mod=ob.modifiers.new('Arris','BEVEL');mod.segments=3;mod.width=.003 if m in ('Oak','Beam') else .00085;mod.harden_normals=True
    ob.parent=p
for c,p in parents.values():
    parts=[o for o in c.objects if o.type=='MESH']
    center=sum((Vector(a) for o in parts for a in o.bound_box),Vector())/(8*len(parts))
    for ob in parts:
        ob.location=-center
    p.location=center+Vector((1.34,.08,0))
D.objects['Sweep'].rotation_euler.z=0
for name in ['Key','Rim','Strip']:
    original=D.objects[name];o=original.copy();o.data=original.data.copy()
    D.collections['Studio'].objects.link(o);o.location.x+=1.75;o.data.energy*=.68
def cam(name,pos,target,lens):
    ca=D.cameras.new(name);ca.lens=lens;ob=D.objects.new(name,ca);D.collections['Studio'].objects.link(ob)
    ob.location=pos;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
cams=[cam('Hall',(-.48,-5.62,1.97),(.85,0,.91),68),cam('Display',(2.05,-4.32,1.37),(1.485,0,.71),71),cam('Detail',(2.15,-2.14,1.41),(1.56,0,.996),74)]
S.camera=cams[0]
S.render.resolution_x,S.render.resolution_y=2400,1800
S.cycles.samples=32 if final else 6
prefs=b.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
if not any(d.use for d in prefs.devices):S.cycles.device='CPU'
for screen in D.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.camera=S.camera;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=0
b.ops.wm.save_as_mainfile(filepath=str(out/('Vesper_Hall.blend' if final else 'proof.blend')),compress=True)
for i,cam in enumerate(cams):
    if i==1:
        for obj in S.objects:
            if obj.type=='MESH' and obj.name!='Sweep' and obj.name not in root.all_objects:
                obj.hide_render=True
        cam.data.shift_x=-.078
    S.camera=cam
    S.render.resolution_x,S.render.resolution_y=[(2400,1800),(2160,1620),(1800,1280)][i]
    S.render.resolution_percentage=100 if final else 44
    S.render.filepath=str(out/(cam.name+('' if final else '_proof')+'.png'))
    b.ops.render.render(write_still=True)
