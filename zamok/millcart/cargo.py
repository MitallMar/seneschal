"""Flax cargo study on a mill cart, Blender 5.2.1 background.
Procedural linen and ropes. No third-party data or textures.
Usage: blender -b --factory-startup --python-exit-code 1 -P cargo.py -- outputs/millcart
"""
import bpy as b, bmesh, sys, random, json
from pathlib import Path
from mathutils import Vector
from math import *
D=b.data
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
b.context.preferences.filepaths.save_version=0
V=Vector
def mat(name,co,stripe=None):
    ma=D.materials.new(name);ma.use_nodes=True;ma.diffuse_color=(*co,1)
    nt=ma.node_tree;bs=nt.nodes.get("Principled BSDF")
    def node(k,x,y):
        a=nt.nodes.new("ShaderNode"+k);a.location=(x,y);return a
    def put(i,v):
        if isinstance(v,b.types.NodeSocket):nt.links.new(v,i)
        else:i.default_value=v
    def op(k,a,c,x,y):
        n=node("Math",x,y);n.operation=k;put(n.inputs[0],a);put(n.inputs[1],c);return n.outputs[0]
    def noise(u,f,x,y):
        n=node("TexNoise",x,y);put(n.inputs[0],u);put(n.inputs['Scale'],f);put(n.inputs['Detail'],5.);return n.outputs[0]
    def mix(a,c,f,x,y,mode="MIX"):
        n=node("MixRGB",x,y);n.blend_type=mode
        for i,v in enumerate((f,a,c)):put(n.inputs[i],v)
        return n.outputs[0]
    def ramp(v,a,c,x,y,lo=.28,hi=.73):
        n=node("ValToRGB",x,y);put(n.inputs[0],v)
        for e,q,t in zip(n.color_ramp.elements,(a,c),(lo,hi)):
            e.position=t;e.color=(*q,1)
        return n.outputs[0]
    bs.inputs['Roughness'].default_value=.82
    bs.inputs['Sheen Weight'].default_value=.17
    pos=node('TexCoord',-2180,300)
    blot=noise(pos.outputs['Object'],14,-1850,650)
    col=ramp(blot,[a*.62 for a in co],[a*1.25 for a in co],-1110,630)
    fine=noise(pos.outputs['Object'],429,-1320,-870)
    h=fine
    if stripe:
        sep=node('SeparateXYZ',-1820,210);put(sep.inputs[0],pos.outputs['UV'])
        u,v=sep.outputs[0],sep.outputs[1]
        # Woven bands, slightly broken into threads and darkened at base.
        uf=op('FRACT',op('ADD',op('MULTIPLY',u,2,-1600,370),.27 if 'woad' in name else .0,-1570,855),0,-1410,370)
        a=op('ABSOLUTE',op('SUBTRACT',uf,.5,-1210,370),0,-1020,370)
        band=op('ADD',op('LESS_THAN',a,.019,-810,370),
                op('MULTIPLY',op('GREATER_THAN',a,.032,-810,200),op('LESS_THAN',a,.039,-810,20),-620,110),-430,330)
        col=mix(col,(*stripe,1),op('MULTIPLY',band,op('MULTIPLY',fine,1.56,-410,50),-215,200),30,530)
        grub=ramp(v,[.56,.46,.39],[1,1,1],-500,-175,.02,.22)
        col=mix(col,grub,.73,250,460,"MULTIPLY")
        wu=op('SINE',op('MULTIPLY',u,3360,-1650,-200),0,-1440,-200)
        wv=op('SINE',op('MULTIPLY',v,2490,-1650,-385),0,-1440,-385)
        h=op('ADD',op('MULTIPLY',op('MULTIPLY',wu,wv,-1230,-320),.22,-1020,-310),fine,-815,-480)
    bump=node("Bump",0,-490);put(bump.inputs['Distance'],.00071);put(bump.inputs['Strength'],.75);put(bump.inputs['Height'],h)
    put(bs.inputs['Normal'],bump.outputs[0])
    put(bs.inputs['Base Color'],mix(col,ramp(fine,[.26]*3,[1.54]*3,85,-50),.66,460,240,'MULTIPLY'))
    bs.location=(745,460);nt.nodes.get("Material Output").location=(1135,450)
    return ma
