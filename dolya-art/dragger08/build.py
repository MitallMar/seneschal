"""Blender 5.2, factory startup. See README for the two output modes."""
import sys,math,random,argparse
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
from math import sin,cos,pi,radians
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import body

def material(name,rough,level=.34):
    m=bpy.data.materials.new(name)
    tree=m.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Specular IOR Level'].default_value=level
    vc=tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name='Pigment'
    vc.location=(-490,200)
    tree.links.new(vc.outputs['Color'],bs.inputs['Base Color'])
    if name.startswith('06'):
        tree.links.new(vc.outputs['Color'],bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value=.55
    return m

def sculpt(d):
    m=bpy.data.meshes.new("T8 | Common topology")
    m.from_pydata(d.v,[],d.f)
    m.update()
    assert not m.validate(verbose=True), "invalid topology"
    bm=bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(m);bm.free()
    m.update()
    assert len(m.polygons)==len(d.f)
    obj=bpy.data.objects.new("T8 | Тягун",m)
    main=bpy.data.collections.new("01 | ТЯГУН  ·  VIII")
    bpy.context.scene.collection.children.link(main)
    main.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    for name,ids in d.groups.items():
        g=obj.vertex_groups.new(name=name)
        g.add(ids,1.,'REPLACE')
    for args in [('01 | Hide',.67,.31),('02 | Carapace',.64,.17),
                 ('03 | Horn',.39,.38),('04 | Marsh',.374,.31),
                 ('05 | Eye',.19,.38),('06 | Glint',.4,.15)]:
        m.materials.append(material(*args))
    layer=m.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='CORNER')
    m.color_attributes.active_color=layer
    rng=random.Random(8262)
    for i,face in enumerate(m.polygons):
        assert set(face.vertices)==set(d.f[i])
        shade=d.paint[i]
        face.material_index=d.mat[i]
        face.use_smooth=d.mat[i] in (3,4,5)
        if d.mat[i]==0 and face.center.z<.24 and face.center.x<-.55 and abs(face.center.y)>.52:
            face.material_index=3
        col=body.tint(shade,rng.uniform(.967,1.033) if d.mat[i] not in (4,5) else 1.)
        for loop in face.loop_indices:
            x,y,z=m.vertices[m.loops[loop].vertex_index].co
            # Mild wear, a dry upper surface and wet ochre at the edge of the foreleg.
            c=col
            if d.mat[i] in (0,1,3):
                grain=sin(x*21+y*32+z*13)*cos(x*54+z*31)*.031+sin(x*11-y*17+z*6)*.022
                c=body.tint(c,1+grain)
                if z>.76 and d.mat[i]==1:
                    c=body.tint(c,.89+.105*body.sm((z-.8)/.55))
                if d.mat[i] in (0,3) and x<-.57 and abs(y)>.53 and z<.315:
                    line=.22+.025*sin(x*39+y*24)+.013*sin(y*76-x*54)
                    wet=body.sm((line-z)*31+.5)
                    c=body.blend(c,body.tint('493021',1.0+grain*3),wet*.47)
                    c=body.tint(c,1+.09*body.gauss((z-line)/.012))
            layer.data[loop].color_srgb=(*c,1.)
    print('SHAPE',len(m.vertices),len(m.polygons),sum(len(f.vertices)-2 for f in m.polygons),'triangles')
    return obj

def morph(obj,d):
    obj.shape_key_add(name="Basis")
    for title,mode in [('VII  |  Low ridge',7),('XIV  |  Broad vault',14)]:
        block=obj.shape_key_add(name=title,from_mix=False)
        for group,idx in d.groups.items():
            for i in idx:
                x,y,z=d.v[i]
                if group.startswith("Shell."):
                    r=min(1.,math.hypot((x-.081)/1.235,y/1.035))
                    rise=1-body.sm((r-.21)/.715)
                    if mode==7:
                        z-=.335*rise*(1-.59*body.gauss(y/.14))
                        x-=.145*body.sm((-x-.55)/.56)
                        y*=1+.04*rise
                    else:
                        z-=.174*rise
                        z-=.028*body.sm((.63-r)/.18)
                        y*=1.078
                        x*=1.03
                elif group.startswith("Loops."):
                    if mode==14:
                        y=1.095*y-math.copysign(.015,y);z=.137+.624*(z-.245)
                        x-=.02
                    else:
                        x+=.047
                        z=.233+.816*(z-.245)
                elif group.startswith("Plastron."):
                    if mode==14:z-=.107
                elif group.startswith(("Fore","Hind")):
                    s=body.sm(z/.35)
                    y*=1+(.05 if mode==14 else .035)*s
                    if mode==7:x-=.068*(1-s) if group.startswith('Fore') else -.02*(1-s)
                elif group.startswith(("Head","Lid.","Eye.","Neck","Brow","Mouth","Chin","Bill","Stripes","Forehead","Nares")):
                    f=body.sm((-x-.78)/.38)
                    z-=(.095 if mode==7 else .034)*f
                    x-=(.15 if mode==7 else .02)*f
                block.data[i].co=(x,y,z)
        block.value=0.
    obj['Note']="Tier VIII, metres. One proportional study at a time. Rim attachments and adornments stay modular."
    obj['Front']="-X | Z up"

def uv(obj):
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=radians(58),island_margin=.0014,margin_method='FRACTION',
                             area_weight=0,correct_aspect=False,scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.data.uv_layers.active.name='Field_UV'

