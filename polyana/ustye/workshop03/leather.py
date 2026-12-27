"""Fittings in arm space. Small bevels for leather, folded tabs and cast metal."""
import numpy as np
from field import Writer,normalized
from carry import X,Y,Z,apply,unit
from roots import require
# sRGB swatches, roughness, metallic
PALETTE={
    'Bark':('50332b',.89,0), 'Fold':('956044',.83,0),'Cut':('bd8856',.79,0),
    'Saddle':('6b3a28',.84,0),'Soot':('302526',.93,0),'Cord':('c59865',.86,0),
    'Stud':('cb9b55',.52,.68),'Bronze':('9f703d',.56,.74),
    'Forge':('3c4041',.59,.66),'Steel':('858880',.51,.7),
    'Madder':('81372b',.83,0),'Suede':('a27851',.96,0)
}
def oval(n,r,t=None):
    a=np.arange(n)*np.pi*2/n
    return np.column_stack([r*np.cos(a),(t or r)*np.sin(a)])
def rect(a,b,c=0):
    if not c:return np.array([[-a,-b],[a,-b],[a,b],[-a,b]])
    c=min(c,.95*a,.95*b)
    return np.array([[-a+c,-b],[a-c,-b],[a,-b+c],[a,b-c],[a-c,b],[-a+c,b],[-a,b-c],[-a,-b+c]])
def axes(d,hint):
    x=unit(np.cross(hint,d))
    return np.column_stack([x,np.cross(d,x)])

class Shop:
    def __init__(self,lod):
        self.lod=lod
        self.groups={}
        self.group='Rigging'
    def add(self,col,v,f):
        self.groups.setdefault(self.group,{}).setdefault(col,[]).append((v,f))
    def sweep(self,loops,col):
        loops=np.asarray(loops)
        d=loops[1].mean(0)-loops[0].mean(0)
        if np.dot(np.cross(loops[0,1]-loops[0,0],loops[0,2]-loops[0,1]),d)<0:
            loops=loops[:,::-1]
        m,n,_=loops.shape
        idx=np.arange(m*n).reshape(m,n)
        a,b=idx[:-1].flatten(),np.roll(idx[:-1],-1,axis=1).flatten()
        i=np.arange(1,n-1)
        end=n*(m-1)
        f=np.vstack([np.column_stack([a,b,a+n]),np.column_stack([b,b+n,a+n]),
                     np.column_stack([0*i,i+1,i]),np.column_stack([0*i,i,i+1])+end])
        self.add(col,loops.reshape(-1,3),f)
    def rod(self,p,q,r,col,n=8,tip=None):
        d=unit(q-p)
        b=axes(d,X if abs(d[0])<.9 else Y)
        n=max(5,n//2) if self.lod else n
        self.sweep([p+oval(n,r)@b.T,q+oval(n,tip or r)@b.T],col)
    def bar(self,p,q,w,h,col,side=X,c=1.5):
        d=unit(q-p)
        b=axes(d,np.cross(d,side))
        shape=rect(w/2,h/2,0 if self.lod else c)@b.T
        self.sweep([p+shape,q+shape],col)
    def rivet(self,p,axis=-Y,r=6):
        self.rod(p-axis*2.7,p+axis*1.5,r,'Bronze',10)
        if not self.lod:self.rod(p+axis,p+axis*3.2,r*.91,'Stud',10,r*.59)
    def save(self,path,transform):
        w=Writer()
        colors={}
        count=0
        for group,parts in self.groups.items():
            prims=[]
            for color,pairs in parts.items():
                if color not in colors:
                    colors[color]=len(colors)
                    h,r,m=PALETTE[color]
                    rgb=[(int(h[i:i+2],16)/255)**2.2 for i in [0,2,4]]
                    w.j['materials'].append(dict(name=color,pbrMetallicRoughness=dict(
                          baseColorFactor=rgb+[1],roughnessFactor=r,metallicFactor=m)))
                tri=np.concatenate([v[f] for v,f in pairs])
                v=apply(transform,tri).reshape(-1,3)
                f=np.arange(len(v)).reshape(-1,3)
                normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                require(np.min(np.linalg.norm(normals,axis=1))>.00001,'sliver in '+color)
                n=np.repeat(normalized(normals)@transform[:3,:3].T,3,axis=0)
                prims.append(w.primitive(v,f,n,colors[color]))
                count+=len(f)
            w.mesh(group,prims)
        w.write(path)
        return count
