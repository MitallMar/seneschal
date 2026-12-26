"""Contour-aware LOD. Retain the same UV positions, sole samples and deforming loops."""
import math,heapq
from collections import Counter
import numpy as np
import bpy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from atlas import Source,log,dist,attr,layout,common

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-14)
class Control:
    def __init__(self,l):
        self.l=l
        self.src=l.src
        self.xyz=l.xyz.astype(float)
        self.n=self.src.normals[l.start:l.stop].reshape(self.xyz.shape).astype(float)
        self.w={'Tooth':.7,'Claw':.95,'EyeBlack':2.8,'Glint':2.9,'Iris':3.,'Nose':1.68,'Fang':1.82,'Brow':1.56,'Pad':.62}.get(l.mat,1)
        if l.part in ('Body','Fore','Hind'):self.w*=1.08
        if l.part=='Head':self.w*=1.5
        if l.part=='Plate':self.w*=1.33
        self.U=np.arange(l.nu+1)
        self.V=np.arange(l.nv+1)
        self.keep_u={0,l.nu}
        self.keep_v=set(l.cuts)
        if l.part=='Body':
            self.keep_u.update([3,5,l.nu-3,l.nu-5,l.nu//2])
            self.keep_v.update(np.nonzero((self.xyz[:,0,1]>.812)&(self.xyz[:,0,1]<.90))[0])
        if l.part in ('Fore','Hind','PawFore','PawHind'):
            ii,jj=np.nonzero(self.xyz[:,:,2]<.00008)
            if l.part.startswith('Paw'):
                self.keep_u.update(jj)
            elif len(ii):
                self.keep_u.update([l.nu//4,l.nu//2,3*l.nu//4])
            self.keep_v.update(ii)
        if l.part=='Plate':
            self.keep_u.update([8,9,15,16])
        if l.mat=='Fang':
            self.keep_v.update([0,1,l.nv-1,l.nv])
        self.pts=np.concatenate([self.xyz,self.xyz[:,:1]],axis=1)
        self.norm=np.concatenate([self.n,self.n[:,:1]],axis=1)
        self.source_order=1
        corner=self.src.vid[self.src.ls[l.p0]:self.src.ls[l.p0+1]]-l.start
        j=np.nonzero(corner==0)[0][0]
        if corner[(j+1)%4]==l.nu:self.source_order=-1
        assert corner[(j+1)%4] in (1,l.nu)
        self.umin=5 if l.mat in ('Tooth','Claw','Glint','Pad') else 6
        if l.mat=='EyeBlack':self.umin=7
        self.vmin=2 if l.nv<4 or l.mat=='Tooth' else 3
        self.full=self.count()
    def count(self):
        return 2*(len(self.U)-1)*len(self.V)-4
    def allocate(self):
        # Subdivide long spans on smooth high-curvature anatomy, never on a contact patch.
        l=self.l
        if l.part not in ('Body','Fore','Hind','Plate','Ear','Ridge','Jaw'):return
        def choose(P,N,is_u):
            e=np.diff(P,axis=1)
            mag=dist(e)
            bend=dist(np.diff(N,axis=1))
            amount=mag*(1+np.minimum(.75,bend))
            threshold=.043 if l.part in ('Body','Fore','Hind') else .035
            if l.part=='Ridge':threshold=.05
            score=.25*np.max(amount,axis=0)+.75*np.mean(amount,axis=0)
            if is_u and l.part in ('Body','Fore','Hind'):
                if l.part=='Body':score*=.82
                if l.part in ('Fore','Hind'):score*=.81
            if l.part=='Plate' and not is_u:score*=1.08
            if is_u and l.part in ('Fore','Hind'):score*=.7
            ok=score>threshold
            if not is_u:
                ok&=np.all(P[:,:-1,2]>.105,axis=0)
            return np.nonzero(ok)[0]
        uids=choose(self.pts,self.norm,True)
        vids=choose(self.pts.transpose(1,0,2),self.norm.transpose(1,0,2),False)
        if l.part in ('Fore','Hind'):uids=[]
        self.U=np.sort(np.r_[self.U,np.array(uids)+.5])
        self.V=np.sort(np.r_[self.V,np.array(vids)+.5])
    def offer(self,u):
        ids=self.U if u else self.V
        keep=self.keep_u if u else self.keep_v
        if len(ids)-1<=(self.umin if u else self.vmin):return (1.e6,0)
        valid=~np.isin(ids[1:-1],list(keep))
        if not valid.any():return (1.e6,0)
        q,norm=self.pts,self.norm
        if not u:q,norm=q.transpose(1,0,2),norm.transpose(1,0,2)
        p=q[:,ids];n=norm[:,ids]
        d=p[:,2:]-p[:,:-2]; e=p[:,1:-1]-p[:,:-2]
        t=np.clip((e*d).sum(axis=-1,keepdims=True)/np.maximum((d*d).sum(axis=-1,keepdims=True),1e-15),.005,.995)
        geom=dist(e-d*t)
        old=n[:,1:-1]
        new=unit(n[:,:-2]*(1-t)+n[:,2:]*t)
        nsh=dist(old-new)
        spacing=dist(d)
        # World-space chord, normal bend and the span of a deformed triangle.
        loss=geom+.00245*nsh+.004*spacing+.076*spacing*spacing
        if self.l.part in ('Body','Fore','Hind'):
            loss+=.32*np.maximum(0,spacing-.104)
            if self.l.part=='Body':
                loss*=np.where(p[:,1:-1,1]>.71,1.88,1.)
        s=self.w*(loss.max(axis=0)*.62+loss.mean(axis=0)*.38)
        s[~valid]=1.e6
        k=np.argmin(s)
        return (float(s[k]),k+1)
    def next(self):
        a,b=self.offer(True),self.offer(False)
        return (a[0],True,a[1]) if a[0]<b[0] else (b[0],False,b[1])
    def reduce(self,u,index):
        if u:self.U=np.delete(self.U,index)
        else:self.V=np.delete(self.V,index)
    def sample(self,u,v):
        # Evaluate an interpolating Hermite midpoint in the vertex tangent planes.
        i=v.astype(int)
        j=u.astype(int)
        I=np.ceil(v).astype(int);J=np.ceil(u).astype(int)
        def pair(a,b,n,m,ratio):
            d=b-a
            adjust=(np.sum(d*m,axis=-1,keepdims=True)*m-np.sum(d*n,axis=-1,keepdims=True)*n)*.122
            amt=np.minimum(np.minimum(.0019,.144*dist(d))/np.maximum(dist(adjust),1.e-12),1)
            delta=adjust*amt[...,None]
            return a+(b-a)*ratio+delta,unit(n*(1-ratio)+m*ratio)
        p=self.pts;n=self.norm
        A,N=pair(p[i,j],p[i,J],n[i,j],n[i,J],(u-j)[...,None])
        B,M=pair(p[I,j],p[I,J],n[I,j],n[I,J],(u-j)[...,None])
        P,N=pair(A,B,N,M,(v-i)[...,None])
        return P,N
    def build(self,base):
        l=self.l
        u,v=self.U,self.V
        columns=len(u)-1
        U,V=np.meshgrid(u[:-1],v)
        p,n=self.sample(U,V)
        poly=[];uv=[]
        for j,(k,r) in enumerate(zip(l.cuts,l.cuts[1:])):
            ids=np.nonzero((v>=k)&(v<=r))[0]
            uu,vv=l.params[j]
            us=np.interp(u,np.arange(l.nu+1),uu)
            vs=np.interp(v[ids],np.arange(k,r+1),vv)
            points=l.charts[j].map(np.stack(np.meshgrid(us,vs),axis=-1))
            index=np.arange(len(v)*columns).reshape(-1,columns)
            index=np.c_[index,index[:,:1]][ids]+base
            def tiles(a):
                q=np.stack([a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]],axis=2)
                if self.source_order==-1:q=q[:,:,[0,3,2,1]]
                # The oblate pupil bends tightly round the eye. Use the other diagonal
                # on both sides to avoid cutting the posterior lip of the shell.
                if l.mat=='EyeBlack': q=q[:,:,[1,2,3,0]]
                return q
            poly.extend(tiles(index).reshape(-1,4).tolist())
            uv.extend(tiles(points).reshape(-1,2).tolist())
        for c in [0,1]:
            ids=np.arange(columns)
            if bool(c)==(self.source_order==-1):ids=ids[::-1]
            poly.append((base+c*(len(v)-1)*columns+ids).tolist())
            theta=u[:-1][ids]*(math.tau/l.nu)
            disc=np.stack([.5+.499*np.sin(theta),.5+.499*np.cos(theta)],axis=-1)
            uv.extend(l.charts[c-2].map(disc).tolist())
        return p.reshape(-1,3),n.reshape(-1,3),poly,uv

def reduce_all(controls,target):
    q=[]
    def add(i,c):
        cost,u,j=c.next()
        heapq.heappush(q,(cost,i,u,j))
    for i,c in enumerate(controls):add(i,c)
    count=sum(c.count() for c in controls)
    while count>target and q:
        cost,i,u,j=heapq.heappop(q)
        if cost>100:break
        c=controls[i]
        n=c.count()
        c.reduce(u,j)
        count-=n-c.count()
        add(i,c)
    log('requested',target,'reached',count,'last weighted error',round(cost*1000,3),'mm')

def remesh(src,controls,level,out):
    log('begin',level)
    counts=Counter()
    for s in src:
        p=[];normals=[];polys=[];uv=[]
        for c in controls:
            if c.src is not s:continue
            pp,nn,poly,coord=c.build(len(p))
            p.extend(pp.tolist());normals.extend(nn.tolist())
            polys.extend(poly);uv.extend(coord)
        mesh=bpy.data.meshes.new(s.obj.name+'_'+level+'_rings')
        mesh.from_pydata(p,[],polys)
        mesh.update()
        mesh.calc_loop_triangles()
        vert=attr(mesh.loop_triangles,'vertices',3,'i')
        loop=attr(mesh.loop_triangles,'loops',3,'i')
        counts[s.part]+=len(vert)
        m=bpy.data.meshes.new(s.obj.name+'_'+level)
        m.from_pydata(p,[],vert.tolist())
        m.polygons.foreach_set('use_smooth',np.ones(len(vert),bool))
        m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,'f')[loop].ravel())
        m.update()
        m.normals_split_custom_set_from_vertices(normals)
        m.calc_tangents()
        n=attr(m.corner_normals,'vector',3);t=attr(m.loops,'tangent',3)
        assert np.isfinite(n).all() and np.isfinite(t).all() and dist(t).min()>.99
        assert abs(np.sum(n*t,axis=1)).max()<.003
        xyz=np.asarray(p)[vert]
        co=np.asarray(uv)[loop]
        surf=dist(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]))
        v0,v1=co[:,1]-co[:,0],co[:,2]-co[:,0]
        tex=abs(v0[:,0]*v1[:,1]-v0[:,1]*v1[:,0])
        assert min(tex)>1.e-14 and min(surf)>1.e-14,(s.obj.name,min(tex),min(surf))
        assert not m.validate(verbose=True),s.obj.name
        m.free_tangents()
        s.obj.data=m
        s.obj.vertex_groups.clear()
        if s.part in ('Fore','Hind','PawFore','PawHind'):
            samples=np.nonzero(np.asarray(p)[:,2]<.000001)[0]
            assert len(samples)>0
            s.obj.vertex_groups.new(name='Sole').add(samples.tolist(),1,'REPLACE')
        bpy.data.meshes.remove(mesh)
    common(src)
    log('counts',level,sum(counts.values()),dict(counts))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(level+'.blend')),compress=True)
def main():
    args=sys.argv[sys.argv.index('--')+1:]
    out=Path(args[0]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    objs=sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name)
    src=[Source(o) for o in objs]
    for s in src:s.normals=attr(s.obj.data.vertex_normals,'vector',3)
    lofts=[l for s in src for l in s.lofts]
    charts=[c for l in lofts for c in l.charts]
    layout(charts)
    high=[Control(l) for l in lofts]
    for c in high:c.allocate()
    remesh(src,high,'H',out)
    low=[Control(l) for l in lofts]
    for level,target in [('M',26800),('L',13700)]:
        reduce_all(low,target)
        remesh(src,low,level,out)
if __name__=='__main__':main()
