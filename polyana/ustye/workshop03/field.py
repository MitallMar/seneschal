"""Curve the issued wickerwork without repainting it. Keep X and Z as chord dimensions.
Remove only the central handle assembly. Split crossing triangles at common X stations
so the large rear faces and the LOD do not remain flat between the two rims.
"""
import json,struct
import numpy as np
from roots import Glb,YUP,require

def normalized(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True).clip(min=1e-10)

def stations(a,f,step):
    xs=np.unique(a[:,0])
    cuts=[]
    for nominal in np.arange(np.ceil(xs.min()/step),np.ceil(xs.max()/step))*step:
        gap=(xs[:-1]+xs[1:])*.5
        choices=np.clip(gap,nominal-2.,nominal+2.)
        x=choices[np.argmax(np.minimum(choices-xs[:-1],xs[1:]-choices)-.02*abs(nominal-choices))]
        cuts.append(x)
    bins=np.searchsorted(cuts,a[:,0])
    wide=np.ptp(bins[f],axis=1)>0
    out=list(f[~wide])
    data=list(a)
    for tri in f[wide].tolist():
        poly=tri
        for x in cuts[min(bins[tri]):max(bins[tri])]:
            lo,hi=[],[]
            i=poly[-1]
            for j in poly:
                l,r=data[i],data[j]
                if (l[0]<x)!=(r[0]<x):
                    m=l+(r-l)*((x-l[0])/(r[0]-l[0]))
                    m[0]=x
                    lo.append(len(data))
                    hi.append(len(data))
                    data.append(m)
                (lo if r[0]<x else hi).append(j)
                i=j
            out.extend((lo[0],lo[k-1],lo[k]) for k in range(2,len(lo)))
            poly=hi
        out.extend((poly[0],poly[k-1],poly[k]) for k in range(2,len(poly)))
    return np.array(data),np.array(out)

def bend(source,fit,cfg,lod):
    g=Glb(source)
    v,f=g.mesh()
    p=g.j['meshes'][0]['primitives'][0]['attributes']
    handle=(abs(v[:,0])<105)&(abs(v[:,2])<120)&(v[:,1]>-109)
    require((handle[f].any(1)==handle[f].all(1)).all() and handle.sum()==(208 if lod else 896),'legacy fittings changed')
    ids,remap=np.unique(f[~handle[f].any(1)],return_inverse=True)
    t=g.arr(p['TANGENT'])
    arr=np.column_stack([v,g.arr(p['NORMAL'])@YUP.T,g.arr(p['TEXCOORD_0']),t[:,:3]@YUP.T,t[:,3]])[ids]
    arr[:,1]+=103
    arr[:,2]+=fit['height']*.052
    a,faces=stations(arr,remap.reshape(-1,3),48 if lod else 32)
    b=cfg['curve']*4/fit['width']
    a[:,1]+=b*a[:,0]**2
    a[:,3]-=2*b*a[:,0]*a[:,4]
    a[:,9]+=2*b*a[:,0]*a[:,8]
    a[:,3:6]=normalized(a[:,3:6])
    a[:,8:11]=normalized(a[:,8:11]-a[:,3:6]*(a[:,8:11]*a[:,3:6]).sum(1)[:,None])
    return g,a,faces

class Writer:
    def __init__(self,src=None):
        self.j=dict(asset=dict(version='2.0',generator='Ustye / Workshop03'),
                    scene=0,scenes=[{'nodes':[]}],nodes=[],meshes=[],materials=[],
                    buffers=[],bufferViews=[],accessors=[])
        self.b=bytearray()
        if src:
            for k in ['samplers','textures','materials']:
                self.j[k]=src.j[k]
            self.j['images']=[dict(im,bufferView=self.block(src.block(im['bufferView']))) for im in src.j['images']]
    def block(self,data):
        while len(self.b)%4:self.b.append(0)
        self.j['bufferViews'].append(dict(buffer=0,byteOffset=len(self.b),byteLength=len(data)))
        self.b.extend(data)
        return len(self.j['bufferViews'])-1
    def add(self,a,idx=False,position=False):
        a=np.asarray(a,dtype='<u4' if idx else '<f4')
        require(np.isfinite(a).all(),'invalid vertex')
        d=dict(bufferView=self.block(a.tobytes()),componentType=5125 if idx else 5126,count=len(a),
               type='SCALAR' if idx else 'VEC'+str(a.shape[1]))
        if position:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        self.j['accessors'].append(d)
        return len(self.j['accessors'])-1
    def primitive(self,v,f,n,material,uv=None,tangent=None):
        a=dict(POSITION=self.add(v@YUP/1000,position=True),NORMAL=self.add(n@YUP))
        if uv is not None:a.update(TEXCOORD_0=self.add(uv))
        if tangent is not None:a.update(TANGENT=self.add(np.column_stack([tangent[:,:3]@YUP,np.sign(tangent[:,3])])))
        return dict(attributes=a,indices=self.add(f.flatten(),idx=True),material=material)
    def mesh(self,name,prims):
        self.j['scenes'][0]['nodes'].append(len(self.j['nodes']))
        self.j['nodes'].append(dict(mesh=len(self.j['meshes']),name=name))
        self.j['meshes'].append(dict(primitives=prims,name=name))
    def write(self,dest):
        while len(self.b)%4:self.b.append(0)
        self.j['buffers']=[dict(byteLength=len(self.b))]
        j=json.dumps(self.j,separators=(',',':'),allow_nan=False).encode()
        j+=b' '*(-len(j)%4)
        blob=struct.pack('<4sIII4s',b'glTF',2,len(j)+len(self.b)+28,len(j),b'JSON')+j
        dest.write_bytes(blob+struct.pack('<I4s',len(self.b),b'BIN\0')+self.b)

def panel(dest,source,fit,cfg,lod):
    g,a,f=bend(source,fit,cfg,lod)
    w=Writer(g)
    w.mesh('Pleten',[w.primitive(a[:,:3],f,a[:,3:6],0,a[:,6:8],a[:,8:12])])
    w.write(dest)
    return dict(faces=len(f),source=g.sha,sag_mm=cfg['curve']*fit['width'])
