"""Shared metre-scale kit builder for Shift I. Blender +Z up, front -Y."""
import bpy,bmesh,sys,random,json,math,hashlib,time
from pathlib import Path
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from math import sin,cos,pi,tau,sqrt
ROOT=Path(__file__).resolve().parent
X,Y,Z=[V(v) for v in [(1,0,0),(0,1,0),(0,0,1)]]
I=M.Identity(3)
def rot(a,axis='X'):return M.Rotation(math.radians(a),3,axis)
def align(x):return X.rotation_difference(V(x).normalized()).to_matrix()
def srgb(code):
    return tuple(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in [i/255 for i in bytes.fromhex(code)])
solid={'Flax':('b19163',.82,0),'Twine':('8a6945',.84,0),'Hide':('77412a',.67,0),'Char':('382b23',.78,0),'Wear':('d1aa75',.61,0),'Brass':('d7a24f',.36,.74),'Rivet':('9a9384',.39,.76),'Soot':('27282a',.71,.42),'Indigo':('315659',.83,0),'Clay':('994c36',.79,0),'Bone':('e6d3aa',.74,0),'Moss':('544932',.78,0),'Slate':('51514c',.85,0)}
def init(tiles):
    global mats,texture_path
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    mats={};texture_path=Path(tiles)
    random.seed(260126)
def material(key):
    if key in mats:return mats[key]
    m=mats[key]=bpy.data.materials.new('Camp '+key);m.use_nodes=True;m.use_backface_culling=True
    nodes=m.node_tree.nodes;links=m.node_tree.links
    bs=nodes.get('Principled BSDF')
    if key in solid:
        rgb,rough,metal=solid[key]
        bs.inputs['Base Color'].default_value=(*srgb(rgb),1)
        bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    else:
        def tile(suffix,yy):
            n=nodes.new('ShaderNodeTexImage');n.location=(-770,yy)
            n.image=bpy.data.images.load(str(texture_path/f'{key}_{suffix}.png'),check_existing=True)
            n.image.colorspace_settings.name='sRGB' if suffix=='Color' else 'Non-Color'
            n.image.pack()
            return n.outputs['Color']
        links.new(tile('Color',300),bs.inputs['Base Color'])
        norm=nodes.new('ShaderNodeNormalMap');norm.location=(-384,-530)
        links.new(tile('Normal',-490),norm.inputs['Color']);links.new(norm.outputs['Normal'],bs.inputs['Normal'])
        split=nodes.new('ShaderNodeSeparateColor');split.location=(-355,-70)
        links.new(tile('ORM',-96),split.inputs['Color']);links.new(split.outputs['Green'],bs.inputs['Roughness'])
        if key in ('Iron','Copper'):links.new(split.outputs['Blue'],bs.inputs['Metallic'])
        else:bs.inputs['Metallic'].default_value=0.
    return m
