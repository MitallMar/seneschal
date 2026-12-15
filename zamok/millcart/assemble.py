"""Create the independent MillCart library asset from Baku and the cloth pass."""
import bpy as b, bmesh, sys, numpy as np
from pathlib import Path
from mathutils import Vector
from math import *
sys.path.insert(0,str(Path(__file__).parent))
from provisions import add_basket
D=b.data
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
out=Path(sys.argv[-1]).resolve()
b.context.preferences.filepaths.save_version=0
S.unit_settings.system='METRIC';S.unit_settings.scale_length=1
root=D.collections.new('MillCart | Complete');S.collection.children.link(root)
def col(n):
    c=D.collections.new(n);root.children.link(c);return c
def load(file,c):
    with D.libraries.load(str(out/file)) as (src,dst):dst.objects=src.objects
    for o in dst.objects:
        assert o.type=='MESH'
        c.objects.link(o)
    return dst.objects
cart=load('cart-final.blend',col('MillCart | Chassis'))
cargo=load('cargo.blend',col('MillCart | Linen'))
add_basket(col('MillCart | Provisions'))
images={}
for name in ['rough_wood','Displacement','Rough']:
    im=D.images.load(str(out/(name+'.jpg')))
    if name!='rough_wood':im.colorspace_settings.name='Non-Color'
    im.pack();images[name]=im
def material(m):
    m.use_nodes=True;nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    def node(k,x,y):
        a=nt.nodes.new('ShaderNode'+k);a.location=x,y;return a
    def put(s,v):
        if isinstance(v,b.types.NodeSocket):nt.links.new(v,s)
        else:s.default_value=v
    def mix(a,c,f,x,y,mode='MIX'):
        n=node('MixRGB',x,y);n.blend_type=mode
        for i,v in enumerate((f,a,c)):put(n.inputs[i],v)
        return n.outputs[0]
    def remap(v,a,c,d,e,x,y):
        n=node('MapRange',x,y)
        for i,w in enumerate((v,a,c,d,e)):put(n.inputs[i],w)
        return n.outputs[0]
    def tex(name,y):
        n=node('TexImage',-840,y);n.image=images[name];return n.outputs[0]
    def noise(scale,x,y):
        n=node('TexNoise',x,y);put(n.inputs[0],uv.outputs['Object'])
        put(n.inputs['Scale'],scale);put(n.inputs['Detail'],4.6);return n.outputs[0]
    uv=node('TexCoord',-1480,-150)
    dirt=noise(12,-1130,-560)
    fine=noise(260,-1140,-965)
    if m.name.startswith('Wood'):
        t=(.23,.113,.048,1);m.diffuse_color=t
        color=mix(tex('rough_wood',840),(1.43,.93,.56,1),1,-435,775,'MULTIPLY')
        color=mix(color,remap(dirt,.24,.77,.57,1.31,-800,-533),.6,-230,650,'MULTIPLY')
        rough=remap(tex('Rough',520),.05,.94,.46,.88,-536,330)
        height=tex('Displacement',170);dep=.0032
        bs.inputs['Specular IOR Level'].default_value=.28
    else:
        iron=m.name=='Iron'
        t=(.066,.071,.074,1) if iron else (.092,.028,.011,1)
        m.diffuse_color=t
        color=mix(t,(.137,.057,.02,1),remap(dirt,.44,.74,0,.8,-798,550),-445,590)
        color=mix(color,remap(fine,.31,.71,.39,1.49,-720,267),.65,-200,525,'MULTIPLY')
        rough=remap(dirt,.2,.77,.34,.81,-564,-130)
        height=fine;dep=.00087
        bs.inputs['Metallic'].default_value=.84 if iron else .0
    if m.name.startswith('Wood'):
        geo=node('NewGeometry',-2100,1400)
        sep=node('SeparateXYZ',-1870,1400);put(sep.inputs[0],geo.outputs['Normal'])
        upward=remap(sep.outputs['Z'],.8,.99,0,1,-1660,1400)
        dust=remap(dirt,.56,.75,0,.43,-1630,1050)
        amount=node('Math',-1350,1400);amount.operation='MULTIPLY'
        put(amount.inputs[0],upward);put(amount.inputs[1],dust)
        color=mix(color,(.68,.555,.38,1),amount.outputs[0],-177,1020)
    # Lower parts collect soil. World at the origin of the complete asset, not the yard.
    geo=node('Attribute',-1140,-1300);geo.attribute_name='MillDust'
    color=mix(color,(.163,.111,.063,1),geo.outputs['Fac'],-58,365)
    put(bs.inputs['Base Color'],color);put(bs.inputs['Roughness'],rough)
    n=node('Bump',-278,-605);put(n.inputs['Height'],height);put(n.inputs['Distance'],dep);put(n.inputs['Strength'],.76)
    put(bs.inputs['Normal'],n.outputs[0])
    m.name='Mill.'+m.name
for ma in list(cart[0].data.materials):material(ma)
b.context.view_layer.update()
for ob in root.all_objects:
    me=ob.data
    if ob in cart or ob.name.startswith('Willow'):
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        for f in bm.faces:f.smooth=True
        for e in bm.edges:e.smooth=e.calc_face_angle(0)<(.57 if ob in cart else 1.8)
        bm.to_mesh(me);bm.free()
    if ob in cart:
        attr=me.attributes.new('MillDust','FLOAT','POINT')
        for v in me.vertices:
            x,y,z=ob.matrix_world@v.co
            attr.data[v.index].value=max(0,min(1,(.29-z)*2.6))*(.67+.26*sin(y*19+5*x+25*z))
    if not me.uv_layers:
        uv=me.uv_layers.new(name='Surface')
        for f in me.polygons:
            dominant=max(range(3),key=lambda i:abs(f.normal[i]))
            mat=me.materials[f.material_index].name
            vertical='XYZ'.index(mat[-1]) if mat.startswith('Mill.Wood') else 2
            if vertical==dominant:vertical=(vertical+1)%3
            horizontal=3-vertical-dominant
            for li in f.loop_indices:
                p=me.vertices[me.loops[li].vertex_index].co
                u,v=p[horizontal],p[vertical]
                if ob.name.startswith('Wheel') and mat.startswith('Mill.Wood') and abs(f.normal.x)>.5:
                    r=hypot(p.y,p.z)
                    if r>.42:
                        a=atan2(p.y,p.z)
                        if f.center.y<0 and a>pi/2:a-=tau
                        u,v=r,a*.46
                uv.data[li].uv=(u*.98+.2,v*.73+.47)
    assert me.materials and not me.validate(verbose=False),ob.name
    me.calc_loop_triangles()
    assert all(t.area>0 for t in me.loop_triangles),ob.name
    print(ob.name,len(me.vertices),len(me.uv_layers))
total=sum(len(p.vertices)-2 for o in root.all_objects for p in o.data.polygons)
print('TOTAL',total,len(root.all_objects))
assert total<=180000
root.asset_mark();root.asset_data.description='Two-wheel mill cart, linen sacks, willow basket and wheat. Forward -Y, Z up.'
S.world=D.worlds.new('MillCart sky');S.world.color=(.35,.35,.35)
S.render.engine='CYCLES'
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.region_3d.view_distance=4.8;sp.region_3d.view_location=(0,-.55,.8)
        sp.region_3d.view_rotation=Vector((-4,-5,-2.6)).to_track_quat('-Z','Y')
        sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True
b.ops.wm.save_as_mainfile(filepath=str(out/'MillCart.blend'),compress=True)
