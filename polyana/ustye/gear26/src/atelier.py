"""Blender 5.2. Metres, facing -Y. Stand-alone tailoring for the first five."""
import bpy, bmesh, sys, os, json, math, hashlib
import numpy as np
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree
from pathlib import Path
art=Path("C:/Polyana/Dolya/art/Gear26")
qa=Path("C:/Polyana/_work/Ustye/Gear26")
args=sys.argv[sys.argv.index('--')+1:]
far='far' in args
proof='proof' in args
out=art if 'final' in args else qa/'test'
suffix='_lod' if far else ''
for folder in ['scene','tailor','maps']:(out/folder).mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.save_version=0
def lod(a,b):return b if far else a
def lin(v):
    x=v/255.
    return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92
def colour(s):return [lin(int(s[i:i+2],16)) for i in (0,2,4)]+[1.]
def mat(n,hex,r=.64,m=0):
    a=bpy.data.materials.new(n)
    a.use_nodes=True
    p=a.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=colour(hex)
    p.inputs['Metallic'].default_value=m
    p.inputs['Roughness'].default_value=r
    a.diffuse_color=colour(hex)
    return a
def picture(m,k,data,normal=False):
    h,w=data.shape
    f=out/'maps'/(k+suffix+'.png')
    image=bpy.data.images.new(k,w,h,alpha=False)
    if normal:
        image.colorspace_settings.name='Non-Color'
        dy,dx=np.gradient(data)
        vec=np.stack([-dx,-dy,np.ones_like(dy)],axis=2)
        rgb=.5+.5*vec/np.linalg.norm(vec,axis=2,keepdims=True)
    else:
        rgb=np.clip(data[:,:,None]*m.diffuse_color[:3],0.,1.)
        rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
    image.pixels.foreach_set(np.dstack((rgb,np.ones((h,w)))).astype('f').ravel())
    image.filepath_raw=str(f);image.file_format='PNG';image.save();image.pack()
    tree=m.node_tree; p=tree.nodes.get('Principled BSDF')
    t=tree.nodes.new('ShaderNodeTexImage');t.image=image;t.location=(-570, -300 if normal else 260)
    if normal:
        nm=tree.nodes.new("ShaderNodeNormalMap");nm.location=(-270,-290)
        tree.links.new(t.outputs[0],nm.inputs['Color']);tree.links.new(nm.outputs[0],p.inputs['Normal'])
    else:
        p.inputs['Base Color'].default_value=(1,1,1,1)
        tree.links.new(t.outputs[0],p.inputs['Base Color'])
def fabric(m,mode):
    n=lod(1024,256) if mode=='quilt' else lod(512,128)
    seed=np.random.default_rng(2160)
    y,x=(np.indices((n,n))+.5)/n
    def noise(s):
        a=seed.standard_normal((s,s))
        u=x*s;v=y*s
        i=u.astype(int);j=v.astype(int);p=u-i;q=v-j
        p=p*p*(3-2*p);q=q*q*(3-2*q)
        return (a[j,i]*(1-p)+a[j,(i+1)%s]*p)*(1-q)+(a[(j+1)%s,i]*(1-p)+a[(j+1)%s,(i+1)%s]*p)*q
    a,b,c=noise(6),noise(27),noise(120)
    grain=seed.standard_normal(x.shape)
    weave=(np.sin(x*tau*210)*np.cos(y*tau*180)+.6*np.cos(y*tau*215))
    albedo=1+.088*a+.062*b+.046*c+.079*grain
    bump=.052*grain+.042*c
    if mode=='quilt':
        u=(x+.002*a+.001*b)*4;v=(y+.002*noise(4)+.0007*b)*4
        d1=np.abs((u+v+.5)%1-.5);d2=np.abs((u-v+.5)%1-.5)
        d=np.minimum(d1,d2)
        cot=np.sin(d1*pi)*np.sin(d2*pi)
        thread=(np.exp(-(d/.009)**2)*((np.cos(tau*v*13)>.03)*.9+.1))
        puff=(np.maximum(.00001,cot)**.37)
        groove=np.exp(-(d/.043)**2)
        albedo*=.64+.44*puff-.23*groove+.145*thread
        if not far:albedo+=weave*.052
        bump+=n*(.015*puff-.0020*groove+.0009*thread)+.042*weave
    if mode=='leather':
        albedo+=.073*abs(c)
        bump+=.11*c+.09*b
    if mode=='flax':
        albedo+=.04*weave
        bump+=.036*weave
    picture(m,mode,albedo)
    if not far:picture(m,mode+'_N',bump,True)
