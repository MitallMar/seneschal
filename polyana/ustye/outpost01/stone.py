"""Sculta construction kit. Dimensions are metres; +Y is the rear, +Z up."""
from pathlib import Path
import math, json, random, struct, subprocess, sys
from math import cos,sin,pi,atan2,hypot,degrees,tau
import numpy as np
from scipy.spatial.transform import Rotation
R=Path(sys.argv[1])
W=Path(sys.argv[2])
sys.path.insert(0,str(W/'deps'))
bank=R/'Source'/'Bonded'
cli='C:/Polyana/Tools/Sculta/0.5.1/sculta.exe'
seed=260128
rand=random.Random(seed)
u=rand.uniform
pick=rand.choice
def clamp(t,a=0,b=1):return min(b,max(a,t))
def v(*p):return '('+','.join(f'{x:.6f}' for x in p)+')'
def poly(pts):return '['+','.join(v(*p) for p in pts)+']'
def loft(sections):return 'loft(['+','.join('('+f'{h:.6f},'+poly(points)+')' for h,points in sections)+'])'
def rz(a):return np.array(((cos(a),-sin(a),0),(sin(a),cos(a),0),(0,0,1.)))
def rot(x,y,z):return Rotation.from_euler('xyz',[x,y,z],degrees=True).as_matrix()
def place(x,y,a,dx,dy=0):return x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a)
def glb(path):
    b=path.read_bytes()
    size=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+size])
    def read(i):
        d=doc['accessors'][i];w=doc['bufferViews'][d['bufferView']]
        cols={'VEC3':3,'SCALAR':1,'VEC4':4,'VEC2':2}[d['type']]
        typ={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[d['componentType']]
        assert 'byteStride' not in w or w['byteStride']==np.dtype(typ).itemsize*cols
        return np.frombuffer(b,dtype=typ,count=d['count']*cols,offset=28+size+w.get('byteOffset',0)+d.get('byteOffset',0)).reshape(-1,cols)
    for n in doc['nodes']:
        if 'mesh' not in n:continue
        assert 'matrix' not in n
        mat=Rotation.from_quat(n.get('rotation',(0,0,0,1))).as_matrix()@np.diag(n.get('scale',(1,1,1)))
        for p in doc['meshes'][n['mesh']]['primitives']:
            a=read(p['attributes']['POSITION'])@mat.T+np.array(n.get('translation',[0,0,0]))
            a=a[:,[0,2,1]]*(1,-1,1)
            f=read(p['indices']).reshape(-1,3)
            yield n,a,f
def weld(a,f):
    verts,rev=np.unique(a.round(6),axis=0,return_inverse=True)
    return verts,rev.ravel()[f]
def simple(a,f):
    d=np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]])
    return f[(d*d).sum(axis=1)>1.e-19]
