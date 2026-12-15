"""Cycles surface study. Run on the original Vesper_Hall.blend."""
import bpy as b, sys
from pathlib import Path
from mathutils import Vector
D,S=b.data,b.context.scene
out=Path(D.filepath).parent/'Patina'
final=sys.argv[-1]=='final'
b.context.preferences.filepaths.save_version=0
maps={}
for key in ('diff','disp','rough'):
    im=D.images.load(str(out/(key+'.jpg')))
    if key!='diff': im.colorspace_settings.name='Non-Color'
    im.pack()
    maps[key]=im

def surface(name):
    tree=D.materials[name].node_tree
    ns=tree.nodes
    bs=next(n for n in ns if n.type=='BSDF_PRINCIPLED')
    def node(typ,label,x,y):
        a=ns.new('ShaderNode'+typ)
        a.location=(x,y)
        a.label=label
        return a
    def put(pin,v):
        if isinstance(v,b.types.NodeSocket):tree.links.new(v,pin)
        else:pin.default_value=v
    def source(slot):
        i=bs.inputs[slot]
        return i.links[0].from_socket if i.is_linked else i.default_value
    def remap(a,lo,hi,p,q,x,y):
        n=node('MapRange','Range',x,y)
        for i,v in enumerate((a,lo,hi,p,q)):put(n.inputs[i],v)
        return n.outputs[0]
    def math(op,a,c,x,y):
        n=node('Math',op,x,y);n.operation=op
        put(n.inputs[0],a);put(n.inputs[1],c)
        return n.outputs[0]
    def mix(a,c,f,x,y,mode='MIX'):
        n=node('MixRGB',mode,x,y);n.blend_type=mode
        for i,v in enumerate((f,a,c)):put(n.inputs[i],v)
        return n.outputs[0]
    def noise(u,f,x,y,detail=3):
        n=node('TexNoise','Grain',x,y)
        put(n.inputs[0],u);put(n.inputs['Scale'],f);put(n.inputs['Detail'],detail)
        return n.outputs[0]
    def bump(a,d,x,y,prev=None):
        n=node('Bump','Relief',x,y)
        put(n.inputs['Height'],a);put(n.inputs['Distance'],d);put(n.inputs['Strength'],.75)
        if prev is not None:put(n.inputs['Normal'],prev)
        return n.outputs[0]
    def scale(u,v,x,y):
        n=node('VectorMath','Direction',x,y);n.operation='MULTIPLY'
        put(n.inputs[0],u);put(n.inputs[1],v)
        return n.outputs[0]
    wood=name in ('Oak','Beam')
    leather=name in ('Leather','Cord','Piping')
    paint=name in ('Lacquer','Gesso','Ochre')
    textile=name in ('Wine','Thread')
    if wood:
        for a in list(ns):
            if a.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):ns.remove(a)
    bs.location=(1810,100)
    next(n for n in ns if n.type=='OUTPUT_MATERIAL').location=(2190,100)
    uv=node('TexCoord','Local',-1550,1440).outputs['Object']
    patches=noise(uv,13,-1280,1480,5)
    pits=noise(uv,196,-1280,1070,3)
    mottled=math('ADD',patches,pits,-970,1380)
    if wood:
        mp=node('Mapping','Along board',-1330,530)
        put(mp.inputs[0],uv)
        mp.inputs['Scale'].default_value=(.97,.97,.97)
        if name=='Beam':mp.inputs['Rotation'].default_value[1]=1.57079633
        def tex(k,y):
            n=node('TexImage',k,-960,y);n.image=maps[k];n.projection='BOX';n.projection_blend=.12
            put(n.inputs[0],mp.outputs[0]);return n.outputs[0]
        hue=node('HueSaturation','Smoked oak',-570,480)
        put(hue.inputs['Color'],tex('diff',520));put(hue.inputs['Saturation'],.65);put(hue.inputs['Value'],1.89)
        height=tex('disp',-120)
        col=mix(mix(hue.outputs[0],(.103,.048,.019,1),.18,-485,850),remap(height,.38,.62,.49,1.32,-570,110),.57,-260,480,'MULTIPLY')
        rough=remap(tex('rough',-520),.09,.45,.53,.88,-550,-510)
        normal=bump(height,.0031,-290,-90)
        grain=noise(scale(mp.outputs[0],(1,1,.065),-540,-830),1530,-340,-830)
        normal=bump(grain,.00051,-80,-280,normal)
        bs.inputs['Specular IOR Level'].default_value=.24
    else:
        col=source('Base Color')
        rough=source('Roughness')
        normal=source('Normal')
        if leather:
            cells=node('TexVoronoi','Leather pores',-760,1950)
            put(cells.inputs['Vector'],uv);put(cells.inputs['Scale'],610);cells.feature='DISTANCE_TO_EDGE'
            normal=bump(cells.outputs[0],.00032,30,1690,bump(pits,.0011,-250,1690))
            rough=remap(mottled,.62,1.38,.42,.78,40,1300)
        if paint:
            normal=bump(pits,.00052,100,1700,normal)
            if name=='Lacquer':bs.inputs['Coat Weight'].default_value=.066
        if textile:
            warp=noise(scale(uv,(1,1,.08),-770,2000),1380,-540,2000)
            weft=noise(scale(uv,(.06,.06,1),-770,2440),1700,-540,2440)
            normal=bump(weft,.00031,185,2100,bump(warp,.00033,-40,1900,normal))
    col=mix(col,remap(mottled,.62,1.38,.48,1.43,65,1120),.55 if not textile else .43,410,1110,'MULTIPLY')
    if name not in ('Mail','Thread','Piping','Wine'):
        bv=node('Bevel','Exposed corners',-660,2940);bv.samples=5
        bv.inputs['Radius'].default_value=.005 if wood else .0018
        geo=node('NewGeometry','Surface',-680,2660)
        diff=node('VectorMath','Edge',-340,2900);diff.operation='DISTANCE'
        put(diff.inputs[0],bv.outputs[0]);put(diff.inputs[1],geo.outputs['Normal'])
        edge=remap(diff.outputs[1],.035,.52,0,1,-120,2850)
        wear=math('MULTIPLY',edge,remap(mottled,.83,1.32,0,.67,150,2590),380,2850)
        scratchvec=node('Mapping','Rub',-1280,3400)
        put(scratchvec.inputs[0],uv)
        scratchvec.inputs['Rotation'].default_value[1]=.47 if not wood else .14
        scratchvec.inputs['Scale'].default_value=(.041,1,1)
        cuts=remap(noise(scratchvec.outputs[0],815,-930,3390,1),.676,.784,0,.77,-680,3390)
        scratches=math('MULTIPLY',cuts,remap(patches,.5,.68,0,1,-400,3390),-160,3380)
        wear=math('MAXIMUM',wear,scratches,630,2780)
        if paint or leather:
            flecks=remap(mottled,1.285,1.398,0,.89,580,2280)
            wear=math('MAXIMUM',wear,flecks,840,2510)
        tint=(.36,.174,.059,1) if wood else (.36,.178,.068,1) if leather or paint else (.54,.48,.36,1) if name in ('Gold','Bright') else (.36,.38,.395,1)
        col=mix(col,tint,wear,1200,1190)
        normal=bump(math('SUBTRACT',1,scratches,780,1800),.00029,1150,1720,normal)
        rough=mix(rough,(.365,.365,.365,1),wear,1170,730)
    put(bs.inputs['Base Color'],col);put(bs.inputs['Roughness'],rough);put(bs.inputs['Normal'],normal)