linen=[mat("Flax | madder",(.42,.287,.157),(.152,.028,.012)),
       mat("Flax | woad",(.552,.43,.285),(.028,.062,.072)),
       mat("Flax | rye",(.335,.20,.09),(.044,.014,.006)),
       mat("Flax | worn",(.472,.335,.203),(.159,.033,.011))]
cord=mat("Spun hemp",(.213,.11,.041))
twine=mat("Waxed thread",(.46,.312,.164))
edge=mat("Selvedge",(.28,.155,.066))
lining=mat("Sack lining",(.095,.054,.023))
def mesh(name,verts,faces,ma,n=0):
    m=D.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=D.objects.new(name,m);C.objects.link(o);m.materials.append(ma)
    if n:
        uv=m.uv_layers.new(name='Warp')
        for p in m.polygons:
            wrap=any(v%n==n-1 for v in p.vertices)
            for k in p.loop_indices:
                idx=m.loops[k].vertex_index
                u=(idx%n)/n
                if wrap and idx%n==0:u=1
                uv.data[k].uv=(u,(idx//n)/(len(verts)//n-1))
    for p in m.polygons:p.use_smooth=True
    return o
def loft(name,rs,ma,cap=False):
    n=len(rs[0])
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(rs)-1) for i in range(n)]
    if cap:f.append(tuple(reversed(range(n))))
    return mesh(name,[v for r in rs for v in r],f,ma,n)
def pipe(pts,r,k=5,loop=False):
    prev=None;start=len(vs)
    for i,p in enumerate(pts):
        tangent=(pts[(i+1)%len(pts) if loop else min(i+1,len(pts)-1)]-pts[i-1 if loop else max(0,i-1)]).normalized()
        if prev is None:prev=tangent.orthogonal()
        x=(prev-tangent*prev.dot(tangent)).normalized();y=tangent.cross(x);prev=x
        vs.extend([p+r*(cos(tau*j/k)*x+sin(tau*j/k)*y) for j in range(k)])
    for i in range(len(pts) if loop else len(pts)-1):
        for j in range(k):
            a=start+i*k;c=start+((i+1)%len(pts))*k
            fs.append((a+j,a+(j+1)%k,c+(j+1)%k,c+j))
    if not loop:
        fs.extend([tuple(start+l for l in reversed(range(k))),tuple(len(vs)-k+l for l in range(k))])
def flush(label,ma):
    o=mesh(label,vs,fs,ma);vs.clear();fs.clear();return o
vs=[];fs=[]
def interp(arr,x):
    i=0
    while i<len(arr)-2 and arr[i+1][0]<x:i+=1
    a,b=arr[i],arr[i+1]
    t=(x-a[0])/(b[0]-a[0])
    return a[1]*(1-t)+b[1]*t