red=mat('E37.Madder','922F2B',.83)
brown=mat('Saddle','673623',.53)
flax=mat('Linen','AE956F',.88)
fabric(red,'quilt');fabric(brown,'leather');fabric(flax,'flax')
dark=mat('Cordovan','44271E',.62)
warm=mat('Worn edge','995934',.56)
brass=mat('Hammered brass','C2934B',.34,.66)
pale=mat('Buff leather','E0B986',.61)
thread=mat('Sinew','C79862',.79)
claret=mat('Seams','6D241C',.78)
lining=mat('Lining','62422D',.94)
pants=mat('Wool','534B43',.86)
fabric(pants,'wool')
sole=mat('Stacked sole','30211D',.78)
glove=mat('Glove','61412F',.71)
sets={}
group='Base'
def keep(ob):
    sets.setdefault(group,[]).append(ob)
    return ob
def mesh(name,vs,fs,m,uvs=None,smooth=True):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(vs,[],fs);geo.update()
    geo.materials.append(m)
    if uvs:
        uv=geo.uv_layers.new(name='Surface')
        uv.data.foreach_set("uv",np.asarray(uvs,dtype='f').ravel())
    if smooth:geo.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype=bool))
    o=bpy.data.objects.new(name,geo);sc.collection.objects.link(o)
    return keep(o)
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1));O=V((0,0,0))
def activate(o):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=o;o.select_set(True)
def bevel(o,b):
    if b and not far:
        md=o.modifiers.new('Hand eased','BEVEL');md.width=b;md.segments=2
        md.harden_normals=True
        activate(o);bpy.ops.object.modifier_apply(modifier=md.name)
    return o
