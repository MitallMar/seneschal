"""Dry riverbed and calibrated, static boot gauges. Kept out of the GLB."""
from math import sin,cos,pi
import random
import bpy
from mathutils import Vector
from form import linear
from spine import H,PAD

def rgba(c):return (*linear(c),1.)

def material(name,a,b,scale,grain,rough=.7,bump=.16):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    mat.diffuse_color=rgba(b); nd=mat.node_tree.nodes
    link=mat.node_tree.links.new
    bs=nd.get('Principled BSDF');bs.inputs['Roughness'].default_value=rough
    uv=nd.new('ShaderNodeTexCoord');uv.location=(-1050,0)
    n=nd.new('ShaderNodeTexNoise');n.location=(-800,230)
    n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=6.
    n.inputs['Roughness'].default_value=.73
    link(uv.outputs['Object'],n.inputs['Vector'])
    ramp=nd.new('ShaderNodeValToRGB');ramp.location=(-500,320)
    ramp.color_ramp.elements[0].position=.255;ramp.color_ramp.elements[1].position=.741
    ramp.color_ramp.elements[0].color=rgba(a);ramp.color_ramp.elements[1].color=rgba(b)
    link(n.outputs['Fac'],ramp.inputs['Fac']);link(ramp.outputs[0],bs.inputs['Base Color'])
    f=nd.new('ShaderNodeTexNoise');f.location=(-800,-110)
    f.inputs['Scale'].default_value=grain;f.inputs['Detail'].default_value=4.
    link(uv.outputs['Object'],f.inputs['Vector'])
    add=nd.new('ShaderNodeMath');add.operation='MULTIPLY_ADD';add.location=(-540,-70)
    add.inputs[1].default_value=.53
    link(n.outputs['Fac'],add.inputs[0]);link(f.outputs['Fac'],add.inputs[2])
    bumpnode=nd.new('ShaderNodeBump');bumpnode.location=(-300,-80)
    bumpnode.inputs['Strength'].default_value=bump;bumpnode.inputs['Distance'].default_value=.004
    link(add.outputs[0],bumpnode.inputs['Height']);link(bumpnode.outputs['Normal'],bs.inputs['Normal'])
    return mat

def patch(name,verts,faces,mat,coll,smooth=True):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);coll.objects.link(ob)
    me.materials.append(mat)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return ob

def lathe(name,x,y,profile,mat,coll,n=48,wrinkle=0.,seed=0):
    verts=[];faces=[]
    for i,rec in enumerate(profile):
        z,w,h,off=rec
        for j in range(n):
            a=2*pi*j/n
            dr=wrinkle*(.60*cos(a*7-z*16)+.4*sin(11*a+i*.37+seed)) if 0<i<len(profile)-1 else 0
            wave=wrinkle*.66*sin(a*3+z*13+seed)
            verts.append((x+(w+dr)*cos(a),y+off+(h+dr)*sin(a),z+wave))
            if i:
                a0=(i-1)*n+j;b=(i-1)*n+(j+1)%n
                faces.append((a0,b,b+n,a0+n))
    faces.extend((tuple(range(n-1,-1,-1)),tuple(range(len(verts)-n,len(verts)))))
    return patch(name,verts,faces,mat,coll)