class Part:
    def __init__(self,name,pivot=(0,0,0)):
        self.name=name;self.origin=V(pivot)
        self.v=[];self.f=[];self.uv=[];self.keys=[]
    def add(self,vs,fs,key,uvs=None,face_keys=None):
        base=len(self.v)
        vs=[V(v)-self.origin for v in vs]
        self.v.extend(vs)
        for i,face in enumerate(fs):
            self.f.append(tuple(base+j for j in face))
            self.keys.append(face_keys[i] if face_keys else key)
            if uvs:self.uv.append(uvs[i])
            else:
                p,q,r=[vs[j] for j in face[:3]]
                n=(q-p).cross(r-p)
                axis=max(range(3),key=lambda j:abs(n[j]))
                self.uv.append([(vs[j][(axis+1)%3]*2,vs[j][(axis+2)%3]*2) for j in face])
    def box(self,key,center,size,bev=.004,rotation=I,grain=None):
        c=V(center);h=V(size)*.5
        assert min(h)>0
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=2)
        for v in bm.verts:v.co=V(tuple(v.co[i]*h[i] for i in range(3)))
        if bev:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bev,min(h)*.73),segments=1,affect='EDGES',profile=.5)
        bm.verts.ensure_lookup_table();bm.verts.index_update();bm.normal_update()
        vs=[v.co.copy() for v in bm.verts]
        fs=[];uvs=[];keys=[]
        k=grain if grain is not None else max(range(3),key=lambda j:size[j])
        du,dv=random.random(),random.random()
        for f in bm.faces:
            ids=[v.index for v in f.verts]
            fs.append(ids)
            axis=max(range(3),key=lambda j:abs(f.normal[j]))
            main=k if axis!=k else (k+1)%3
            cross=3-main-axis
            isend=axis==k and key=='Oak' and abs(f.normal[axis])>.965
            keys.append('End' if isend else key)
            scale=.345 if isend else (1.45 if key=='Oak' else .51 if key in ('Iron','Copper') else .245)
            uvs.append([(vs[j][main]/scale+du,vs[j][cross]/scale+dv) for j in ids])
        bm.free()
        self.add([c+rotation@p for p in vs],fs,key,uvs,keys)
    def beam(self,key,a,b,w,h,bev=.004,up=Z):
        a,b=V(a),V(b);x=(b-a).normalized()
        if abs(x.dot(up))>.97:up=Y
        y=up.cross(x).normalized();z=x.cross(y)
        self.box(key,(a+b)*.5,((b-a).length,w,h),bev,M([x,y,z]).transposed(),0)
    def path(self,key,coords,r,n=7,loop=False):
        pts=[V(p) for p in coords]
        counts=len(pts)
        rr=[r]*counts if isinstance(r,(float,int)) else list(r)
        vs=[];fs=[];uvs=[];axis=None;s=0
        for i,p in enumerate(pts):
            prev=pts[(i-1)%counts] if i or loop else pts[0]
            nxt=pts[(i+1)%counts] if i+1<counts or loop else pts[-1]
            t=(nxt-prev).normalized()
            if axis is None:axis=t.cross(X if abs(t.x)<.8 else Y).normalized()
            else:axis=(axis-t*t.dot(axis)).normalized()
            if axis.length<.6:axis=t.cross(X if abs(t.x)<.8 else Y).normalized()
            right=t.cross(axis).normalized()
            for j in range(n):
                theta=tau*j/n
                vs.append(p+rr[i]*(cos(theta)*axis+sin(theta)*right))
            if i+1<counts or loop:
                ds=(nxt-p).length
                for j in range(n):
                    a=i*n+j;b=i*n+(j+1)%n;c=((i+1)%counts)*n+(j+1)%n;d=((i+1)%counts)*n+j
                    fs.append((a,b,c,d))
                    uvs.append([(s/.4,j/n), (s/.4,(j+1)/n),((s+ds)/.4,(j+1)/n),((s+ds)/.4,j/n)])
                s+=ds
        if not loop:
            for i,ids in [(0,list(range(n))[::-1]),(counts-1,list(range((counts-1)*n,counts*n)))]:
                fs.append(ids);uvs.append([(.5+.3*cos(tau*j/n),.5+.3*sin(tau*j/n)) for j in ids])
        self.add(vs,fs,key,uvs)
    def rod(self,key,a,b,r,n=8):self.path(key,[a,b],r,n)
    def rivet(self,p,axis=-Y,r=.012,key='Rivet'):
        p=V(p)
        self.path(key,[p-axis*r*.12,p+axis*r*.21,p+axis*r*.49],[r,r*.94,r*.59],7)
    def ring(self,key,p,axis,h,w,r,n=16,sides=6):
        a=axis.normalized()
        b=Z if abs(a.z)<.87 else X
        b=(b-a*a.dot(b)).normalized();c=a.cross(b).normalized()
        self.path(key,[V(p)+b*h*cos(tau*i/n)+c*w*sin(tau*i/n) for i in range(n)],r,sides,True)
    def object(self):
        mesh=bpy.data.meshes.new(self.name+'Mesh')
        mesh.from_pydata(self.v,[],self.f)
        assert not mesh.validate(),self.name
        mesh.update()
        uv=mesh.uv_layers.new(name='Surface')
        mats=list(dict.fromkeys(self.keys))
        for key in mats:mesh.materials.append(material(key))
        for i,p in enumerate(mesh.polygons):
            p.material_index=mats.index(self.keys[i])
            for j,point in zip(p.loop_indices,self.uv[i],strict=True):uv.data[j].uv=point
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert not any(not e.is_manifold for e in bm.edges),self.name
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],ngon_method='BEAUTY')
        bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
        ob=bpy.data.objects.new(self.name,mesh);bpy.context.scene.collection.objects.link(ob)
        ob.location=self.origin
        return ob
def write(name,parts,d):
    d=Path(d)
    d.mkdir(exist_ok=False,parents=True)
    s=bpy.context.scene
    obs=[p.object() for p in parts]
    if name=='C04':
        line=next(o for o in obs if o.name=='C04_Line')
        line.shape_key_add(name='Basis')
        slack=line.shape_key_add(name='Slack')
        for q in slack.data:
            u=min(1.,abs(q.co.x)/1.07)
            q.co.z-=.614*(1-u*u)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@V(v) for o in obs for v in o.bound_box]
    bounds=[[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]
    result=dict(blender=bpy.app.version_string,bounds=bounds,size=[hi-lo for lo,hi in bounds],triangles=sum(len(o.data.loop_triangles) for o in obs),nodes={o.name:dict(triangles=len(o.data.loop_triangles),pivot=list(o.location),dimensions=list(o.dimensions)) for o in obs})
    assert abs(bounds[2][0])<.001,bounds
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(d/(name+'.blend')),compress=True)
    bpy.ops.export_scene.gltf(filepath=str(d/(name+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_tangents=True,export_materials='EXPORT',export_extras=True)
    with (d/'build.json').open('x') as out:json.dump(result,out,indent=2)
    print('BUILT',name,result)