def box(n,p,sz,m,r=.002,rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    o=bpy.context.object;o.name=n;o.dimensions=sz
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if rot is not None:o.rotation_euler=rot.to_euler()
    o.data.materials.append(m)
    return keep(bevel(o,r))
def oval(n,p,sz,m,rot=None,parts=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=lod(parts,7),ring_count=lod(max(6,parts//2),4),radius=1,location=p)
    o=bpy.context.object;o.name=n;o.scale=sz
    if rot is not None:o.rotation_euler=rot.to_euler()
    o.data.materials.append(m)
    for f in o.data.polygons:f.use_smooth=True
    return keep(o)
def rings(n,rows,mat,rep=1,vt=None,cap=False,flip=False,wrap=True):
    R=len(rows);N=len(rows[0]);fs=[];uv=[]
    for j in range(R-1):
        for i in range(N-int(not wrap)):
            k=(i+1)%N
            a,b=j*N,(j+1)*N
            ids=[a+i,a+k,b+k,b+i]
            u=i*rep/N;v=(i+1)*rep/N
            t,s=(vt[j],vt[j+1]) if vt is not None else (j/(R-1),(j+1)/(R-1))
            uv1=[(u,t),(v,t),(v,s),(u,s)]
            if flip: ids.reverse();uv1.reverse()
            fs.append(ids);uv.extend(uv1)
    if cap:
        for j in (0,R-1):
            ids=[j*N+i for i in range(N)]
            if (j==0)!=flip:ids.reverse()
            fs.append(ids);uv.extend([(.5+.5*cos(tau*i/N),.5+.5*sin(tau*i/N)) for i in ids])
    return mesh(n,[v for row in rows for v in row],fs,mat,uv)
def cord(n,points,r,m,count=7,loop=False):
    P=list(map(V,points));N=len(P);rows=[]
    if loop:P.append(P[0])
    axis=None
    for i,p in enumerate(P):
        tangent=((P[(i+1)%N] if loop else P[min(N-1,i+1)])-(P[i-1 if i else N-1] if loop else P[max(0,i-1)])).normalized()
        if axis is None:axis=tangent.orthogonal().normalized()
        axis=(axis-tangent*axis.dot(tangent)).normalized()
        y=tangent.cross(axis)
        rad=r[min(i,N-1)] if isinstance(r,list) else r
        rows.append([p+rad*(cos(tau*k/count)*axis+sin(tau*k/count)*y) for k in range(count)])
    return rings(n,rows,m,cap=not loop)
def rail(n,p,q,r,m):
    return cord(n,[p,q],r,m,8)
def interp(records,z):
    for a,b in zip(records,records[1:]):
        if z<=b[0]+1e-8:
            f=min(1,max(0,(z-a[0])/(b[0]-a[0])))
            return tuple(x+(y-x)*f for x,y in zip(a[1:],b[1:]))
    return tuple(records[-1][1:])
def signpow(a,p):return math.copysign(abs(a)**p,a)
def ellipse(x,y,rx,ry,z,t,p=1):
    return V((x+rx*signpow(sin(t),p),y-ry*signpow(cos(t),p),z))


# Lower edge up to the shoulder. The under-tunic has its own continuous surface.
chest=[(.838,.209,.154,.019),(.861,.208,.153,.019),(.905,.201,.151,.018),(.950,.187,.143,.015),
       (1.002,.177,.138,.009),(1.045,.174,.135,.004),(1.10,.176,.141,.001),
       (1.154,.181,.144,.001),(1.195,.190,.147,.002),(1.251,.204,.155,.007),
       (1.308,.213,.162,.012),(1.352,.224,.160,.016),(1.389,.231,.148,.019),
       (1.425,.222,.134,.021),(1.454,.200,.112,.022),(1.474,.167,.099,.022),
       (1.492,.119,.087,.021),(1.507,.085,.081,.019)]
def torso(z,t,offset=0):
    rx,ry,cy=interp(chest,z)
    pleat=.002*sin(8*t+z*13)+.0025*sin(17*t-5*z)*max(0,1.1-abs(z-.91)*7)
    rumple=.003*sin(98*z+7*sin(t*4)+.2*cos(t*5))*max(0,1-abs(z-1.11)*9)
    return ellipse(0,cy,rx+offset+pleat+rumple,ry+offset+pleat+rumple,z,t,.91)
def front(z):return torso(z,0).y
def hem(t):return .84+.049*max(0,1-min(t,tau-t)/.125)+.003*cos(5*t)
def coat(body=False):
    n=lod(64,20)
    zs=[z[0] for z in chest]
    if far:zs=[.838,.905,1.045,1.154,1.308,1.389,1.454,1.492,1.507]
    R=[];angle=[tau*k/n for k in range(n)]
    for z in zs:
        row=[]
        for t in angle:
            zh=z+max(0,(.949-z)/.111)*((.876 if body else hem(t))-.838)
            row.append(torso(zh,t,-.018 if body else 0))
        R.append(row)
    rings("Undertunic" if body else "E37.Shell",R,flax if body else red,4.0,[(z-.838)*2.65 for z in zs])
    if body:
        rings("Neckcloth",[[ellipse(0,.019,r,r*.94,z,t) for t in angle] for r,z in [(.073,1.498),(.074,1.519),(.069,1.524)]],flax)
        return
    if not far:
        inner=[]
        for row in R:
            inner.append([v-.006*V((sin(t),-cos(t),0)) for t,v in zip(angle,row)])
        rings("E37.Lining",inner,lining,flip=True)
        rings("E37.Binding",[inner[0],R[0]],brown)
    rings("E37.SkirtEdge",[[torso(hem(t)+d,t,.002) for t in angle] for d in (-.001,.0165)],brown,5)
    if not far:
        cord("E37.HemCord",[torso(hem(t)+.015,t,.003) for t in angle],.0016,warm,5,True)
    # Stand collar, cut back at the throat.
    w=lod(36,16)
    collar=[]
    for z,rx,ry,gap in [(1.492,.110,.086,.02),(1.506,.089,.082,.08),(1.532,.088,.079,.17),(1.543,.087,.080,.25)]:
        collar.append([ellipse(0,.018,rx,ry,z-.012*cos(tau*k/w),gap+(tau-2*gap)*k/w) for k in range(w+1)])
    rings("E37.Collar",collar,red,2,[0,.04,.12,.15],wrap=False)
    if not far:
        inner=[[v-.005*(v-V((0,.018,v.z))).normalized() for v in row] for row in collar]
        rings('E37.Collar inside',inner,lining,wrap=False,flip=True)
    cord("E37.Collar roll",[row[0] for row in collar[:-1]]+collar[-1]+[row[-1] for row in collar[:-1][::-1]],.006,pale,lod(8,4))
    strip=[[V((x,front(z)-.003,z)) for x in [-.010,.010]] for z in [.891]+[z for z in zs if .9<=z<1.50]]
    rings("E37.Placket",strip,brown,1,wrap=False)
    if not far:
        for s in [-1,1]:
            cord("E37.Piping",[V((s*.009,front(z)-.004,z)) for z in [.891]+[z for z in zs if .9<=z<1.50]],.0015,warm,5)
            for i in range(49):
                z=.90+.0118*i
                rail("E37.Thread",(s*.006,front(z)-.0048,z),(s*.006,front(z+.006)-.0048,z+.006),.00065,thread)
    for z in [1.409,1.275,1.135,.980]:
        f=front(z)
        box("E37.Tab",(0,f-.005,z),(.120,.012,.030),brown,.004)
        if not far:
            for s in [-1,1]:
                for a in [-1,1]:
                    rail("E37.Lock",(s*.035,f-.011,z+a*.010),(s*.055,f-.011,z-a*.010),.00068,thread)
                    rail("E37.Lock",(s*.033,f-.011,z+a*.011),(s*.055,f-.011,z+a*.011),.00063,thread)
        box("E37.Pin",(0,f-.012,z),(.012,.012,.043),brass,.005)
        box("E37.Toggle",(0,f-.020,z),(.046,.014,.013),brass,.006)
# Grip origin is the centre of a short vertical handle. The blade tilts outward.
def rot(d,k):return M.Rotation(math.radians(d),3,k)
hand={-1:(V((-.368,-.306,1.072)),rot(-32,'Y')@rot(22,'X')),
       1:(V((.311,-.356,1.226)),rot(19,'Z')@rot(4,'X'))}
def arm(s,under=False):
    h,m=hand[s]
    wrist=h+m@V((s*.022,.095,.001))
    elbow=V((s*.271,.006,1.13 if s<0 else 1.153))
    if 'drape' in args:
        elbow=V((s*.260,.008,1.137))
        wrist=V((s*.325,-.038,.865))
    start=V((s*.181,.013,1.39))
    u=(elbow-start).normalized();v=(wrist-elbow).normalized()
    # A circular fillet keeps the inside radius positive on either elbow.
    theta=u.angle(v);rArc=max(.083,.088/math.tan(theta*.5))
    dist=rArc*math.tan(theta*.5)
    radial=(v-u*u.dot(v)).normalized()
    centre=elbow-u*dist+rArc*radial
    points=[(V((s*.153,.014,1.455)),.033,-Z),
            (V((s*.177,.014,1.439)),.050,-Z),
            (V((s*.182,.014,1.419)),.070,-Z),
            (V((s*.189,.013,1.395)),.079,-Z),
            (start+.033*u,.083,(-Z+u).normalized()),
            (start.lerp(elbow-u*dist,.62),.077,u)]
    if far:points=[points[j] for j in (0,2,4,5)]
    for angle in np.linspace(0,theta,lod(10,4)):
        angle=float(angle)
        direction=u*cos(angle)+radial*sin(angle)
        p=centre+rArc*(u*sin(angle)-radial*cos(angle))
        radius=.066-.006*sin(pi*angle/theta)+.002*cos(6*pi*angle/theta)
        if 'drape' in args:radius=.069-.004*angle/theta+.0028*sin(5*pi*angle/theta)
        points.append((p,radius,direction))
    for t,r in [(0.23,.063),(.62,.054),(.92,.048),(1.,.049)]:
        points.append(((elbow+v*dist).lerp(wrist,t),r,v))
    n=lod(28,10);rows=[];path=[];length=0
    for i,(p,r,a) in enumerate(points):
        if i:length+=(p-points[i-1][0]).length
        path.append(length*2.6)
        b=(X-a*a.x).normalized();c=a.cross(b)
        row=[]
        for j in range(n):
            t=tau*j/n
            k=r+(.0015*sin(t*5+.9*length*6)+.0012*sin(t*3+length*25))-(.014 if under else 0)
            row.append(p+k*(b*cos(t)+c*sin(t)*1.025))
        rows.append(row)
    name=("Under." if under else "E37.")+("SwordSleeve" if s<0 else "ShieldSleeve")
    rings(name,rows,flax if under else red,1.5,path)
    if under:return
    if not far:
        inside=[]
        for (p,r,a),row in zip(points,rows):
            inside.append([p+(q-p)*(1-.005/r) for q in row])
        rings(name+".lining",inside,lining,flip=True)
        rings(name+".cuff",[rows[-1],inside[-1]],pale)
        cord(name+".seam",[a[n//4] for a in rows[4:]],.0015,claret,5)
    rings(name+".edge",[[wrist+(a-wrist)*1.035 for a in row] for row in rows[-2:]],dark)
    cord(name+".edge",rows[-1],.0048,pale,lod(7,4),True)
    return wrist


def face():
    fn=qa/'base/Tripo03/GLB/human_m_p2.glb'
    assert hashlib.sha256(fn.read_bytes()).hexdigest()=='29dcd2e27bd030e30b26d6f3957765b668f86ad1f7a2f0e48878c204f3048ee3'
    bpy.ops.import_scene.gltf(filepath=str(fn))
    o=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    matx=o.matrix_world.copy()
    o.parent=None;o.matrix_world=M.Identity(4)
    bm=bmesh.new();bm.from_mesh(o.data)
    bm.transform(M.Rotation(-pi/2,4,'Z')@M.Scale(1.75/.9995,4)@matx)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=(0,0,1.479),plane_no=(0,0,1),clear_inner=True)
    for pt in bm.verts:
        pos=pt.co
        a=min(1.,max(0.,(1.531-pos.z)/.049))
        pos.x*=1-.45*a
        pos.y=(pos.y-.017)*(1-.29*a)+.017
    if far:
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.00005)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    else:
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_area()<1e-12],context='FACES_ONLY')
    bm.to_mesh(o.data);bm.free()
    o.name="Base.Head"
    if far:
        activate(o)
        if o.data.has_custom_normals:bpy.ops.mesh.customdata_custom_splitnormals_clear()
        md=o.modifiers.new("Far","DECIMATE");md.ratio=.18
        bpy.ops.object.modifier_apply(modifier=md.name)
        for p in o.data.polygons:p.use_smooth=True
        for t in o.active_material.node_tree.nodes:
            if t.type=='TEX_IMAGE' and t.image:t.image.scale(256,256);t.image.pack()
    keep(o)
def build_top():
    global group
    group="Base";face();coat(True)
    for s in (-1,1):arm(s,True)
    group="E37";coat()
    for s in (-1,1):arm(s)
def setup():
    sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3;sc.cycles.transparent_max_bounces=4
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED';sc.render.threads=2
    sc.world=bpy.data.worlds.new("Stone")
    sc.world.color=(.31,.34,.40)
    sc.view_settings.view_transform="AgX"
    sc.view_settings.look="AgX - Medium High Contrast"
    sc.render.image_settings.file_format='PNG'
    sc.render.film_transparent=False
    def lamp(p,e,sz,col):
        l=bpy.data.lights.new("Softbox","AREA");l.energy=e;l.shape='DISK';l.size=sz;l.color=col
        ob=bpy.data.objects.new("L",l)
        sc.collection.objects.link(ob)
        ob.location=p;ob.rotation_euler=(V((0,0,1.1))-V(p)).to_track_quat('-Z','Y').to_euler()
    lamp((-2.2,-2.8,3.8),245,2.1,(1.,.845,.68))
    lamp((2.3,-1.7,2.3),131,2.4,(.72,.84,1.))
    lamp((.42,1.85,3.15),321,1.8,(1.,.815,.58))
    c=bpy.data.cameras.new("Study");o=bpy.data.objects.new("Camera",c)
    sc.collection.objects.link(o);sc.camera=o;c.type='ORTHO'
def render(n,az,el,scale,p=(0,0,1.23),w=650,h=650):
    v=rot(az,'Z')@rot(-el,'X')@V((0,-1,0))
    sc.camera.location=V(p)+v*5
    sc.camera.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.ortho_scale=scale
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(qa/(n+'.png'))
    bpy.ops.render.render(write_still=True)
def save(path):
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,check_existing=False)
if proof:
    build_top();setup()
    for item in sets['Base']+sets['E37']:item['layer']='E37' if item in sets['E37'] else 'Base'
    save(qa/'ab01'/'fit01.blend')
    for az,el in [(0,8),(70,5),(-65,8),(180,9),(0,-26),(150,35)]:
        render('ab01/after%d'%az+('_low' if el<0 else ''),az,el,1.32,(0,-.055,1.265),850,720)
    for item in sets['E37']:item.hide_render=True
    render('ab01/after_inner',0,8,1.32,(0,-.055,1.265),850,720)


# Stand-in clothes belong to the figure, not to the five-item inventory.
def boots_and_trousers():
    global group
    group="Base"
    for s in (-1,1):
        m=rot(-s*7,'Z')
        def convert(x,y,z):
            return V((s*.139,.066+s*.055,0))+m@V((x,y,z))
        def loopcloth(name,data,material,p=.92,num=lod(28,12),fold=0):
            rows=[]
            for z,cx,cy,rx,ry in data:
                row=[]
                for j in range(num):
                    t=tau*j/num
                    a=fold*(.52*sin(5*t+z*13)+.29*sin(9*t-z*8)+.53*cos(74*z+1.23*sin(4*t)))
                    pt=ellipse(cx,cy,rx+a,ry+a,z,t,p)
                    pt.z+=fold*1.14*sin(2*t+3*z)
                    row.append(convert(*pt))
                rows.append(row)
            rings(name,rows,material,1.8,[r[0]*2.7 for r in data],cap=True)
        leg=[(.307,0,.0,.064,.066),(.36,0,.007,.070,.073),(.393,0,.006,.076,.073),
            (.416,-s*.005,-.002,.087,.078),(.432,-s*.005,-.006,.078,.075),
            (.45,-s*.006,-.007,.085,.081),(.467,-s*.006,-.012,.077,.075),
            (.50,-s*.009,-.026,.080,.088),(.54,-s*.012,-.031,.076,.085),
            (.566,-s*.015,-.029,.073,.088),(.583,-s*.016,-.026,.079,.084),(.603,-s*.017,-.024,.075,.084),
            (.694,-s*.026,-.029-s*.022,.088,.101),(.786,-s*.049,-.036-s*.047,.094,.108),
            (.833,-s*.066,-.04-s*.063,.095,.105),(.875,-s*.072,-.043-s*.065,.090,.094),
            (.912,-s*.079,-.04-s*.065,.082,.084),(.97,-s*.080,-.039-s*.065,.072,.077)]
        loopcloth('Base.Breeches',leg[::2] if far else leg,pants,.93,lod(26,12),.006)
        boot=[(.020,0,-.061,.065,.146),(.041,0,-.061,.066,.148),(.062,0,-.06,.066,.146),
              (.079,0,-.054,.064,.136),(.093,0,-.036,.062,.111),(.106,0,-.023,.059,.093),
              (.128,0,-.003,.055,.073),(.145,0,.004,.060,.069),(.159,0,.006,.056,.063),
              (.174,0,.010,.057,.063),(.199,0,.013,.055,.059),(.235,0,.014,.063,.071),(.269,0,.015,.07,.077),
              (.303,0,.012,.075,.081),(.329,0,.012,.078,.082),(.367,0,.008,.077,.084),(.385,0,.007,.078,.085)]
        loopcloth('Base.Boot',boot[::2] if far else boot,brown,.815,lod(24,12),.0019)
        loopcloth('Base.Sole',[(0,0,-.06,.065,.147),(.018,0,-.06,.069,.151),(.03,0,-.06,.067,.150)],sole,.77)
        loopcloth('Base.Welt',[(.026,0,-.06,.069,.151),(.034,0,-.06,.068,.151)],warm,.77,lod(28,12))
        loopcloth('Base.Roll',[(.329,0,.01,.088,.092),(.377,0,.007,.088,.095),(.386,0,.008,.083,.09)],dark,.86,lod(24,12))
        loopcloth('Base.Topline',[(.328,0,.01,.090,.094),(.334,0,.01,.090,.094)],warm,.86,lod(24,12))
        for z,rx,ry,cy in [(.178,.062,.07,.008),(.312,.084,.091,.014)]:
            loopcloth('Base.Tie',[(z-.009,0,cy,rx,ry),(z+.009,0,cy,rx+.002,ry+.002)],dark,.835,lod(20,10))
            if not far:
                centre=convert(s*.71*rx,cy-ry*.739,z)
                om=m@rot(s*39,'Z')
                box('Base.Buckle',centre,(.034,.007,.026),brass,.003,om)
                box('Base.Strap',centre+om@V((0,-.004,0)),(.022,.005,.017),dark,.002,om)
        if not far:
            for a in [-1,1]:
                cord('Base.Boot Seam',[convert(a*r*.63,y-q*.8,z) for z,_,y,r,q in boot[5:-2]],.0021,warm)
    rings("Base.Hip",[[ellipse(0,.026,r,ry,z,tau*j/24) for j in range(24)] for z,r,ry in [(.795,.137,.089),(.843,.175,.113),(.903,.176,.117),(.954,.149,.108)]],pants,cap=True)
def gloves(s):
    global group
    group="Base"
    h,m=hand[s]
    def pt(x,y,z):return h+m@V((s*x,y,z))
    def handcord(n,arr,r=0.01,mat=glove,sections=10):
        cord(n,[pt(*c) for c in arr],r,mat,lod(sections,6))
    # Gauntlet cuff and back of the hand. The weapon shaft follows local Z.
    handcord('Base.Cuff',[(.022,.120,.001),(.022,.093,.001),(.024,.068,.001),(.026,.046,.001)],[.035,.037,.038,.039],dark,18)
    oval('Base.Palm',pt(.026,.038,0),(.026,.039,.046),glove,m,16)
    oval('Base.Back',pt(.035,.015,0),(.018,.040,.048),glove,m,16)
    if not far:
        for i in [-1,0,1]:
            handcord('Base.Glove seam',[(.045,.049,i*.021),(.052,.018,i*.021),(.051,-.005,i*.020)],.0014,warm)
    # Bent fingers, small taper and diminishing length towards the little finger.
    for i in range(4):
        z=.0345-i*.0227
        r=.0125-i*.0005
        row=[(.037,.013,z),(.033,-.007,z+.001),(.024,-.020,z+.001),(.005,-.029,z),(-.012,-.025,z),(-.023,-.015,z-.002),(-.025,.001-.002*i,z-.002)]
        if far:row=row[::2]
        handcord('Base.Finger',row,[r*1.04]*(len(row)-2)+[r*.93,r*.72],glove)
        if not far:oval('Base.Tip',pt(*row[-1]),(r*.74,r*.8,r*.8),glove,m,8)
    handcord('Base.Thumb',[(.016,.052,.010),(.001,.043,.025),(-.020,.030,.037),(-.033,.013,.038),(-.039,-.005,.028),(-.036,-.018,.020)],[.022,.020,.017,.016,.015,.012],brown)
    if not far:oval('Base.Thumbtip',pt(-.036,-.018,.020),(.012,.012,.013),brown,m)


# Shoulder harness belongs to the pack, pouch stays on a separate belt.
bag_m=rot(135,'Z')
bag_p=V((-.137,-.110,.999))
pack_p=V((0,.169,1.289))
pack_m=rot(-2,'X')
def belt():
    global group
    group="Base"
    N=lod(80,56)
    def row(z,depth):
        res=[]
        for i in range(N):
            t=tau*i/N
            p=ellipse(0,.004,.184,.146,z,t,.88)
            n=V((sin(t),-cos(t),0))
            b=bag_m.transposed()@(p-bag_p)
            if b.y>-.072 and abs(b.x)<.114:
                a=min(1.,(.114-abs(b.x))/.034)
                b.y+=a*(.009-b.y);p=bag_p+bag_m@b
                n=n.lerp(bag_m@Y,a)
            if min(t,tau-t)<.25:p.y-=.005
            res.append(p+n*depth)
        return res
    z=bag_p.z+.034
    rings("Base.Belt",[row(z+h,d) for h,d in [(-.02,-.002),(-.02,.002),(.02,.002),(.02,-.002),(-.02,-.002)]],dark,5)
    # Folded wool sash under the belt, also present over the unarmoured tunic.
    rings("Base.Sash",[[torso(z+h,tau*i/N,d) for i in range(N)] for h,d in
        [(-.034,-.021),(-.022,-.007),(-.017,.006),(.017,.006),(.022,-.007),(.034,-.021)]],dark,4)
    if not far:
        for i in [-1,1]:
            cord("Base.Welt",row(z+i*.016,.0024),.00085,warm,5,True)
    p=V((.031,-.155,z))
    for j in [-1,1]:
        box('Base.Buckle',p+X*j*.030,(.007,.010,.052),brass,.003)
        box('Base.Buckle',p+Z*j*.024,(.061,.010,.007),brass,.003)
    box('Base.Pin',p-Y*.005,(.059,.008,.006),brass)
    if not far:
        for dx in [-.025,-.045,-.065]:
            oval('Base.Hole',(dx,-.150,z),(.0024,.0016,.0024),sole)
def smooth_route(controls,steps):
    seq=[V(p) for p in controls];seq=[seq[0]]+seq+[seq[-1]]
    res=[]
    for a,b,c,d in zip(seq,seq[1:],seq[2:],seq[3:]):
        for i in range(steps):
            t=i/steps;res.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-3*c+d-a))))
    return res+[seq[-2]]