def gauges(scene):
    coll=bpy.data.collections.new('Gauge | two shins')
    scene.collection.children.link(coll)
    leather=material('Leather','301e1a','855338',32,460,.58)
    warm=material('Leather | straps','4e2c1f','ac7945',28,462,.57)
    rubber=material('Sole','191512','3f2d20',21,145,.81)
    cloth=material('Canvas','39332e','69584a',11,300,.92)
    brass=material('Brass','724721','b3884c',90,250,.44)
    brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.54
    for side in (-1,1):
        x=side*H
        def skin(id,profile,mat,wr=0,n=48):
            return lathe(id+str(side),x,0,profile,mat,coll,n,wr,side*1.35)
        skin('Outsole',[(.0001,.068,.142,-.071),(.006,.074,.153,-.074),(.024,.075,.153,-.074),
                        (.029,.074,.151,-.074),(.032,.071,.149,-.074)],rubber)
        skin('Boot',[(.028,.072,.149,-.074),(.035,.073,.150,-.074),(.048,.072,.149,-.072),
                     (.069,.070,.139,-.067),(.080,.066,.123,-.054),(.088,.064,.109,-.041),
                     (.103,.063,.083,-.018),(.123,.067,.074,-.005),(.128,.065,.073,-.003),
                     (.146,.063,.069,0),(.151,.068,.074,0),(.165,.067,.071,0),
                     (.185,.071,.074,0),(.217,.074,.077,0),(.242,.078,.079,0),
                     (.271,.080,.080,0),(.319,.081,.081,0),(.342,.077,.077,0),
                     (.358,.076,.076,0),(.377,.078,.078,0),(.394,.076,.076,0)],leather,.0008)
        skin('Welt',[(.025,.074,.151,-.074),(.029,.076,.154,-.074),(.034,.076,.153,-.074),(.037,.073,.15,-.074)],warm)
        for z,r,h in ((.111,.074,.019),(.251,.082,.022),(.315,.082,.019),(.371,.0815,.036)):
            band=[(z-h/2,r-.005,r-.005,0),(z-h/2+.002,r,r,0),(z+h/2-.002,r,r,0),(z+h/2,r-.004,r-.004,0)]
            skin('Cuff',band,warm,n=64)
            if z>.15:
                for t in (z-h/2+.003,z+h/2-.003):
                    skin('Edge',[(t-.0015,r-.001,r-.001,0),(t,r+.0001,r+.0001,0),
                                (t+.0015,r-.001,r-.001,0)],brass,n=64)
        skin('Gaiter',[(z,r,r,0) for z,r in [(.37,.067),(.39,.073),(.402,.076),(.417,.072),(.43,.078),
              (.448,.072),(.461,.077),(.48,.073),(.50,.077),(.53,.073),(.56,.078),(.578,.072),
              (.60,.078),(.642,.074),(.68,.077),(.708,.069),(.72,.058)]],cloth,.003)
        skin('Cap',[(.714,.058,.058,0),(.723,.059,.059,0),(.729,.056,.056,0),(.73,.05,.05,0)],leather)
        skin('Inlay',[(.729,.041,.041,0),(.7308,.04,.04,0)],brass)
        # Recessed stitched fronts and closures within the shin gauge.
        for j in range(8):
            z=.163+.012*j
            r=.0695+.0090*j/7
            for sign in (-1,1):
                u=.032*sign
                xx=x+u;yy=-.90*r
                lathe('Eyelet',xx,yy,[(z-.003,.002,.003,0),(z,.0032,.004,0),(z+.003,.002,.003,0)],brass,coll,10)
            shift=.031*(-1)**j
            lace=bpy.data.curves.new('Cord','CURVE'); lace.dimensions='3D';lace.bevel_depth=.0018;lace.bevel_resolution=1
            arc=lace.splines.new('POLY');arc.points.add(8)
            for k,pt in enumerate(arc.points):
                dx=shift*(1-k/4); dz=z+.012*k/8
                pt.co=(x+dx,-((r+.002+.001*k/8)**2-dx**2)**.5,dz,1)
            lace.materials.append(warm)
            obj=bpy.data.objects.new('Lace',lace);coll.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    cords=[o for o in coll.objects if o.type=='CURVE']
    for obj in cords:obj.select_set(True)
    bpy.context.view_layer.objects.active=cords[0]
    bpy.ops.object.convert(target='MESH')
    return coll