for name in 'Oak Beam Steel Edge Gold Bright Iron Leather Cord Lacquer Gesso Ochre Wine Thread Mail Piping'.split():
    surface(name)
prefs=b.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
if not any(d.use for d in prefs.devices):S.cycles.device='CPU'
S.cycles.samples=36 if final else 7
ca=D.cameras.new('Timber');ca.lens=88
ob=D.objects.new('Timber',ca);D.collections['Studio'].objects.link(ob)
ob.location=(.19,-1.23,1.4)
ob.rotation_euler=(Vector((.79,0,1.131))-ob.location).to_track_quat('-Z','Y').to_euler()
if final:b.ops.wm.save_as_mainfile(filepath=str(out/'Vesper_Hall_Patina.blend'),compress=True)
for name,w,h in [('Timber',1700,1300),('Detail',1800,1280),('Display',2160,1620),('Hall',2400,1800)]:
    S.camera=D.objects[name]
    if name=='Display':S.camera.data.shift_x=-.078
    for obj in S.objects:
        if obj.type=='MESH' and obj.name!='Sweep' and obj.name not in D.collections['Vesper | Display'].all_objects:
            obj.hide_render=name!='Hall'
    S.render.resolution_x,S.render.resolution_y=w,h
    S.render.resolution_percentage=100 if final else 46
    S.render.filepath=str(out/(name+('' if final else '-proof')+'.png'))
    b.ops.render.render(write_still=True)