def harness():
    global group
    group="Harness"
    shell=bpy.data.objects['E37.Shell'].data
    wrap=BVHTree.FromPolygons([v.co for v in shell.vertices],[p.vertices[:] for p in shell.polygons])
    def fitted(point):
        x,n,_,d=wrap.find_nearest(point)
        if d<.032 and point.z<1.515:
            return point+n*max(0,lod(.0088,.009)-(point-x).dot(n))
        return point
    for s in (-1,1):
        start=pack_p+pack_m@V((s*.084,.003,.136))
        end=pack_p+pack_m@V((s*.116,.003,-.125))
        path=smooth_route([start,(s*.084,.123,1.467),(s*.098,.082,1.497),(s*.115,.021,1.502),(s*.119,-.042,1.484),
              (s*.123,-.092,1.444),(s*.123,-.116,1.389),(s*.12,-.132,1.323),(s*.116,-.135,1.26),
              (s*.129,-.115,1.193),(s*.163,-.079,1.154),(s*.183,.000,1.131),
              (s*.165,.092,1.126),(s*.125,.158,1.147),end],lod(4,2))
        rows=[];edges=[];lens=[0.]
        for i,p in enumerate(path):
            d=(path[min(len(path)-1,i+1)]-path[max(0,i-1)]).normalized()
            a=min(1,max(0,(i/(len(path)-1)-.495)*3))
            broad=X.lerp(Z*s,a).normalized()
            b=(broad-d*broad.dot(d)).normalized();nor=d.cross(b).normalized()
            if i>=1:lens.append(lens[-1]+(p-path[i-1]).length)
            w=.022-.004*a
            left,right=fitted(p-w*b),fitted(p+w*b)
            path[i]=(left+right)*.5
            nor=d.cross(right-left).normalized()
            rows.append([left-nor*.0035,right-nor*.0035,right+nor*.0035,left+nor*.0035])
            edges.append([left.lerp(right,f)+nor*.0038 for f in (.08,.92)])
        rings("E21.Harness",rows,brown,1,[d*2.35 for d in lens],cap=True)
        if not far:
            for j in (0,1):
                cord("E21.Burnished",[e[j] for e in edges],.0011,warm,5)
        p=path[lod(29,14)]
        rm=rot(s*20,'Z')@rot(-6,'X')
        for k in (-1,1):
            box('E21.Gate',p+rm@V((k*.025,-.006,0)),(.005,.007,.041),brass,.002,rm)
            box('E21.Gate',p+rm@V((0,-.006,k*.019)),(.054,.007,.005),brass,.002,rm)
        box('E21.Gate',p+rm@V((0,-.009,0)),(.006,.006,.038),brass,.002,rm)


