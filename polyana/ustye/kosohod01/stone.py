"""Parametric cage and charts. All design measurements in mm, +Z up, -Y towards the face."""
from core import *
import math, zlib
V=lambda *v:np.array(v,float)
X,Y,Z=np.eye(3)
tau=2*math.pi

def seed(s):
    return zlib.crc32(s.encode())

def frame(d,up):
    w=unit(d)
    if abs(w@up)>.989: up=Y if abs(w@Y)<.975 else X
    u=unit(np.cross(up,w))
    return u,np.cross(w,u),w

def polar(n,p=1.,angle=0.):
    # seam hidden below
    a=tau*np.arange(n)/n-math.pi*.5+angle
    r=np.array([np.cos(a),np.sin(a)]).T
    return np.sign(r)*np.abs(r)**p

def dims(data):
    return np.maximum(np.ptp(data,axis=0),.5)

def triangulate(rows):
    n=len(rows[1])
    faces=[]
    table=[]
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        for i in range(n):
            h=(i+1)%n
            pairs=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
            if len(a)==1: table.append([pairs[q] for q in (0,2,3)])
            elif len(b)==1: table.append([pairs[q] for q in (0,1,3)])
            else:
                d1=norm(a[i]-b[h])
                d2=norm(a[h]-b[i])
                for split in ([(0,1,2),(0,2,3)] if d1<d2 else [(0,1,3),(1,2,3)]):
                    table.append([pairs[q] for q in split])
    jt=np.array(table)
    start=np.cumsum([0]+[len(q) for q in rows])
    j,i=jt.transpose(2,0,1)
    tip=(j==0)|(j==len(rows)-1)
    vi=start[j]+np.where(tip,0,i%n)
    rings=np.array(rows[1:-1])
    lengths=norm(np.roll(rings,-1,axis=1)-rings)
    # Separate longitudinal and transverse arc length approximations.
    widths=lengths.sum(-1)
    wide=.55*max(widths)+.45*np.mean(widths)
    h=np.array([norm(a-b).mean() for a,b in zip(rows,rows[1:])])
    lens=np.cumsum(np.r_[0,np.maximum(h,.5)])
    u=lengths.sum(0)
    u=np.cumsum(np.r_[0,u/u.sum()])
    tex=np.stack([np.where(tip,(u[i]+u[np.minimum(i+1,n)])*.5,u[i]),lens[j]/lens[-1]],axis=-1)
    return vi,tex,(wide,lens[-1])

