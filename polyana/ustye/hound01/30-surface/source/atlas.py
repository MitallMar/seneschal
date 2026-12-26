"""Hound M2-1. Read the parametric loft cage from Blender and build a common atlas."""
from pathlib import Path
import math,sys,struct,json,time
import bpy
import numpy as np
from collections import Counter
T0=time.perf_counter()
ROOT=Path(__file__).resolve().parents[1]
MAT="Skin SkinDark Nose Mouth Tongue Tooth Claw EyeBlack Iris Glint HornGold HornLight HornDark RidgeSkin Pad Lip EarInside Gum Fang Brow".split()
PART="Body Fore Hind PawFore PawHind Head Jaw Ear Plate Ridge".split()
R=4096
GUTTER=16
def attr(col,prop,n=1,dtype='f'):
    out=np.empty(len(col)*n,dtype=dtype)
    col.foreach_get(prop,out)
    return out.reshape(-1,n) if n!=1 else out
def dist(v):return np.linalg.norm(v,axis=-1)
def log(*a):print('ATLAS %.2fs'%(time.perf_counter()-T0),*a,flush=True)

class Chart:
    def __init__(self,name,w,h):
        self.name=name
        self.w=max(.011,w)
        self.h=max(.011,h)
        self.rect=None
    def map(self,q):
        x,y,w,h,swap=self.rect
        if swap:q=np.stack((1-q[...,1],q[...,0]),axis=-1)
        return (q*[w-2*GUTTER,h-2*GUTTER]+[x+GUTTER,y+GUTTER])/R

def layout(charts):
    # Deterministic skyline. Each chart reserves four texels on each side at 1K.
    order=sorted(charts,key=lambda c:(-max(c.w,c.h),-min(c.w,c.h),c.name))
    def attempt(scale):
        runs=[(0,R,0)]
        result=[]
        for c in order:
            w,h=[max(12,math.ceil(a*scale))+GUTTER*2 for a in (c.w,c.h)]
            best=None
            for rot,a,b in ((False,w,h),(True,h,w)):
                for j,(x,_,_) in enumerate(runs):
                    if x+a>R:break
                    end=x+a
                    y=area=0
                    for k in range(j,len(runs)):
                        l,r,z=runs[k];y=max(y,z);area+=(min(r,end)-l)*z
                        if r>=end:break
                    if y+b>R:continue
                    cand=(y+b+.65*(y*a-area)/a,y*a-area,x,y,a,b,rot)
                    if best is None or cand<best:best=cand
            if best is None:return
            _,_,x,y,w,h,rot=best
            result.append((x,y,w,h,rot))
            runs=[seg for seg in runs if seg[1]<=x]+[(x,x+w,y+h)]+[(max(x+w,l),r,z) for l,r,z in runs if r>x+w]
        return result
    lo=0;hi=R/math.sqrt(sum(c.w*c.h for c in order))
    for _ in range(10):
        mid=(lo+hi)*.5
        rects=attempt(mid)
        if rects:
            lo=mid
            for c,t in zip(order,rects):c.rect=t
        else:hi=mid
    assert lo>0
    log('charts',len(charts),'tex/m',round(lo),'area',round(100*sum((c.rect[2]-GUTTER*2)*(c.rect[3]-GUTTER*2) for c in charts)/R**2,3))
    return lo