def get_asset(key,path,m,loc):
    global group
    group=key
    old=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)
    new=list(set(sc.objects)-old)
    mats=[(o,M.Translation(loc)@m.to_4x4()@o.matrix_world) for o in new if o.type=='MESH']
    for o,t in mats:
        o.parent=None;o.matrix_world=t;o.name=key+'.'+o.name;keep(o)
    for o in new:
        if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
def export(path,keys):
    bpy.ops.object.select_all(action="DESELECT")
    for k in keys:
        for obj in sets[k]:obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",export_animations=False,
        export_yup=True,export_extras=True,export_tangents=not far,use_selection=True,
        export_image_format="AUTO",export_materials="EXPORT",export_cameras=False,export_lights=False)
def simplify_materials(o):
    # One vertex-colour batch for small accents, keeping the portrait and patterned red.
    mesh=o.data
    colours=mesh.color_attributes.new(name='Worn',type='BYTE_COLOR',domain='CORNER')
    pigment=mat('Field.'+o.name,'FFFFFF',.68)
    tree=pigment.node_tree
    node=tree.nodes.new('ShaderNodeVertexColor');node.layer_name='Worn'
    tree.links.new(node.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    idx=len(mesh.materials)
    mesh.materials.append(pigment)
    flat=set([dark,brown,brass,lining,thread,warm,claret,pants,glove,sole,flax,pale])
    for f in mesh.polygons:
        material=mesh.materials[f.material_index]
        c=(1.,1.,1.,1.)
        if material in flat:
            c=material.diffuse_color[:]
            f.material_index=idx
        for i in f.loop_indices:colours.data[i].color=c
    bpy.ops.object.material_slot_remove_unused()
def consolidate():
    for k,objs in sets.items():
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objs:obj.select_set(True)
        o=objs[0]
        bpy.context.view_layer.objects.active=o
        if len(objs)>1:bpy.ops.object.join()
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        o.name=k;o.data.name=k+'.mesh';o['layer']=k
        if k in ('Base','E37','Harness'):
            if far:simplify_materials(o)
            md=o.modifiers.new('Triangulation','TRIANGULATE')
            md.keep_custom_normals=True
            bpy.ops.object.modifier_apply(modifier=md.name)
            zero={f.index for f in o.data.polygons if f.area<1e-12}
            if zero:
                assert k=='Base'
                bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm,geom=[bm.faces[i] for i in zero],context='FACES_ONLY')
                bm.to_mesh(o.data);bm.free()
            assert all(p.area>=1e-12 for p in o.data.polygons)
        o.data.calc_loop_triangles()
        print('TRIS',k,len(o.data.loop_triangles),'MAT',len(o.data.materials))
        sets[k]=[o]
