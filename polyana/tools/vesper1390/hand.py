"""Hand-finished geometry pass for the Patina scene. Coordinates in metres."""
import bpy as b, bmesh, sys, random
from math import sin,cos,pi,tau,atan2,exp,ceil,hypot,isfinite
from mathutils import Vector
from pathlib import Path
D,S=b.data,b.context.scene
out=Path(D.filepath).parent/'Hand'
out.mkdir(exist_ok=True)
final=sys.argv[-1]=='final'
b.context.preferences.filepaths.save_version=0
def bell(v): return exp(-v*v)
def clamp(v): return max(0,min(1,v))
def rebuild(o,v,f):
    me=o.data
    me.clear_geometry()
    me.from_pydata(v,[],f)
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for face in bm.faces: face.smooth=len(face.verts)==4
    bm.to_mesh(me);bm.free();me.update()
def timber(o,name):
    # The eight original corners of each board define its envelope.
    verts=[];faces=[]
    axes={'Post':2,'Sledge':1,'Foot':1,'Cap':0}
    axis=axes.get(name,0)
    a,c=(axis+1)%3,(axis+2)%3
    points=[p.co.copy() for p in o.data.vertices]
    rng=random.Random(name)
    for k in range(0,len(points),8):
        chunk=points[k:k+8]
        lo=[min(p[i] for p in chunk) for i in range(3)]
        hi=[max(p[i] for p in chunk) for i in range(3)]
        length=hi[axis]-lo[axis]
        n=max(14,ceil(length/.004))
        rad=min(.0065,.23*(hi[a]-lo[a]),.23*(hi[c]-lo[c]))
        offset=len(verts)
        phase=rng.random()*tau
        marks=[[(rng.uniform(.04,.96),rng.uniform(.004,.016),rng.uniform(.0015,.005)) for j in range(1+int(length*3))] for i in range(4)]
        for i in range(n+1):
            t=i/n;d=length*t
            for j,(sa,sc) in enumerate([(-1,-1),(1,-1),(1,1),(-1,1)]):
                p=phase+j*1.41
                chip=sum(depth*bell((d-length*pos)/size) for pos,size,depth in marks[j])
                radius=rad*(.87+.22*sin(29*d+p)+.08*cos(114*d+p)+.05*sin(275*d+p)) + chip
                for l in range(5):
                    ang=(4-l if j%2 else l)*pi/8
                    v=[0.,0.,0.]
                    v[axis]=lo[axis]+d
                    for ax,s,q in [(a,sa,cos(ang)),(c,sc,sin(ang))]:
                        distort=(.00096*sin(17*d+p)+.00042*sin(50*d+p)+.00019*cos(123*d+j)+.45*chip)
                        if name=='Sledge' and ax==2 and s<0:distort=0
                        v[ax]=(hi[ax] if s>0 else lo[ax])-s*(radius*(1-q)+distort)
                    verts.append(v)
        for i in range(n):
            for j in range(20):
                m=offset+20*i
                l=m+(j+1)%20
                faces.append((m+j,l,l+20,m+j+20))
        faces.extend([tuple(range(offset,offset+20)),tuple(range(offset+20*n,offset+20*n+20))])
    o.modifiers.clear()
    rebuild(o,verts,faces)
    be=o.modifiers.new('Worn ends','BEVEL');be.width=.0018;be.segments=3;be.angle_limit=.85
    be.harden_normals=True
def cloth(x,y,z):
    a=atan2(x,-y)
    # Oblique folds pulled towards the low girdle, easing out at the chest.
    u=z-1.071-.036*sin(2*a+.37)-.013*sin(5*a+1.3)
    r=(.0037*sin(79*u)+.0015*cos(134*u+.85))*bell(u/.095)
    r+=.0032*sin(12*a+9*z+sin(a*5))*bell((z-1.225)/.15)
    r+=.0048*sin(13*a+5*z+.7)*clamp((.935-z)/.1)
    r*=1-.94*bell((z-.96-.017*sin(a))/.048)
    h=clamp((.94-z)/.116)
    return x+r*sin(a),y-r*cos(a),z+h*(.007*sin(3*a+.65)+.003*cos(7*a+.3))+.004*sin(2*a+8*z)*bell((z-1.2)/.14)
def shield(x,y,z):
    u=(x+.318)/.301
    t=(z-.344)/.757
    border=clamp((abs(u)-.77)*5)
    dent=bell((t-.805)/.021)*border if u<0 else bell((t-.691)/.018)*border
    sag=.003*sin(4*u+.48)+.0014*cos(9*u+.34)
    return (x+.0029*sin(5*t+.81)+.00085*sin(24*t+u)-u*.004*dent,
            y+.0047*sin(4*u+2*t)*sin(4*t+.3)+.0012*sin(17*u+6*t)+.0028*dent,
            z+sag*t*t+.004*u-.003*bell((u+.58)/.038)*t**8)