def setting(scene):
    coll=bpy.data.collections.new('Dry channel')
    scene.collection.children.link(coll)
    dirt=material('Silt','2d2627','97745a',3.75,162,.95,.73)
    nd=dirt.node_tree.nodes; lk=dirt.node_tree.links.new
    uv=nd.get('Texture Coordinate');bs=nd.get('Principled BSDF')
    crack=nd.new('ShaderNodeTexVoronoi');crack.feature='DISTANCE_TO_EDGE'
    crack.inputs['Scale'].default_value=2.8
    # Bend the fracture lines rather than drawing a regular pavement.
    warp=nd.new('ShaderNodeTexNoise');warp.inputs['Scale'].default_value=4.8;warp.inputs['Detail'].default_value=5.0
    lk(uv.outputs['Object'],warp.inputs['Vector'])
    scale=nd.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=.092
    lk(warp.outputs['Color'],scale.inputs[0])
    offset=nd.new('ShaderNodeVectorMath');offset.operation='ADD'
    lk(uv.outputs['Object'],offset.inputs[0]);lk(scale.outputs[0],offset.inputs[1]);lk(offset.outputs[0],crack.inputs['Vector'])
    rm=nd.new('ShaderNodeValToRGB');rm.color_ramp.elements[0].color=(.42,.385,.34,1.)
    rm.color_ramp.elements[1].position=.008
    lk(crack.outputs['Distance'],rm.inputs['Fac'])
    mix=nd.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.46;lk(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
    lk(rm.outputs[0],mix.inputs[2]);lk(mix.outputs[0],bs.inputs['Base Color'])
    bump=nd.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.42
    bump.inputs['Distance'].default_value=.002
    lk(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    lk(rm.outputs['Color'],bump.inputs['Height']);lk(bump.outputs['Normal'],bs.inputs['Normal'])
    rocks=[material('Shale %d'%i,c,d,22,295,.84,.42) for i,(c,d) in enumerate([
        ('3d3230','99765b'),('433732','8e816e'),('3c3330','635443'),('675542','bc9e70')])]
    patch('Riverbed',[(-28,-28,0),(28,-28,0),(28,28,0),(-28,28,0)],[(0,1,2,3)],dirt,coll,False)
    rng=random.Random(274)
    def stone(x,y,w,h,t,mat,name):
        n=8;verts=[];polys=[]
        rot=rng.random()*pi
        radius=[rng.uniform(.82,1.14) for j in range(n)]
        for k,(z,r) in enumerate(((-t*.5,.92),(t*.37,1.),(t*.78,.87),(t,.64))):
            for j in range(n):
                a=j*2*pi/n
                dx=w*r*radius[j]*cos(a);dy=h*r*radius[j]*sin(a)
                verts.append((x+dx*cos(rot)-dy*sin(rot),y+dx*sin(rot)+dy*cos(rot),z+t*rng.uniform(-.086,.086)))
                if k:
                    a0=(k-1)*n+j;b=(k-1)*n+(j+1)%n
                    polys.append((a0,b,b+n,a0+n))
        polys.append(tuple(range(3*n,4*n)))
        return patch(name,verts,polys,mat,coll,False)
    for i in range(540):
        x,y=rng.uniform(-2.2,2.2),rng.uniform(-1.7,1.7)
        if abs(x)<.875 and abs(y)<.612: continue
        r=rng.uniform(.012,.115)**1.17
        stone(x,y,r,r*rng.uniform(.4,.87),r*rng.uniform(.32,.85),rng.choice(rocks),'Shale')
    for _ in range(110):
        x=rng.uniform(-1.45,1.45);y=rng.uniform(-1.12,1.12)
        for k in range(rng.randint(2,8)):
            px=x+rng.gauss(0,.035);py=y+rng.gauss(0,.030)
            if abs(px)<.842 and abs(py)<.592:continue
            r=rng.uniform(.003,.018)
            stone(px,py,r,r*rng.uniform(.52,.96),.51*r,rng.choice(rocks),'Chips')
    for x,y in [(-.08,.015),(.08,.02),(.58,-.52),(-.49,-.54)]:
        for i in range(6):
            r=rng.uniform(.003,.010)
            stone(x+rng.gauss(0,.017),y+rng.gauss(0,.016),r,r*.75,r*.46,rng.choice(rocks),'Grit')
    # A single fixed, low boss under the four claws. It remains with the stand.
    x,y=PAD[0]+.032,PAD[1]-.004
    lathe('Lower shale',x+.033,y-.015,[(-.005,.177,.127,0),(.006,.16,.108,0),(.0115,.125,.095,0),(.012,.115,.082,0)],rocks[0],coll,11,.0015)
    lathe('Grip ledge',x,y,[(-.008,.052,.052,0),(.010,.043,.043,0),(.022,.055,.055,0),
             (.03,.071,.071,0),(.036,.064,.064,0),(.03739,.051,.051,0)],rocks[1],coll,24,.00025)
    return coll

def camera(scene,name,pos,aim,span):
    cam=bpy.data.cameras.new(name);cam.type='ORTHO';cam.ortho_scale=span
    body=bpy.data.objects.new(name,cam);scene.collection.objects.link(body)
    body.location=Vector(pos); body.rotation_euler=(Vector(aim)-body.location).to_track_quat('-Z','Y').to_euler()
    return body

def light(scene,name,pos,aim,energy,size,color):
    L=bpy.data.lights.new(name,'AREA');L.energy=energy;L.shape='DISK';L.size=size;L.color=color
    obj=bpy.data.objects.new(name,L);scene.collection.objects.link(obj)
    obj.location=pos;obj.rotation_euler=(Vector(aim)-obj.location).to_track_quat('-Z','Y').to_euler()

def stage(scene):
    stand=gauges(scene);setting(scene)
    scene.world=bpy.data.worlds.new('Cool cave')
    scene.world.use_nodes=True; bg=scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value=(.33,.43,.50,1);bg.inputs['Strength'].default_value=.28
    light(scene,'Oculus',(-1.85,-1.45,3.8),(0,0,.1),210,1.65,(1.,.89,.71))
    light(scene,'Cool rim',(.54,1.9,2.1),(0,0,.15),137,1.25,(.64,.85,1.))
    light(scene,'Bounce',(2.4,-1.6,1.6),(0,0,.28),51,1.6,(1.,.83,.72))
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.12
    scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1440;scene.render.resolution_y=1080
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    scene.cycles.max_bounces=4
    scene.render.use_persistent_data=True
    scene.camera=camera(scene,'Catch',(.9,-3.15,2.16),(-.035,-.126,.21),2.13)
    camera(scene,'Noose',(3.5,-.35,4.2),(.0,0,.04),1.96)
    camera(scene,'Front',(-.2,-4.,1.02),(.06,-.15,.296),1.58)
    camera(scene,'Top',(0,-.0001,4.),(0,-.0001,.05),2.55)
    camera(scene,'Palm',(1.82,-1.30,1.05),(.57,-.3,.067),.42)
    return stand
