"""Blender game proof and sculpt desk. All images are packed."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from studio import *

def material(root,key,high=False):
    m=tint('Слоистый камень · '+key,(121,96,79))
    tree=m.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.43
    bs.location=(400,30)
    tree.nodes.get('Material Output').location=(740,30)
    def node(typ,name,x,y):
        a=tree.nodes.new(typ)
        a.label=name
        a.location=(x,y)
        return a
    def connect(a,b):tree.links.new(a,b)
    def tex(k,txt,y):
        img=bpy.data.images.load(str(root/(k+'.png')),check_existing=False)
        img.colorspace_settings.name='sRGB' if k=='albedo' else 'Non-Color'
        img.pack()
        img.filepath='//'+k+'.png'
        q=node('ShaderNodeTexImage',txt,-680,y)
        q.image=img
        return q.outputs[0]
    albedo=tex('albedo','Цвет',500)
    orm=tex('orm','Затенение · шероховатость · металл',100)
    normal=tex('micro' if high else 'normal','Касательная нормаль',-275)
    parts=node('ShaderNodeSeparateColor','Каналы',-310,100)
    connect(orm,parts.inputs[0])
    connect(parts.outputs[1],bs.inputs['Roughness'])
    connect(parts.outputs[2],bs.inputs['Metallic'])
    tinting=node('ShaderNodeMixRGB','Контактный тон',60,480)
    tinting.blend_type='MULTIPLY'
    tinting.inputs[0].default_value=.29
    connect(albedo,tinting.inputs[1])
    connect(parts.outputs[0],tinting.inputs[2])
    connect(tinting.outputs[0],bs.inputs['Base Color'])
    nn=node('ShaderNodeNormalMap','Рельеф',-52,-241)
    nn.inputs['Strength'].default_value=1.
    connect(normal,nn.inputs['Color'])
    connect(nn.outputs[0],bs.inputs['Normal'])
    return m

def main(work,base,key,model,texpath,dst,views):
    scene=bpy.context.scene
    root=base/key
    old=model=='original'
    high=model=='master'
    dst.mkdir(parents=True,exist_ok=True)
    if old:
        rig,=[o for o in scene.objects if o.type=='ARMATURE']
        for ob in scene.objects:
            if ob.type=='MESH':
                ob.data.materials.clear()
                ob.data.materials.append(tint('Clay',(165,153,140)))
    else:
        rig,meta=rig_setup(root,work,key)
        if high:meta=read(root/'master.json')
        with np.load(root/('master.npz' if high else 'cage.npz')) as data:m=dict(data)
        mat=material(texpath,key,high) if model!='mono' else tint('Clay',(165,153,140))
        if high:
            # One removable plate per object. Keep both editable displacement layers.
            for j,part in enumerate(meta['parts']):
                i=part['point']
                k=part['start']
                r=slice(i,i+part['count'])
                t=slice(k,k+part['faces'])
                subset=dict(v=m['v'][r],f=m['f'][t]-i,n=m['n'][t],uv=m['uv'][t],owner=m['owner'][r],part=m['part'][t])
                o=mesh_object(part['name'],None,meta,subset,mat,[j])
                o['Joint']=part['bone']
                o['Pigment']=part['mat']
                for label,typ,arr,field in [('Base','FLOAT_VECTOR',m['base'][r]*.001,'vector'),
                    ('Axis','FLOAT_VECTOR',m['axis'][r],'vector'),('Bed_mm','FLOAT',m['offset'][r,0],'value'),
                    ('Cut_mm','FLOAT',m['offset'][r,1],'value')]:
                    layer=o.data.attributes.new(label,typ,'POINT')
                    layer.data.foreach_set(field,np.ascontiguousarray(arr,dtype='f').ravel())
            bpy.data.objects.remove(rig,do_unlink=True)
            rig=None
        else:mesh_object(key,rig,meta,m,mat)
    cam,plane=stage(scene,key,'HQ' not in views)
    def setup(view):
        if rig:show(rig,cam,plane,key,view)
        else:
            assert view in ('cover','front','top','back','claw','grip')
            angle(cam,plane,*dict(cover=((0,-.13,.24),23,40,1.99),front=((0,-.13,.24),0,9,1.99),
                    top=((0,-.13,.24),0,89.999,1.99),back=((0,-.13,.24),155,26,1.99),
                    claw=((-0.42,-.57,.14),-21,23,.516),grip=((-0.53,-.44,.72),-36,8,.487))[view])
    if 'save' in views:
        setup('cover')
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.shading.type='SOLID'
                space.shading.color_type='TEXTURE'
                space.region_3d.view_distance=2.2
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.region_3d.view_location=(0,-.12,.24)
                space.region_3d.view_perspective='ORTHO'
                space.clip_start=.005
            if area.type=='TIMELINE':area.spaces.active.show_seconds=True
        plane.hide_set(True)
        for obj in bpy.context.scene.objects:obj.select_set(False)
        for mat in bpy.data.materials:
            if mat.use_nodes and mat.node_tree:
                for q in mat.node_tree.nodes:
                    if q.type=='TEX_IMAGE' and q.image.name.startswith('albedo'):mat.node_tree.nodes.active=q
        scene.render.filepath='//'+model+'-render.png'
        dstfile=dst/(key+'-'+model+'.blend')
        assert not dstfile.exists()
        bpy.ops.wm.save_as_mainfile(filepath=str(dstfile),compress=True,relative_remap=False)
    for view in views:
        if view in ('HQ','save'):continue
        setup(view)
        scene.render.filepath=str(dst/(key+'-'+model+'-'+view+'.png'))
        bpy.ops.render.render(write_still=True)
        print('VIEW',view,flush=True)

if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    main(Path(a[0]),Path(a[1]),a[2],a[3],Path(a[4]),Path(a[5]),a[6:])
