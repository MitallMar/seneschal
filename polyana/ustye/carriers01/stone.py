"""Deterministic stone pigment, anisotropic brush marks and tangent detail in a unique atlas."""
import cv2,json,sys
import numpy as np
from pathlib import Path
from scipy.ndimage import distance_transform_edt
from time import perf_counter
cv2.setNumThreads(2)

def raster(a,n):
    uv=a["uv"].copy()
    uv[:,:,1]=1-uv[:,:,1]
    uv=uv*n-.5
    p=a["verts"][a["tri"]]
    colors=a["colors"]
    normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    pix=np.zeros((n,n,9),np.float32)
    ids=np.full((n,n),-1,np.int32)
    count=0
    for i,(o,b,c) in enumerate(uv):
        u,v=b-o,c-o
        d=u[0]*v[1]-u[1]*v[0]
        if abs(d)<1.e-10:
            raise ValueError(f"degenerate UV {i}")
        x,y=np.maximum(0,np.ceil(uv[i].min(0)).astype(int))
        X,Y=np.minimum(n,np.floor(uv[i].max(0)).astype(int)+1)
        if X<=x or Y<=y:
            continue
        gy,gx=np.mgrid[y:Y,x:X]
        sx=gx-o[0]
        sy=gy-o[1]
        r=(sx*v[1]-sy*v[0])/d
        s=(sy*u[0]-sx*u[1])/d
        sel=(r>=0)&(s>=0)&(r+s<=1.)
        jj=gy[sel];ii=gx[sel]
        if not len(jj):
            continue
        if np.any(ids[jj,ii]>=0):
            inner=(r[sel]>1e-5)&(s[sel]>1e-5)&(r[sel]+s[sel]<.99999)
            count+=int(np.sum((ids[jj,ii]>=0)&inner))
        ids[jj,ii]=i
        mix=np.column_stack([1-r[sel]-s[sel],r[sel],s[sel]])
        pix[jj,ii,:3]=mix@p[i]
        pix[jj,ii,3:6]=mix@colors[i]
        pix[jj,ii,6:]=normal[i]
    assert count==0,count
    return pix,ids

def srgb(code):
    return (np.array(list(bytes.fromhex(code)),np.float32)/255)**2.2

def paint(xyz,base,normal,patch,names,spec):
    palette=spec["palette"]
    h=spec["height"]
    w,l=spec["shell"]
    x,y,z=xyz.T/h
    nx,ny,nz=normal.T
    rng=np.random.default_rng(413138)
    lookup=rng.uniform(-1.,1.,(1024,1024)).astype(np.float32)
    def noise(u,v):
        # Continuous samples in rest space so edges share their local geology.
        return cv2.remap(lookup,u.reshape(-1,500),v.reshape(-1,500),cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_WRAP).ravel()
    def zone(*prefix):
        return np.array([s.startswith(prefix) for s in names])[patch]
    shell=zone("plate.")
    eye=zone("eye","pupil","spark","iris")
    knuckle=zone("hip.","knee.","ankle.","elbow.","socket.","base.","orbit","fault","underlip")
    point=zone("tip.","prong","spur","mandible")
    maul=zone("maul")
    a=x*.83+y*.51+z*.27
    b=z*.77-y*.62+x*.32
    c=z*.67+x*.71-y*.19
    coarse=noise(a*6.5,b*5.2)+noise(y*4.4,c*7.3)*.65
    vein=b+.025*coarse+.006*noise(17*a,13*c)
    strata=noise(12*a,42*vein)+.58*noise(28*a,86*vein)
    chips=noise((x+y)*39.,c*38.)+.5*noise(x*72.,y*96.+z*85.)
    hair=noise(40*a+2,170*vein)
    grain=noise(157*(a-.6*c),166*b)
    bevel=np.maximum(0,nz*.45-ny*.21-nx*.15)
    wash=np.clip(.741+.165*coarse+.184*strata+.091*chips+.092*hair+.058*grain+.23*bevel,.25,1.64)
    wash*=1-.15*np.clip((.47-z)*1.5,0.,1.)
    # Broad honey flakes on upper ridges, darker oxides in the bands between them.
    bands=np.abs(np.sin(vein*42+coarse*.8+chips*.12))
    wear=np.clip((.14-bands)*6.,0,1)*np.maximum(0,.62+chips*.6+strata*.23)
    shade=base*(wash[:,None]*np.array([1.,.992,1.],np.float32))
    shade+=np.maximum(0,.032*strata+.022*coarse)[:,None]*np.array([.78,.52,.33],np.float32)
    shade+=wear[:,None]*srgb(palette["light"])*.195
    # Broad mineral bands with a crisp fracture and a fine oxidised edge.
    field=(x*.44+y*.81+z*.66+.018*chips+.008*hair+.05*coarse)*13.
    fault=np.minimum(1,np.maximum(0,(.13-np.abs(np.sin(field)))*9.))
    shade*=1.-fault[:,None]*.44
    # Two distinct light inclusions, sunk into the dorsal material, not separate floating rocks.
    crystal=np.zeros_like(x)
    xx=xyz[:,0]/w
    yy=xyz[:,1]/l
    for px,py,rx,ry in [(-.258,-.464,.157,.087),(.425,-.455,.095,.065)]:
        u=(xx-px+.20*(yy-py))/rx
        v=(yy-py-.30*(xx-px))/ry
        radius=np.sqrt(u*u+v*v)+.095*chips+.04*hair+.031*grain
        occ=(shell&(z>.684)&(nz>-.14))
        crystal=np.maximum(crystal,np.clip((1.-radius)*9.,0,1)*occ)
        rim=occ&(radius<1.10)&(radius>.94)
        shade[rim]*=.57
    hi=srgb(palette["ore"])*(1+.17*chips[:,None]+.12*hair[:,None]+.21*strata[:,None])
    shade=shade*(1.-crystal[:,None])+hi*crystal[:,None]
    # Dark flexible corrugations versus broad brittle plates.
    shade[knuckle]=base[knuckle]*(.72+.091*chips[knuckle]+.09*np.sin(154*vein[knuckle]))[:,None]
    shade[point]*=np.clip(.65+z[point]*1.17,.57,1.18)[:,None]
    shade[eye]=base[eye]
    shade[maul]*=np.array([1.13,.97,.90],np.float32)
    height=(.82*chips+1.12*strata+.61*hair+.43*grain+.3*coarse+.28*wear+.65*crystal-2.*fault)
    height[eye]=0.
    rough=np.clip(.75+.075*coarse+.05*chips-.10*wear-.13*crystal,.43,.96)
    rough[eye]=.265
    rough[knuckle]=.64
    ao=np.where(knuckle,.73,.975)+.035*strata
    ao[eye]=.91
    return np.column_stack([shade,height,rough,ao,crystal])