def together():
    global group
    build_top();boots_and_trousers();gloves(1);gloves(-1);belt()
    harness()
    parts=[('E02','arms',hand[-1]),('E11','arms',hand[1]),('E21','leather',(pack_p,pack_m)),('EQ34','leather',(bag_p,bag_m))]
    for k,sub,(loc,rotm) in parts:
        name=k+suffix+'.glb';p=art/sub/name
        assert p.is_file(),p
        get_asset(k,p,rotm,loc)
    consolidate()
    setup()
    if 'preview' in args or 'quick' in args:
        render('fitting'+suffix,9,8,2.04,(-.105,-.076,.923),880,980)
    if 'preview' in args:
        render('equipment'+suffix,-50,18,1.52,(-.05,-.055,1.16),950,870)
        render('side'+suffix,103,7,2.02,(0,-.080,.922),720,900)
        render('behind'+suffix,-157,14,2.08,(-.10,-.055,.928),880,980)
    if 'save' in args:
        export(out/'tailor'/('E37'+suffix+'.glb'),['E37'])
        export(out/'scene'/('team'+suffix+'.glb'),list(sets))
        save(out/'scene'/('kit'+suffix+'.blend'))
if 'full' in args:together()
if 'drape' in args:
    group='E37';coat();arm(-1);arm(1)
    consolidate();setup()
    export(out/'tailor'/('E37_display'+suffix+'.glb'),['E37'])
    if 'preview' in args:
        render('jacket'+suffix,8,7,.90,(0,0,1.185),820,820)
