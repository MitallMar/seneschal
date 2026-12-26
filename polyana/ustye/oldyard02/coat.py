"""Recoat an opened OldYard01 Blender master. Keep the existing vertices, nodes and topology."""
import bpy,sys,struct,json,math,random,numpy as np
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,hypot,exp
# Source of the v01 transforms and phase graph. Never regenerate the geometry.
here=Path(__file__).resolve().parent
script=here.parent/'oldyard01/build.py'
exec(compile(script.read_text('utf8').split('for name in models:build(name)')[0].replace('bpy.ops.wm.read_factory_settings(use_empty=True)',''),str(script),'exec'))
original=Path(bpy.data.filepath).parent.parent
assert original.resolve()!=root.resolve() and original.name=='OldYard01'
base=original/'source'
catalog={
    # scan, UV repeat in metres, target colour, tangent normal strength
    'oak':('hewn',1.66,(83,66,50),.78),
    'brown':('hewn',1.27,(112,85,57),.67),
    'boards':('hewn',1.42,(110,96,79),.76),
    'planks':('hewn',1.79,(86,72,54),.84),
    'faded':('paint',1.7,(130,142,133),.54),
    'iron':('blackiron',.68,(75,80,81),.81),
    'rust':('blackiron',.81,(133,96,76),.89),
    'brass':('bronze',.64,(169,122,69),.51),
    'rough':('wall',3.24,(116,111,101),.85),
    'mason':('field',3.85,(132,121,107),.84),
    'cut':('cut',1.38,(123,114,100),.38),
    'brick':('fired',2.24,(157,101,70),.9),
    'smoke':('fired',2.03,(68,56,48),.98),
    'lime':('lime',3.59,(184,162,130),.41),
    'banner':('cloth',1.03,(38,69,67),.39),
    'bale':('cloth',.89,(168,140,109),.45),
    'slate':('slate',1.1,(77,84,85),.47),
    'tile':('clay',1.54,(113,74,57),.47),
    'shingle':('shake',1.26,(82,82,75),.7)}
maps={}
def tex(name,slot):
    key=name+'_'+slot
    if key not in maps:
        f=root/'materials'/(key+'.jpg')
        im=bpy.data.images.load(str(f))
        if slot!='base':im.colorspace_settings.name='Non-Color'
        im.pack();im.filepath='//../materials/'+f.name
        maps[key]=im
    return maps[key]
def coat(m,k):
    key,_,_,strength=catalog[k]
    nd=m.node_tree.nodes;wire=m.node_tree.links.new
    nd.clear()
    def node(code,x,y):
        a=nd.new('ShaderNode'+code);a.location=(x,y);return a
    bs=node('BsdfPrincipled',190,170);wire(bs.outputs[0],node('OutputMaterial',525,162).inputs[0])
    vc=node('VertexColor',-583,555);vc.layer_name='Wear'
    def read_image(role,y):
        x=node('TexImage',-890,y);x.image=tex(key,role);return x.outputs[0]
    c=read_image('base',340)
    mix=node('MixRGB',-225,312);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    wire(c,mix.inputs[1]);wire(vc.outputs[0],mix.inputs[2]);wire(mix.outputs[0],bs.inputs['Base Color'])
    sep=node('SeparateColor',-298,27)
    wire(read_image('orm',58),sep.inputs[0]);wire(sep.outputs[1],bs.inputs['Roughness']);wire(sep.outputs[2],bs.inputs['Metallic'])
    n=node('NormalMap',-315,-272);n.inputs[0].default_value=strength
    wire(read_image('normal',-223),n.inputs[1]);wire(n.outputs[0],bs.inputs['Normal'])
    m.diffuse_color=(*(np.array(catalog[k][2])/255)**2.2,1)
    m.name='Yard02 / '+k
    m.use_backface_culling=True
def smooth(a,b,x):
    v=max(0,min(1,(x-a)/(b-a)))
    return v*v*(3-2*v)
def tone(n,k,x,y,z,lum):
    rgb=[min(1,(v/175)**2.15) for v in catalog[k][2]]
    # Areas where water, dust, smoke and hands change reflectance.
    mask=1.;patina=0
    rain=sin(x*4.211+y*3.144+z*.31)*.44+sin(.52*z+12.3*x+9.32*y)*.24+sin(1.48*x-1.11*y+z*1.52)*.32
    if k not in ['slate','shingle','tile','brass','banner','faded']:
        m=1-smooth(.03,.61+.24*rain,z)
        mask*=1-m*.47
        patina+=m*.67
    if k in ['mason','rough','lime','smoke','cut','brick']:
        mask*=.98+.13*rain
        if n=='inn' and k in ('mason','lime'):
            t=z if z<3.31 else z-3.28
            mask*=1-.36*smooth(2.2,3.15,t)
        if n=='scales' and k=='rough':mask*=1-.27*smooth(3.76,4.76,z)
    if n=='forge':
        ash=hypot((x+2.27)*.73,y+.19)
        if k in ('brick','rough','smoke','cut','oak','iron'):
            mask*=1-.79*(1-smooth(.51,2.57,ash))*smooth(.43,2.01,z)
            if z>=6.38:mask*=1-.68*smooth(6.51,8.07,z)
        if k=='shingle':mask*=1-.78*(1-smooth(.4,2.16,ash))
    if k in ['oak','brown','boards','planks','faded']:
        mask*=.98+.113*rain
        if n=='inn' and y<-4 and z<4.6 and -.5>x>-9.22:mask*=1.08
    if k in ['slate','shingle','tile']:
        roll=sin(1.35*x-.86*y+z*.27)+.56*sin(3.7*x+1.24*y-z*.53)
        patina+=smooth(.3,1.43,roll)*.69
        mask*=.996+.093*rain-.16*patina
    tt=mask*lum
    return [min(1,max(.001,a*tt*(1+b*patina))) for a,b in zip(rgb,[-.17,.085,-.19])]