def bake(folder,n):
    start=perf_counter()
    a=dict(np.load(folder/"shape.npz"))
    spec=json.loads((folder/"motion.json").read_text())["profile"]
    pix,ids=raster(a,n)
    mask=ids>=0
    used=mask.sum()
    patch=a["patch"][a["tri"][ids[mask],0]]
    def pad(x):
        return np.pad(x,((0,-len(x)%500),)+((0,0),)*(x.ndim-1),mode="edge")
    xyz,base,normal=np.split(pad(pix[mask]),3,axis=1)
    result=paint(xyz,base,normal,pad(patch),a["labels"].tolist(),spec)[:used]
    maps=np.zeros((n,n,7),np.float32)
    maps[mask]=result
    del pix,xyz,base,normal
    idx=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    maps=maps[tuple(idx)]
    color=np.clip(maps[:,:,:3],0,1)
    albedo=np.where(color<=.0031308,12.92*color,1.055*color**(1/2.4)-.055)
    h=cv2.GaussianBlur(maps[:,:,3],(3,3),.52)
    # Rows are stored top down. Invert the horizontal derivative and preserve the vertical sign.
    x=cv2.Sobel(h,cv2.CV_32F,1,0,scale=-.17*n/2048/8)
    y=cv2.Sobel(h,cv2.CV_32F,0,1,scale=.17*n/2048/8)
    z=np.ones_like(y)
    normal=np.dstack([x,y,z])
    normal=.5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True)
    orm=np.dstack([maps[:,:,5],maps[:,:,4],np.zeros_like(z)])
    for name,value in [("BaseColor",albedo),("Normal",normal),("ORM",orm)]:
        data=np.rint(value[:,:,::-1]*255).clip(0,255).astype(np.uint8)
        assert cv2.imwrite(str(folder/(name+".png")),data)
    record=dict(size=n,pixels=int(used),density=round(float(used/n/n),5),
           ore=int((result[:,6]>.5).sum()),seconds=round(perf_counter()-start,3))
    assert record["ore"]>24
    (folder/"maps.json").write_text(json.dumps(record))
    print("BAKED",record)
if __name__=="__main__":
    bake(Path(sys.argv[1])/sys.argv[2]/sys.argv[3],int(sys.argv[4]) if len(sys.argv)>4 else 2048)