class Loft:
    def __init__(self,src,idx,start,stop,n):
        self.src=src
        self.name=src.obj.name+'-'+str(idx)
        self.p0,self.p1=start,stop
        self.nu=n
        self.nv=(stop-start-2)//n
        self.start=int(src.vid[src.ls[start]:src.ls[stop]].min())
        self.stop=self.start+n*(self.nv+1)
        self.xyz=src.xyz[self.start:self.stop].reshape(-1,n,3)
        self.mats=src.mat[start:stop]
        self.dominant=Counter(self.mats).most_common(1)[0][0]
        self.mat=MAT[self.dominant]
        self.part=src.part
        world=self.xyz
        self.du=dist(world-np.roll(world,-1,axis=1))
        self.dv=dist(np.diff(world,axis=0)).mean(axis=1)
        self.arc=np.r_[0.,self.dv.cumsum()]
        self.circ=self.du.sum(axis=1)
        self.span=np.average(self.circ[1:],weights=self.dv)
        self.cuts=[0,self.nv]
        if self.part=='Body':
            for where in (-.57,.685):
                k=int(np.argmin(abs(self.xyz[:,:,1].mean(axis=1)-where)))
                if k>=3 and k<=self.nv-3:self.cuts.insert(-1,k)
        if self.part in ('Fore','Hind') and self.nv>=14:
            k=int(np.argmin(abs(self.xyz[:,:,2].mean(axis=1)-.425)))
            if k>=3 and k<=self.nv-3:self.cuts.insert(-1,k)
        self.charts=[]
        self.params=[]
        factor={'Head':1.39,'Jaw':1.14,'Body':.97,'Fore':1.,'Hind':1.,'Ear':1.04,'Plate':1.12,'Ridge':.93}.get(self.part,.94)
        factor={'Iris':2.8,'Glint':4.,'EyeBlack':2.,'Fang':1.5,'Tooth':1.05,'Brow':1.5,'Nose':1.7}.get(self.mat,factor)
        for k,l in zip(self.cuts,self.cuts[1:]):
            aspect=self.du[k:l+1].mean(axis=0)
            linear=np.r_[0.,aspect.cumsum()]
            vertical=self.arc[k:l+1]-self.arc[k]
            # A small index-space bias limits distortion in narrow folds.
            u=.85*linear/linear[-1]+.15*np.linspace(0,1,len(linear))
            v=.88*vertical/vertical[-1]+.12*np.linspace(0,1,len(vertical))
            self.params.append((u,v))
            f=factor*(1.46 if self.part=='Body' and world[k,:,1].mean()>.65 else 1)
            self.charts.append(Chart(self.name+'-'+str(k),linear[-1]*f,vertical[-1]*f))
        for i in [0,-1]:
            diam=self.circ[i]/math.pi
            self.charts.append(Chart(self.name+'-cap'+str(i),diam*factor*.72,diam*factor*.72))
    def pack(self):
        src=self.src
        # The source mesh preserves loft vertex and polygon order even after winding repair.
        for j,(k,l) in enumerate(zip(self.cuts,self.cuts[1:])):
            ids=slice(src.ls[self.p0+k*self.nu],src.ls[self.p0+l*self.nu])
            uv=src.raw[ids]
            a=np.rint(uv[:,0]*self.nu).astype(int);b=np.rint(uv[:,1]*self.nv).astype(int)-k
            u,v=self.params[j]
            xy=np.column_stack((u[a],v[b]))
            src.packed[ids]=self.charts[j].map(xy)
            src.arc[ids]=self.arc[b+k]
            src.span[ids]=self.span
        for c in (0,1):
            ids=slice(src.ls[self.p1-2+c],src.ls[self.p1-1+c])
            ji=(src.vid[ids]-self.start)%self.nu
            theta=ji*(math.tau/self.nu)
            disc=np.stack((.5+.499*np.sin(theta),.5+.499*np.cos(theta)),axis=-1)
            src.packed[ids]=self.charts[-2+c].map(disc)
            src.raw[ids]=np.column_stack((ji/self.nu,np.full(len(ji),c)))
            src.arc[ids]=self.arc[-c]
            src.span[ids]=self.span