def G(x):return exp(-x*x)
# Seam normals are chosen in the cross-section, away from the centre.
def sack(i,x,y,w,d,h,angle,dx,dy):
    global C
    C=D.collections.new("Load %02d | %s"%(i+1,('Wheat','Flour','Rye','Unloaded')[i]));S.collection.children.link(C)
    lying=i==3
    a=angle;X=V((cos(a),sin(a),0));Y=V((-sin(a),cos(a),0));Z=V((0,0,1))
    base=V((x,y,.761))
    if lying:Y,Z=-Z,Y;base.z=.925
    def at(x,y,z):return base+X*x+Y*y+Z*z
    n=64
    profile=[(0,.64),(.017,.79),(.065,.92),(.15,.98),(.3,1),(.48,.985),(.64,.94),(.75,.85),(.83,.69),(.91,.423),(.974,.21),(1,.165)]
    if i==2:profile=[(0,.68),(.04,.87),(.14,.977),(.34,1),(.54,.96),(.69,.85),(.77,.78),(.85,.54),(.946,.26),(1,.18)]
    if lying:profile=[(0,.55),(.042,.88),(.18,1),(.43,.97),(.58,.894),(.72,.79),(.79,.64),(.884,.36),(1,.17)]
    neck=at(dx,dy+.049 if lying else dy,h)
    def side(u,t):
        b=angle*3.1+i
        s=sin(u);c=cos(u)
        gather=G((t-.895)/.194)
        low=G((t-.102)/.133)
        collapse=G((t-.62)/.18)*(1 if i in (2,3) else .26)
        q=t+.028*sin(3*u+t*4+b)*sin(pi*t)**2
        r=interp(profile,q)
        drift=.046*sin(u*3+9*t+b)+.029*cos(4*u-4*t+b)
        drape=.032*sin(11*u+1.3*sin(7*t+u)+b)*low+.029*cos(17*u+2*t)*low
        drape+=gather*(.096*sin(10*u+sin(7*t+b)+b)+.055*cos(15*u+t*5+2*sin(3*u+b)))
        drape+=.043*collapse*sin(30*t+2.6*sin(2*u+b)+u+1.6*sin(4*u-2*t))
        drape+=.011*sin(21*u+b+sin(7*t))*sin(pi*t)
        r*=1+drape+drift
        xx=w*c*r+dx*t**2
        yy=d*s*r+dy*t**2
        zz=h*t+.0045*sin(5*u+b)*G((t-.2)/.24)*sin(pi*t)
        if lying:
            yy=min(yy,.164-.003*G((t-.6)/.3))
            yy+=.055*G((t-.76)/.238)*max(0,-s)+.049*t**5
        return at(xx,yy,zz)
    levels=[0,.017,.041,.065]+[.09+.91*j/38 for j in range(39)]
    phase=.45+i*.329
    rs=[[side(tau*j/n+phase,t) for j in range(n)] for t in levels]
    body=loft("Linen %d"%(i+1),rs,linen[i],True)
    # A hand sewn line down two opposing sides, with intermittent cross-stitches.
    for u in (phase,phase+pi):
        normal=X*cos(u)+Y*sin(u);tan=-X*sin(u)+Y*cos(u)
        pipe([side(u,t)+normal*.00075 for t in levels],.0025,6)
    flush('Piped seam',edge)
    for u in (phase,phase+pi):
        norm=X*cos(u)+Y*sin(u);tan=-X*sin(u)+Y*cos(u)
        for j in range(int(h/.016)):
            t=.044+j*.016/h
            if t>.934:break
            p=side(u,t)+norm*.0024
            pipe([p-tan*.003,p+norm*.0014+Z*.001,p+tan*.003+Z*.002],.00078,4)
    flush('Repair thread',twine)
    # Free linen above the tied neck. Lower four rings are captured under the cord.
    def cuff(u,t):
        rr=(.036+.066*t**1.25)*(.94+.184*sin(10*u+i+t)+.083*sin(16*u-t*2))
        return neck+X*(cos(u)*rr+.018*t*t)+Y*(sin(u)*rr-.011*t*t)+Z*((.135+.018*sin(3*u+i)+.009*cos(7*u))*t-.008)
    rs=[[cuff(tau*j/n+phase,t/11) for j in range(n)] for t in range(12)]
    rs[0]=[side(tau*j/n+phase,.988) for j in range(n)]
    lip=loft('Drawn mouth',rs,linen[i])
    vg=lip.vertex_groups.new(name="Neck")
    vg.add(list(range(4*n)),1,'REPLACE')
    vg.add(list(range(4*n,5*n)),.6,'REPLACE')
    md=lip.modifiers.new('Fall','CLOTH');md.settings.vertex_group_mass=vg.name
    md.settings.quality=7;md.settings.mass=.21;md.settings.bending_stiffness=.42
    md.settings.effector_weights.gravity=.56
    md.collision_settings.use_collision=False
    md.point_cache.frame_start=1;md.point_cache.frame_end=11
    # Short settle to avoid unphysical collapse onto the surrounding payload.
    for j in range(1,9):
        S.frame_set(j)
        ev=lip.evaluated_get(b.context.evaluated_depsgraph_get())
    v=[p.co.copy() for p in ev.data.vertices]
    moved=max((p-q.co).length for p,q in zip(v,lip.data.vertices))
    print('Cloth motion',i,moved,flush=True)
    assert .0001<moved<.19
    lip.modifiers.clear()
    for p,q in zip(v,lip.data.vertices):q.co=p
    lip.data.update();S.frame_set(1)
    pipe(v[-n:],.0022,5,True)
    flush('Hem',edge)
    # Dark folds at the interior of the mouth.
    loft('Lining',[[neck+(p-neck)*.96-Z*.003 for p in v[:n]], [neck+Z*.009+X*cos(tau*j/n+phase)*.008+Y*sin(tau*j/n+phase)*.008 for j in range(n)]],lining,True)
    def ring(u,r,z):return neck+X*(r*cos(u))+Y*(r*sin(u))+Z*z
    for j in range(4):
        pts=[ring(tau*k/n,.046+.0009*sin(5*tau*k/n+i),.007*j-.007) for k in range(n)]
        pipe(pts,.0041,6,True)
    u=1.1-.27*i if not lying else -1
    norm=X*cos(u)+Y*sin(u);tan=-X*sin(u)+Y*cos(u)
    knot=neck+norm*.048+Z*.003
    for j in range(2):
        pipe([knot+norm*(.003+.006*cos(tau*k/24))+tan*(.013*sin(tau*k/24))+Z*(.012*cos(tau*k/24)+j*.005) for k in range(24)],.0046,6,True)
    for j in (-1,1):
        pts=[]
        for k in range(24):
            t=k/23
            p=knot+norm*(.020*t+.028*sin(2.4*t)+.004)+tan*j*(.015+.025*sin(2.3*t))
            if not lying:
                p=side(u+j*(.14+.24*t),1-(.134+.027*j)*t/h)+norm*(.017+.007*sin(pi*t))
            else:
                p+=Z*(.06*t)+V((.018*t*j,0,-.088*t*t))
            pts.append(p)
        pts[0]=knot
        pipe(pts,.0032,6)
    flush('Hemp binding',cord)
    for o in C.objects:
        o.data.update()
        for v in o.data.vertices:
            v.co.z=max(v.co.z,.76)
        o.data.update()
        # Origin at each sack's contact point, allow group manipulation.
        pivot=V((x,y,.76))
        for v in o.data.vertices:v.co-=pivot
        o.location=pivot
    for o in C.objects:
        if o!=body:o.parent=body;o.location=(0,0,0)
    b.context.view_layer.update()
    world=[o.matrix_world@v.co for o in C.objects for v in o.data.vertices]
    print('Bound',i,[tuple(round(f(p[j] for p in world),5) for j in range(3)) for f in (min,max)],flush=True)
    assert not any(-.49<p.x<-.01 and .41<p.y<.94 for p in world)