def bag(x,y,z):
    a=atan2((x+.687)/.109,-(y+.159)/.065)
    r=(.0052*sin(9*a+z*13)+.0025*cos(17*a-10*z))*bell((z-.765)/.066)
    h=clamp((.86-z)/.09)
    return (x+h*(.005*sin(z*31)+r*sin(a)),y+h*(-r*cos(a)+.0025*sin(z*75+3*a)),
            z+h*(.007*sin(a+.35)+.003*cos(3*a+.7)+.002*sin(6*a+z*9)))
def frame(x,y,z):
    return x+.00175*sin(z*19+x*7)+.00065*cos(68*z+7*x), y+.0012*cos(28*x+13*z), z+.0019*sin(25*x+z*3)+.00064*cos(103*x+z*6)
def metal(x,y,z):
    return x+.0015*sin(26*z+3*y),y+.0016*cos(24*x+17*z),z+.0016*sin(28*x+11*y)+.00072*cos(y*60+17*z)
def bend(o,fn):
    mw=o.matrix_world.copy();inv=mw.inverted()
    for v in o.data.vertices:v.co=inv@Vector(fn(*(mw@v.co)))
def seams(o):
    # Reorient alternating rings of the older decorative tubular meshes.
    name=o.name.split(' | ')[-1].split('.')[0]
    rows={'Rolled edge':64,'Tailored seams':91,'Hem braid':288,'Turned border':64,'Flute':64}.get(name)
    if not rows:return
    vs=o.data.vertices
    if len(vs)%(rows*8):return
    for start in range(0,len(vs),rows*8):
        for j in range(1,rows,2):
            k=start+j*8
            pts=[vs[k+i].co.copy() for i in range(8)]
            if (pts[0]-vs[k-8].co).length>(pts[4]-vs[k-8].co).length:
                for i in range(8):vs[k+i].co=pts[(i+4)%8]
def stitches(o):
    curve=D.curves.new('Flax','CURVE');curve.dimensions='3D';curve.bevel_depth=.00082;curve.bevel_resolution=2
    for i in range(33):
        sp=curve.splines.new('POLY');sp.points.add(2)
        for j,pt in enumerate(sp.points):
            u=-.95+1.9*(i+.33*j)/33;v=.101+.009*sin(18*u)
            pt.co=(-.687+u*(.074+.020*v),-.232+.026*u*u+.024*v*v-.00045*(j==1),.704+.105*v+.032*u*u*(1-v),1)
    ob=D.objects.new('06 Purse | Flax stitches',curve);o.users_collection[0].objects.link(ob)
    ob.parent=o.parent;ob.location=o.location;curve.materials.append(D.materials['Ochre'])
    for sp in curve.splines:
        for pt in sp.points:pt.co=(*bag(*pt.co[:3]),1)
for o in list(S.objects):
    if o.type!='MESH' or ' | ' not in o.name: continue
    g,n=o.name.split(' | ',1)
    if g=='01 Frame':
        if n in ('Sledge','Post','Rails','Foot','Cap','Moulding','Capping'):timber(o,n)
        else:
            for v in o.data.vertices:v.co=frame(*v.co)
    elif g=='02 Vesper shield':
        for v in o.data.vertices:v.co=shield(*v.co)
    elif g=='06 Purse':
        if n=='Flap': stitches(o)
        if n=='Bag':
            md=o.modifiers.new('Soft leather','SUBSURF');md.levels=2;md.render_levels=2
        if n.startswith('Nail heads') and len(o.data.vertices)==480:
            for i,v in enumerate(o.data.vertices):
                u=(i//96-2)*.024/.093
                v.co.y+=-.008+.026*u*u
        for v in o.data.vertices:v.co=bag(*v.co)
    elif g=='Jupon':
        seams(o);bend(o,cloth)
    elif g.startswith(('Shoulder.','Elbow.','Knee.','Shin.','Forearm.','Upper arm.')) and 'Links' not in n:
        seams(o);bend(o,metal)
    else:continue
    o.data.update()
    assert all(isfinite(q) for v in o.data.vertices for q in v.co)
ca=D.cameras.new('Leather');ca.lens=87
ob=D.objects.new('Leather',ca);D.collections['Studio'].objects.link(ob)
ob.location=(.175,-1.045,.95)
ob.rotation_euler=(Vector((.673,-.10,.792))-ob.location).to_track_quat('-Z','Y').to_euler()
prefs=b.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
if not any(d.use for d in prefs.devices):S.cycles.device='CPU'
S.cycles.samples=36 if final else 7
if final:b.ops.wm.save_as_mainfile(filepath=str(out/'Vesper_Hall_Hand.blend'),compress=True)
for name,w,h in [('Leather',1450,1450),('Timber',1700,1300),('Detail',1800,1280),('Display',2160,1620),('Hall',2400,1800)]:
    S.camera=D.objects[name]
    if name=='Display':S.camera.data.shift_x=-.078
    for obj in S.objects:
        if obj.type=='MESH' and obj.name!='Sweep' and obj.name not in D.collections['Vesper | Display'].all_objects:
            obj.hide_render=name!='Hall'
    S.render.resolution_x,S.render.resolution_y=w,h
    S.render.resolution_percentage=100 if final else 46
    S.render.filepath=str(out/(name+('' if final else '-proof')+'.png'))
    b.ops.render.render(write_still=True)