def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def studio():
    scene=bpy.context.scene
    col=bpy.data.collections.new("02 | Studio")
    scene.collection.children.link(col)
    def light(name,pos,power,size,rgb):
        data=bpy.data.lights.new(name,'AREA')
        data.shape='DISK';data.energy=power;data.size=size;data.color=rgb
        ob=bpy.data.objects.new(name,data);col.objects.link(ob)
        ob.location=pos;point(ob,(0,0,.4))
    light("Key",(-3.7,-1.7,5.15),364,3.6,(1,.84,.66))
    light("Fill",(-1.2,-4.4,2.4),99,4.2,(.79,.88,1))
    light("Rim",(2.3,1.3,3.5),345,3.3,(1,.87,.66))
    light("Face",(-3.76,-.8,1.08),47,2.4,(1.,.839,.65))
    light("Bounce",(-1.6,1.5,-2.6),112,3.0,(1,.87,.72))
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.54,.56,.63,1)
    bg.inputs[1].default_value=.21
    mesh=bpy.data.meshes.new("Paper")
    mesh.from_pydata([(-100,-100,-.001),(100,-100,-.001),(100,100,-.001),(-100,100,-.001)],[],[(0,1,2,3)])
    floor=bpy.data.objects.new("Floor",mesh);col.objects.link(floor)
    mat=bpy.data.materials.new('Paper | ivory')
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.73,.59,.414,1)
    paper=mat.node_tree.nodes['Principled BSDF']
    paper.inputs['Roughness'].default_value=.92
    paper.inputs['Emission Color'].default_value=(.85,.704,.538,1.)
    paper.inputs['Emission Strength'].default_value=.235
    floor.data.materials.append(mat)
    floor.visible_shadow=False
    data=bpy.data.cameras.new("Study")
    data.type='ORTHO'
    cam=bpy.data.objects.new("Camera",data);col.objects.link(cam);scene.camera=cam
    scene.render.engine='CYCLES'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_percentage=100
    scene.cycles.samples=16
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.diffuse_bounces=2
    for o in col.objects:
        o.hide_select=True
        o.hide_set(True)
    return cam

def frame(view,wide):
    scene=bpy.context.scene;cam=scene.camera
    az,el,scale,aspect,center={
       'Trail':(43,15,4.90,1.78,(.035,0,.55)),
       'Track':(48,46,5.35,1.28,(.163,0,.34)),
       'Portrait':(36.5,15,3.95,1.62,(-.145,0,.626)),
       'Above':(50,41,4.05,1.23,(-.105,0,.41)),
       'Side':(0,7,3.96,1.72,(-.155,0,.715)),
       'Chest':(87,4,3.02,1.52,(-.12,0,.68)),
       'Belly':(90,-79,3.95,1.08,(-.14,0,.4)),
       'Rear':(219,18,3.68,1.56,(-.09,0,.62)),
       'Eyes':(38,13,1.51,1.55,(-1.19,0,.568)),
       'Rings':(81,-13,1.33,1.65,(-1.03,0,.33)),
       'Plan':(90,89.999,3.80,1.04,(-.15,0,.62)),
    }[view]
    az,el=radians(az),radians(el)
    cam.location=Vector(center)+Vector((-sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*8.
    point(cam,center)
    cam.data.ortho_scale=scale
    scene.render.resolution_x=wide
    scene.render.resolution_y=round(wide/aspect)
    bpy.data.objects['Floor'].hide_render=el<0
    if '03 | Тянульный путь' in bpy.data.collections:
        bpy.data.collections['03 | Тянульный путь'].hide_render=view not in ('Trail','Track')

def gpu():
    cp=bpy.context.preferences.addons['cycles'].preferences
    try:
        cp.compute_device_type='OPTIX'
        cp.refresh_devices()
        for device in cp.devices: device.use=device.type=='OPTIX'
        if any(d.use for d in cp.devices): bpy.context.scene.cycles.device='GPU'
    except Exception as e:print('CPU fallback',e)

def render(dest,view,width,samples):
    frame(view,width)
    scene=bpy.context.scene
    scene.cycles.samples=samples
    scene.render.filepath=str(dest/(view+'.png'))
    bpy.ops.render.render(write_still=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--views',nargs='*',default=['Portrait','Above'])
    parser.add_argument('--width',type=int,default=950)
    parser.add_argument('--samples',type=int,default=8)
    parser.add_argument('--save',action='store_true')
    arg=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    arg.out.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.world=bpy.data.worlds.new("Sky")
    d=body.build()
    ob=sculpt(d)
    ob['Scale']="Provisional study in metres, not a locked creature size."
    if arg.save:
        uv(ob)
    morph(ob,d)
    cam=studio()
    if arg.save or any(v in arg.views for v in ('Trail','Track')):
        import marsh
        marsh.stage()
    frame('Portrait',2000)
    if arg.save:
        for screen in bpy.data.screens:
            for a in screen.areas:
                if a.type=='VIEW_3D':
                    sp=a.spaces.active
                    sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                    sp.region_3d.view_distance=4.15
                    sp.region_3d.view_location=(-.13,0,.58)
                    sp.region_3d.view_perspective='ORTHO'
                    sp.shading.color_type='VERTEX'
                    sp.shading.show_cavity=True
                    sp.overlay.show_overlays=False
                elif a.type=='PROPERTIES':
                    a.spaces.active.context='DATA'
        sc.cycles.samples=48
        sc.cycles.max_bounces=4
        sc.render.filepath="//Study.png"
        sc.unit_settings.system='METRIC'
        bpy.ops.wm.save_as_mainfile(filepath=str(arg.out/'Dragger08.blend'),compress=True)
        bpy.ops.export_scene.gltf(filepath=str(arg.out/'Dragger08.glb'),export_format='GLB',use_selection=True,
            export_vertex_color='MATERIAL',export_morph=True,export_morph_normal=True,export_animations=False,
            export_yup=True,export_extras=True)
    gpu()
    print('RENDER',sc.cycles.device)
    for view in arg.views: render(arg.out,view,arg.width,arg.samples)

if __name__=='__main__':main()