def apply(n,ob,pieces):
    mesh=ob.data
    V=0;F=0
    uv=mesh.uv_layers.active;layer=mesh.color_attributes['Wear']
    data=np.empty(len(mesh.vertices)*4,'f'); layer.data.foreach_get('color',data)
    data=data.reshape((-1,4))
    uvdata=np.empty(len(uv.data)*2,'f');uv.data.foreach_get('uv',uvdata);uvdata=uvdata.reshape((-1,2))
    loc=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',loc);loc=loc.reshape((-1,3))
    for k,axis,variation,verts,faces,idx in pieces:
        nv=len(verts);nf=len(faces)
        pts=loc[V:V+nv]
        assert np.max(np.abs(pts-np.asarray(verts)))<.0001,(n,ob.name,idx)
        if k in catalog:
            rng0=random.Random(2431+idx)
            gain=(variation**.56)*rng0.uniform(.92,1.096)
            if k=='cut' and n=='scales':gain*=.92
            if k=='faded':gain*=.76
            tmp=uvdata[F*3:(F+nf)*3]
            # Roof shingles have individual cells with the worn lip at V=0.
            if k in ('slate','tile','shingle') and nv==24 and axis and max(np.ptp(pts,axis=0))<1.0:
                u,v=tmp[:,0].copy(),tmp[:,1].copy()
                it=rng0.randrange(16)
                for c in range(0,nf*3,6):
                    for ch,a in enumerate((u,v)):
                        l=a[c:c+6]
                        if np.ptp(l)<1e-6:continue
                        d=(l-np.min(l))/np.ptp(l)
                        if ch==1 and axis[1]<0:d=1-d
                        tmp[c:c+6,ch]=((it//4 if ch else it%4)+.011+.978*d)/4
            else:
                factor=spec[k][2]/catalog[k][1]
                tmp*=factor
                if k in ('mason','rough','brick','smoke','lime'):
                    # Consistent joints between adjacent sections, random shifts only for independent objects.
                    tmp[:,0]+=.16 if n=='forge' else .43
                    tmp[:,1]+=.15
            for j,(x,y,z) in enumerate(verts):
                data[V+j,:3]=tone(n,k,x,y,z,gain)
        V+=nv;F+=nf
    assert len(mesh.vertices)==V and len(mesh.polygons)==F,(ob.name,V,F)
    uv.data.foreach_set('uv',uvdata.ravel())
    layer.data.foreach_set('color',data.ravel());mesh.update()
for m in list(bpy.data.materials):
    k=m.name.split(' | ')[-1]
    if k in catalog:coat(m,k)
for n in models:
    d=json.loads((base/(n+'.json')).read_text('utf8'));blocks={}
    for file in d['files']:
        for p,vert,faces in glb(base/file):
            idx=int(p[1:]);block,k,axis,val=d['meta'][idx]
            blocks.setdefault(block,[]).append((k,axis,val,vert,faces,idx))
    allparts[n]={ob.name.split('_',1)[1]:ob for ob in bpy.data.collections[n].objects}
    for b,ob in allparts[n].items():
        ob.location=(0,0,0);apply(n,ob,blocks[b])
    print('RECOATED',n,len(blocks),flush=True)
for im in list(bpy.data.images):
    if im.users==0 and im not in maps.values():bpy.data.images.remove(im)
configure()
for n,blocks in allparts.items():
    for ob in blocks.values():ob.location.x={'forge':-16,'inn':.46,'scales':15.48}[n]
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            rv=area.spaces.active.region_3d
            rv.view_location=Vector((.21,0,3.6))
            rv.view_rotation=mathutils.Euler((1.21,0,-.224)).to_quaternion()
            rv.view_distance=40
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='TEXTURE'
save(out/'OldYard.blend')
if 'finish' in args:
    for n,blocks in allparts.items():
        for ob in blocks.values():ob.location=(0,0,0)
    for n in models:
        states={'forge':['full','foot','posts','rafters','building','start','repair','ruin'],'inn':['full','start'],'scales':['full']}[n]
        for mode in states:
            configure(n,mode)
            bpy.context.view_layer.objects.active=next(o for o in allparts[n].values() if o.select_get())
            file=out/(n+'.glb') if mode=='full' else out/'states'/(n+'_'+mode+'.glb')
            bpy.ops.export_scene.gltf(filepath=str(file),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_all_vertex_colors=True,export_vertex_color='ACTIVE')