class Site:
    def __init__(self):
        self.by={};self.group='unset';self.blocks=[];self.generated=0
        self.fallen=[]
    def layer(self,g):self.group=g
    def add(self,k,a,f,t=1,group=None):
        a=np.asarray(a,dtype='f');f=np.asarray(f,dtype='i')
        if a.size and f.size:
            self.by.setdefault((group or self.group,k),[]).append((a,f,t))
    def part(self,k,expr,at,r=(0,0,0),t=1):
        if any(r):expr+=' | rot'+v(*r)
        if any(at):expr+=' | move'+v(*at)
        self.blocks.append((self.group,k,t,expr+' | flat()'))
    def box(self,k,x,y,z,w,d,h,b=.01,r=(0,0,0),t=1):
        assert min(w,d,h)>.003,(w,d,h)
        expr='box'+v(w,d,h)
        if b:expr+=f' | bevel(all,{min(b,.25*min(w,d,h)):.6f},1)'
        self.part(k,expr,(x,y,z),r,t)
    def brick(self,k,x,y,z,w,d,h,a=0,dmg=1,t=None,lean=(0,0)):
        # Each stone has its own worn ends and differently clipped corners.
        assert min(w,d,h)>.035,(w,d,h,k)
        w*=.5;d*=.5
        b=min(w*.21,d*.22,h*.19,u(.012,.036)*dmg)
        cut=[min(u(.012,.046)*dmg*(u(1.8,4.2) if rand.random()<.14 else 1),.54*min(w,d)) for i in range(4)]
        secs=[]
        for j,(zz,inset) in enumerate([(-h/2,b*.93),(-h/2+b,0),(h/2-b,0),(h/2,b)]):
            dx,dy=w-inset,d-inset
            e,f,g,l=[max(.004,min(.65*min(dx,dy),c*u(.58,1.47))) for c in cut]
            p=[(-dx+e,-dy),(dx-f,-dy),(dx,-dy+f),(dx,dy-g),(dx-g,dy),(-dx+l,dy),(-dx,dy-l),(-dx,-dy+e)]
            secs.append((zz,p))
        self.part(k,loft(secs),(x,y,z),(lean[0],lean[1],degrees(a)),u(.74,1.17) if t==None else t)
    def slice(self,k,x,y,z,a,poly2,d,t=1,b=.012):
        # A masonry prism in the local XZ plane, counter-clockwise.
        xx,yy=map(np.array,zip(*poly2))
        area=np.sum(xx*np.roll(yy,-1)-yy*np.roll(xx,-1))
        assert abs(area)>1e-5,poly2
        if area<0:poly2=poly2[::-1]
        if b:
            mid=np.mean(poly2,axis=0)
            arr=mid+(np.array(poly2)-mid)*(1.-np.minimum(.18,2*b/np.maximum(np.ptp(poly2,axis=0),.035)))
            sec=[(-d/2,arr),(-d/2+b,poly2),(d/2-b,poly2),(d/2,arr)]
        else:sec=[(-d/2,poly2),(d/2,poly2)]
        self.part(k,loft(sec),(x,y,z),(90,0,degrees(a)),t)
    def ring(self,k,x,y,z,r0,r1,start,end,h,t=1,b=.02):
        a=(start+end)/2
        def arc(delta):
            da=(end-start)/2-delta/((r0+r1)*.5)
            return [(r*cos(theta),r*sin(theta)) for r,theta in ((r0+delta,-da),(r1-delta,-da),(r1-delta,da),(r0+delta,da))]
        q=arc(0);w=arc(b)
        self.part(k,loft([(-h/2,w),(-h/2+b,q),(h/2-b,q),(h/2,w)]),(x,y,z),(0,0,degrees(a)),t)
    def beam(self,k,p,q,w,d=None,t=1):
        a=np.array(q)-p
        self.box(k,*((np.array(p)+q)*.5),w,d or w,np.linalg.norm(a),.009,(0,degrees(atan2(hypot(*a[:2]),a[2])),degrees(atan2(a[1],a[0]))),t)
    def compile(self):
        bank.mkdir(parents=True,exist_ok=True)
        index=[];tri=0;total=0
        for start in range(0,len(self.blocks),175):
            seq=self.blocks[start:start+175]
            key=f'yard_{start//175:03}'
            file=bank/(key+'.sculta')
            dst=file.with_suffix('.glb')
            code='units("m")\n'+''.join('P'+str(i)+' = '+row[3]+'\n' for i,row in enumerate(seq))
            if not (dst.exists() and file.exists() and file.read_text('utf8')==code):
                tmp=W/'build'/'latest.glb'
                disk=W/'build'/'latest.sculta'
                disk.write_text(code,encoding='utf8')
                res=subprocess.run([cli,'eval','--strict','--scene','--out',tmp,disk],encoding='utf8',capture_output=True)
                if res.returncode:
                    raise RuntimeError((key,res.stderr[:1000],res.stdout[-240:]))
                dst.write_bytes(tmp.read_bytes())
                file.write_text(code,encoding='utf8')
            found=set()
            for node,a,f in glb(dst):
                i=int(node['name'][1:]);found.add(i)
                rec=node['extras']['sculta']
                assert rec['watertight'] and rec['non_manifold_edges']==0 and rec['components']==1
                assert np.max(np.abs(np.ptp(a,axis=0)-rec['size']))<.001,(key,i)
                a,f=weld(a,f)
                assert len(f)==len(simple(a,f)),(key,i,'zero')
                g,k,t,_=seq[i]
                self.add(k,a,f,t,g)
                tri+=len(f)
            assert len(found)==len(seq)
            total+=len(seq)
            index.append(dict(glb=dst.name,parts=[row[:3] for row in seq]))
        self.generated=total
        (bank/'catalog.json').write_text(json.dumps(dict(batches=index,parts=total,triangles=tri),separators=(',',':')),'utf8')
        print('Sculta',total,'solids',tri,'triangles',flush=True)
site=Site()
layer=site.layer;add=site.add;brick=site.brick;box=site.box;prism=site.slice;ring=site.ring;beam=site.beam