class Body:
    def __init__(self,work,key):
        self.key=key
        self.relief=True
        self.hook=key=='F03'
        g,b=decode(source(work,key))
        self.names,self.parent=bones(g)
        inv=tr(buf(g,b,g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4)).astype(float)
        bind=np.linalg.inv(inv)
        self.head={name:np.round(rot,3) for name,rot in zip(self.names,bind[:,:3,3]@ROT*1000)}
        self.parts=[]
        self.charts=[]
        self.xyz=[]
        self.faces=[]
        self.uv=[]
        self.raw=[]
        self.owner=[]
        self.indices=[]
        self.smooth=[]

    def add(self,name,bone,mat,verts,faces,tex,size,smooth=.52,weight=1.,extra=None):
        assert name not in {p['name'] for p in self.parts},name
        verts=np.array(verts)
        faces=np.array(faces)
        tex=np.array(tex)
        assert np.isfinite(verts).all() and np.isfinite(tex).all()
        vf=verts[faces]
        areas=np.cross(vf[:,1]-vf[:,0],vf[:,2]-vf[:,0])
        assert (norm(areas)>1e-4).all(),(name,norm(areas).min())
        if (areas*vf[:,0]).sum()<0:
            faces=faces[:,::-1]
            tex=tex[:,::-1]
        point=len(self.xyz)
        begin=len(self.faces)
        self.indices.extend([len(self.parts)]*len(faces))
        self.parts.append(dict(name=name,bone=bone,mat=mat,point=point,count=len(verts),
                               start=begin,faces=len(faces),size=[float(i) for i in size]))
        self.owner.extend([self.names.index(bone)]*len(verts))
        self.xyz.extend(verts)
        self.faces.extend(faces+point)
        self.uv.extend(tex)
        self.raw.extend(tex*np.array(size))
        self.smooth.extend([smooth]*len(faces))
        self.charts.append([begin,begin+len(faces),np.array(size)*weight,name])
        if extra:
            for cut,r,uv,label in extra:
                start=begin+cut
                self.charts[-1][1]=start
                self.charts.append([start,begin+len(faces),np.array(r)*weight,label])
                end=start+len(uv)
                self.uv[start:end]=list(uv)
                self.raw[start:end]=list(np.array(uv)*r)

    def loft(self,name,bone,mat,start,rings,end,**kw):
        rows=[np.array(start)[None],*rings,np.array(end)[None]]
        f,t,size=triangulate(rows)
        self.add(name,bone,mat,np.concatenate(rows),f,t,size,**kw)

    def oval(self,name,bone,mat,c,r,n=10,m=6,p=1.,axes=None,grain=0.,**kw):
        axes=np.eye(3) if axes is None else np.array(axes)
        rng=np.random.default_rng(seed(name))
        def xyz(row):
            return np.array(c)+row*r@axes
        rings=[]
        for j in range(1,m):
            phi=math.pi*(j/m-.5)
            row=np.column_stack([polar(n,p,.16)*math.cos(phi)**p,np.full(n,np.sign(phi)*abs(math.sin(phi))**p)])
            row*=1+grain*rng.uniform(-1,1,(n,1))
            rings.append(xyz(row))
        self.loft(name,bone,mat,xyz(V(0,0,-1)),rings,xyz(Z),**kw)

    def shaft(self,name,bone,mat,a,b,profile,n=10,p=.8,up=Z,rough=0.,roll=.12,**kw):
        u,v,w=frame(b-a,up)
        rng=np.random.default_rng(seed(name))
        bias=rng.uniform(-1,1,n)
        rings=[]
        for j,item in enumerate(profile):
            t,r,h,x,y,theta=(*item,*[0]*(6-len(item)))
            mid=a+(b-a)*t+u*x+v*y
            s=polar(n,p,roll+theta)
            row=mid+(s[:,0,None]*r*u+s[:,1,None]*h*v)*(1+rough*(bias+.5*rng.uniform(-1,1,n))[:,None])
            if rough:
                row+=w*(rough*r)*rng.uniform(-1,1,(n,1))
            rings.append(row)
        self.loft(name,bone,mat,a,rings,b,**kw)

    def finish(self,dest):
        xyz=np.array(self.xyz)
        faces=np.array(self.faces)
        verts=xyz[faces]
        ln=unit(np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0]))
        smooth=np.array(self.smooth)
        # Angle-weighted normals with deliberate breaks on cleaved faces.
        n=np.zeros_like(xyz)
        for i in range(3):
            u,v=[unit(verts[:,j]-verts[:,i]) for j in [(i+1)%3,(i+2)%3]]
            angle=np.arccos(np.clip((u*v).sum(-1),-1,1))
            np.add.at(n,faces[:,i],ln*angle[:,None])
        n=unit(n)
        k=smooth[:,None,None]*np.clip((ln[:,None]*n[faces]).sum(-1,keepdims=True)*2+.22,0,1)
        normals=unit(ln[:,None]*(1-k)+n[faces]*k)
        tex=np.array(self.uv)
        uv,rects=pack(self.charts,tex)
        area=abs(np.linalg.det(uv[:,1:]-uv[:,0:1]))*.5
        assert area.min()>1e-12
        dest.mkdir(parents=True,exist_ok=True)
        np.savez(dest/'cage.npz',v=xyz,f=faces,uv=uv,raw=np.array(self.raw),n=normals,avg=n,owner=self.owner,part=self.indices)
        write(dest/'parts.json',dict(parts=self.parts,charts=rects,names=self.names,parent=self.parent))
        print(self.key,len(self.parts),'solids',len(faces),'tri',len(xyz),'verts','atlas %.2f%%'%(100*area.sum()),
              'bounds',xyz.min(0).round(2),xyz.max(0).round(2))

def pack(charts,uv):
    # MaxRects best short side fit, 6 texels per side in a 2048 map.
    margin=6
    limit=2048
    ordered=sorted(charts,key=lambda x:-max(x[2]))
    def place(scale):
        free=[(0,0,limit,limit)]
        result=[]
        for start,end,wh,name in ordered:
            sw,sh=map(int,np.ceil(wh*scale)+2*margin)
            opts=[]
            for x,y,w,h in free:
                for a,b,rot in [(sw,sh,False),(sh,sw,True)]:
                    if a<=w and b<=h:
                        opts.append((min(w-a,h-b),max(w-a,h-b),y,x,a,b,rot))
            if not opts:return
            _,_,y,x,a,b,rot=min(opts)
            alloc=[]
            for l,t,w,h in free:
                if x+a<=l or x>=l+w or y+b<=t or y>=t+h:alloc.append((l,t,w,h))
                else:
                    if l<x:alloc.append((l,t,x-l,h))
                    if t<y:alloc.append((l,t,w,y-t))
                    if x+a<l+w:alloc.append((x+a,t,l+w-x-a,h))
                    if y+b<t+h:alloc.append((l,y+b,w,t+h-y-b))
            free=[]
            for l,t,w,h in sorted(set(alloc),key=lambda p:-p[2]*p[3]):
                if min(w,h)>2*margin and not any(l>=f and t>=g and l+w<=f+r and t+h<=g+s for f,g,r,s in free):
                    free.append((l,t,w,h))
            result.append((start,end,x+margin,y+margin,a-2*margin,b-2*margin,rot,name))
        return result
    lo,hi=.001,4.
    best=None
    for _ in range(12):
        mid=(lo+hi)/2
        trial=place(mid)
        if trial:lo,best=mid,trial
        else:hi=mid
    out=np.zeros_like(uv)
    for start,end,x,y,w,h,rot,name in best:
        q=uv[start:end]
        assert q.min()>=-1e-6 and q.max()<=1.000001,name
        if rot:q=np.stack((q[...,1],1-q[...,0]),axis=-1)
        out[start:end]=(q*[w,h]+[x,y])/limit
    return out,best