sack(0,-.245,-.626,.213,.268,.687,-.056,-.030,.051)
sack(1, .242,-.631,.208,.269,.761,.100,.024,.064)
sack(2,-.25,.019,.217,.305,.485,.127,.067,-.022)
sack(3,.242,-.272,.213,.169,.902,.012,.033,.036)
S.frame_set(1)
print("TRIS",sum(len(p.vertices)-2 for o in S.objects for p in o.data.polygons))
b.ops.wm.save_as_mainfile(filepath=str(out/'cargo.blend'),compress=True)
if '--preview' in sys.argv:
    S.world=D.worlds.new('Studio');S.world.color=(.20,.19,.175)
    b.ops.mesh.primitive_plane_add(size=200,location=(0,0,.758))
    S.objects.get('Plane').data.materials.append(mat('Wood',(.086,.045,.02)))
    S.render.engine='CYCLES';S.cycles.samples=6;S.cycles.use_denoising=True
    S.render.resolution_x,S.render.resolution_y,S.render.resolution_percentage=1000,800,100
    def point(o,p,t):
        o.location=p;o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
    for p,f in [((3,1,4),265),((-2,-1,3),170)]:
        la=D.lights.new('Softbox','AREA');la.energy=f;la.size=1.85
        l=D.objects.new('Softbox',la);S.collection.objects.link(l);point(l,p,(0,0,.94))
    cam=D.cameras.new('Cargo view');S.camera=D.objects.new('Camera',cam);S.collection.objects.link(S.camera)
    cam.lens=55
    point(S.camera,(2.27,2.4,2.39),(0,-.085,1.08))
    S.render.filepath=str(out/'cargo.png');b.ops.render.render(write_still=True)