class Source:
    def __init__(self,obj):
        mesh=obj.data
        self.obj=obj
        self.part=obj.name.split('.')[0]
        self.xyz=attr(mesh.vertices,'co',3)
        self.vid=attr(mesh.loops,'vertex_index',dtype='i')
        self.ls=np.r_[attr(mesh.polygons,'loop_start',dtype='i'),len(mesh.loops)]
        self.raw=attr(mesh.uv_layers.active.data,'uv',2)
        self.packed=np.zeros_like(self.raw)
        self.arc=np.zeros(len(mesh.loops),'f')
        self.span=self.arc.copy()
        self.mat=np.array([MAT.index(m.name.split('.')[0]) for m in mesh.materials])[attr(mesh.polygons,'material_index',dtype='i')]
        vs=self.raw[self.ls[:-1],1]
        caps=np.nonzero((vs<-.01)|(vs>1.01))[0]
        assert len(caps)%2==0 and len(caps)>0,(obj.name,len(caps))
        self.lofts=[]
        first=0
        for j,(a,b) in enumerate(caps.reshape(-1,2)):
            assert b==a+1,(obj.name,a,b)
            n=self.ls[a+1]-self.ls[a]
            assert (a-first)%n==0
            self.lofts.append(Loft(self,j,first,b+1,n))
            first=b+1
        assert first==len(self.mat)
    def write(self,stream,offset):
        for loft in self.lofts:loft.pack()
        mesh=self.obj.data
        mesh.uv_layers.active.data.foreach_set('uv',np.asarray(self.packed,'f').ravel())
        mesh.update()
        mesh.calc_loop_triangles()
        tri=attr(mesh.loop_triangles,'loops',3,'i')
        poly=attr(mesh.loop_triangles,'polygon_index',1,'i')
        simple=bpy.data.meshes.new(self.obj.name+'_tris')
        simple.from_pydata(self.xyz.tolist(),[],self.vid[tri].tolist())
        simple.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
        simple.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(self.packed[tri],'f').ravel())
        simple.update()
        simple.normals_split_custom_set(attr(mesh.corner_normals,'vector',3)[tri].reshape(-1,3))
        simple.calc_tangents()
        self.obj.data=simple
        nvert=len(mesh.vertices)
        n=attr(mesh.vertex_normals,'vector',3)
        x,y=attr(mesh.edges,'vertices',2,'i').T
        edge=self.xyz[x]-self.xyz[y]
        kval=np.sum((n[x]-n[y])*edge,axis=1)/np.maximum(dist(edge)**2,.0000001)
        k=np.zeros(nvert)
        d=np.zeros(nvert)
        for i in [x,y]:
            np.add.at(k,i,kval);np.add.at(d,i,1)
        k=np.clip((k/np.maximum(d,1))*.009,-1,1)
        tri=attr(mesh.loop_triangles,'loops',3,'i')
        poly=attr(mesh.loop_triangles,'polygon_index',1,'i')
        block=np.empty((len(mesh.loops),18),'f')
        block[:,:3]=self.xyz[self.vid]
        block[:,3:6]=attr(mesh.corner_normals,'vector',3)
        block[:,6:10]=0
        block[:,10:12]=self.raw
        block[:,12:14]=self.packed
        block[:,14]=self.arc
        block[:,15]=self.span
        block[:,16]=k[self.vid]
        block[:,17].view('i')[:]=self.vid+offset
        out=np.zeros((len(tri),3,20),'f')
        out[:,:,:18]=block[tri]
        out[:,:,6:9]=attr(simple.loops,'tangent',3).reshape(-1,3,3)
        out[:,:,9]=attr(simple.loops,'bitangent_sign').reshape(-1,3)
        out[:,:,18].view('i')[:]=self.mat[poly,None]
        out[:,:,19].view('i')[:]=PART.index(self.part)
        assert np.isfinite(block[:,:17]).all()
        assert self.packed.min()>0 and self.packed.max()<1
        out.tofile(stream)
        simple.free_tangents()
        return offset+nvert

def common(sources):
    mat=bpy.data.materials.get('Hound') or bpy.data.materials.new('Hound')
    mat.diffuse_color=(.31,.16,.12,1)
    mat.roughness=.65
    mat.use_backface_culling=True
    for s in sources:
        s.obj.data.materials.clear()
        s.obj.data.materials.append(mat)
def run():
    args=sys.argv[sys.argv.index('--')+1:]
    out=Path(args[0]).resolve()
    work=out/'bake'
    work.mkdir(parents=True,exist_ok=True)
    objs=sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name)
    src=[Source(o) for o in objs]
    lofts=[loft for s in src for loft in s.lofts]
    charts=[c for loft in lofts for c in loft.charts]
    layout(charts)
    (work/'charts.json').write_text(json.dumps({c.name:[int(x) for x in c.rect] for c in charts},indent=1))
    for s in src:
        for loft in s.lofts: loft.pack()
        mesh=s.obj.data
        uv=mesh.uv_layers.new(name='GameAtlas')
        uv.data.foreach_set('uv',np.asarray(s.packed,'f').ravel())
        mesh.uv_layers.active_index=0
        mesh.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'CageAtlas.blend'),compress=True)
    with (work/'model.bin').open('wb') as f:
        offset=0
        for s in src:offset=s.write(f,offset)
    log('lofts',len(lofts),'vertices',offset)
    common(src)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Base.blend'),compress=True)
if __name__=='__main__':run()
