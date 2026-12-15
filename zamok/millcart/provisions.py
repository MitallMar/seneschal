"""Wicker, wheat, scattered kernels. All lengths in metres, Z up."""
import bpy as b
from math import sin,cos,tau,pi,sqrt,exp
from mathutils import Vector
from random import Random
rng=Random(1390)
D=b.data
def mat(name,color,rough=.72):
    m=D.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    uv=nt.nodes.new('ShaderNodeTexCoord');uv.location=(-1050,0)
    n=nt.nodes.new('ShaderNodeTexNoise');n.location=(-800,0);n.inputs['Scale'].default_value=144
    nt.links.new(uv.outputs['Object'],n.inputs[0])
    r=nt.nodes.new('ShaderNodeValToRGB');r.location=(-540,120)
    for el,v in zip(r.color_ramp.elements,[.34,1.58]):el.color=(*(a*v for a in color),1)
    nt.links.new(n.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],bs.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.location=(-375,-190);bump.inputs['Distance'].default_value=.00069
    nt.links.new(n.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m
def add_basket(col):
    straw=[mat('Mill.Willow'+str(i),c) for i,c in enumerate([(.29,.133,.043),(.19,.084,.025),(.415,.218,.072)])]
    seed=[mat('Mill.Wheat'+str(i),c) for i,c in enumerate([(.48,.238,.052),(.265,.104,.019),(.647,.352,.098)])]
    verts=[];faces=[];slots=[]
    def emit(name,materials):
        me=D.meshes.new(name);me.from_pydata(verts,[],faces)
        for ma in materials:me.materials.append(ma)
        for f,i in zip(me.polygons,slots):
            f.use_smooth=True;f.material_index=i
        me.update()
        ob=D.objects.new(name,me);col.objects.link(ob)
        ob.location=(-.247,.687,.762)
        verts.clear();faces.clear();slots.clear()
        return ob
    def grid(n,m,fn,idx,loop=False):
        k=len(verts)
        for j in range(m if loop else m+1):
            for i in range(n):verts.append(fn(i*tau/n,j/m))
        for j in range(m):
            a=k+j*n;d=k+((j+1)%m if loop else j+1)*n
            for i in range(n):
                l=(i+1)%n
                faces.append((a+i,a+l,d+l,d+i));slots.append(idx)
    def wall(t,v,r=0):
        w=.137+.066*v+.012*sin(pi*v)+.0023*sin(3*t+.47)+r
        return Vector((w*cos(t),w*.94*sin(t),.007+.264*v+.003*sin(4*t+v*3)+.0045*v*cos(2*t)))
    stakes=23
    for j in range(22):
        def row(a,u):
            t=tau*u
            return wall(t,(j+.46+.515*sin(a))/22,.0048*cos(t*stakes/2+pi*j)+.0038*cos(a))
        grid(5,stakes*4,row,rng.choice([0,0,1,2]),True)
    for j in range(stakes):
        grid(6,9,lambda a,v:wall(j*tau/stakes+.021*sin(a),v,.004*cos(a)),1)
    for j in range(2):
        def braid(a,u):
            t=tau*u
            return wall(t,1,.0055*sin(t*39+j*pi)+.005*cos(a))+Vector((0,0,.0055*cos(t*39+j*pi)+.005*sin(a)))
        grid(6,195,braid,j,True)
    def loop(a,u):
        t=pi*u
        return (.202*cos(t)+.008*cos(a)*cos(t),.008*sin(a)-.038*sin(t),.268+(.236+.008*cos(a))*sin(t))
    grid(9,42,loop,1)
    for s in (-1,1):
        for j in range(4):
            grid(5,12,lambda a,u:(s*(.202+(.013+.0027*cos(a))*cos(tau*u)),(.015+.0027*cos(a))*sin(tau*u),.261+.005*j+.0027*sin(a)),2,True)
    grid(24,1,lambda a,u:(.138*cos(a),.13*sin(a),.004+.008*u),1)
    k=len(verts);verts.extend([(.138*cos(tau*i/24),.13*sin(tau*i/24),.004) for i in range(24)])
    faces.append(tuple(reversed(range(k,k+24))));slots.append(1)
    grid(7,96,lambda a,v:wall(v*tau,1,.006*cos(a))+Vector((0,0,.006*sin(a))),1,True)
    emit('Willow | gathering basket',straw)
    def level(x,y):return .244-.028*((x/.19)**2+(y/.18)**2)+.002*sin(44*x+23*y)
    def fill(a,v):
        x=.188*(1-.999*v)*cos(a);y=.177*(1-.999*v)*sin(a)
        return (x,y,level(x,y))
    grid(48,10,fill,3)
    grid(48,4,lambda a,v:wall(a,.016+.79*v,-.012),1)
    # Individual ovoid faceted kernels on the heaped surface.
    for i in range(3440):
        t=i*2.39996323+rng.uniform(-.021,.021);r=min(1.,sqrt((i+.5)/3240)+rng.uniform(-.015,.015))
        x=.184*r*cos(t);y=.175*r*sin(t);z=level(x,y)+rng.uniform(-.0003,.0021)
        if i>=3240:
            x=rng.uniform(-.165,.235);y=rng.uniform(.147,.264)
            if (x/.147)**2+(y/.14)**2<1:continue
            z=.0002
        ang=rng.random()*tau;w=rng.uniform(.0041,.0055)
        k=len(verts)
        for a,q,h in [(-w,0,0),(w,0,0)]+[(0,.00242*cos(j*tau/5),.002*sin(j*tau/5)) for j in range(5)]:
            verts.append((x+a*cos(ang)-q*sin(ang),y+a*sin(ang)+q*cos(ang),z+h))
        shade=rng.choice([0,0,0,1,2])
        for j in range(5):
            p=k+2+j;l=k+2+(j+1)%5
            faces.extend([(k,l,p),(k+1,p,l)]);slots.extend([shade,shade])
    bed=mat('Mill.WheatBed',(.335,.148,.026))
    nt=bed.node_tree;bs=nt.nodes.get('Principled BSDF')
    tc=next(n for n in nt.nodes if n.type=='TEX_COORD')
    vor=nt.nodes.new('ShaderNodeTexVoronoi');vor.location=(-850,-620)
    vor.inputs['Scale'].default_value=209;vor.feature='DISTANCE_TO_EDGE'
    nt.links.new(tc.outputs['Object'],vor.inputs[0])
    ramp=next(n for n in nt.nodes if n.type=='VALTORGB')
    ramp.color_ramp.elements[0].position=.0;ramp.color_ramp.elements[1].position=.23
    nt.links.new(vor.outputs[0],ramp.inputs[0])
    bm=next(n for n in nt.nodes if n.type=='BUMP')
    nt.links.new(vor.outputs[0],bm.inputs['Height']);bm.inputs['Distance'].default_value=.003
    emit('Wheat | grain',seed+[bed])
    rope=[mat('Mill.Hemp',(.245,.128,.05))]
    def cord(path,n,r):
        frame=Vector((1,0,0))
        rings=[]
        for i in range(n+1):
            t=i/n
            a=(path(t+.0001)-path(t-.0001)).normalized()
            # At the top of the eye the tangent is parallel to the initial X axis.
            if abs(a.dot(frame))>.999:
                frame=a.orthogonal().normalized()
            side=a.cross(frame).normalized()
            assert side.length>.99
            frame=side.cross(a).normalized()
            rings.append((path(t),frame,side))
        def point(u,v):
            p,f,g=rings[round(v*n)]
            return p+(f*cos(u)+g*sin(u))*r*(1+.09*sin(3*u+v*n*1.76))
        grid(9,n,point,0)
    def hank(t):
        a=t*tau*5
        return Vector((.652+t*.042+.005*cos(a),.982+(.068+.029*t)*sin(a)*(.75-.39*cos(a)),.862+.185*cos(a)+.012*sin(a*2)+.018*t))
    cord(hank,235,.008)
    cord(lambda t:Vector((.672+.04*cos(t*tau*4),.986+.048*sin(t*tau*4),.984+.055*t)),72,.0076)
    cord(lambda t:Vector((.629+.032*sin(t*tau),.981,1.037+.036*cos(t*tau))),32,.007)
    cord(lambda t:Vector((.69+.043*t+.01*sin(t*9),.99+.07*sin(5*t),1.01-.44*t)),60,.008)
    ob=emit('Hemp | hank',rope);ob.location=(0,0,0)
