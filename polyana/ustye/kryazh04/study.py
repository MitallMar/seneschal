"""Fast local clay study. Rasterise real triangles. This is not the final engine review."""
from body import *
from armor import shells
import trimesh
from numba import njit
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw

VIEW={"drawing":(.511,.462),"side":(1.57,.14),"orth":(0.,.17),"high":(.012,1.31),
      "hero":(.703,.436),"low":(1.04,.28),"back":(2.42,.51),"front":(.32,.33)}


@njit
def raster(points, faces,attributes,w,h):
    data=np.zeros((h,w,attributes.shape[1]))
    depth=np.full((h,w),-100.)
    for face in faces:
        a,b,c=face
        pa=points[a]
        pb=points[b]
        pc=points[c]
        x1,y1=pb[0]-pa[0],pb[1]-pa[1]
        x2,y2=pc[0]-pa[0],pc[1]-pa[1]
        det=x1*y2-x2*y1
        if abs(det)<1.e-11:continue
        lo=max(0,int(np.ceil(min(pa[0],pb[0],pc[0]))))
        hi=min(w-1,int(max(pa[0],pb[0],pc[0])))
        top=max(0,int(np.ceil(min(pa[1],pb[1],pc[1]))))
        bot=min(h-1,int(max(pa[1],pb[1],pc[1])))
        for j in range(top,bot+1):
            for i in range(lo,hi+1):
                u=((i-pa[0])*y2-(j-pa[1])*x2)/det
                v=((j-pa[1])*x1-(i-pa[0])*y1)/det
                if u>=-1e-8 and v>=-1e-8 and u+v<=1.00000001:
                    r=1-u-v
                    z=r*pa[2]+u*pb[2]+v*pc[2]
                    if z<depth[j,i]:continue
                    depth[j,i]=z
                    for k in range(attributes.shape[1]):
                        data[j,i,k]=r*attributes[a,k]+u*attributes[b,k]+v*attributes[c,k]
    return depth,data


def geom(path):
    d=dict(np.load(path))
    names=list(Animal(contract()).bones)
    sizes=[len(d["f"])]
    vs=[d["p"]]
    ws=[d["w"]]
    fs=[d["f"]]
    types=np.zeros(len(vs[0]),int)
    from chisel import toes
    for i,(name,owner,points,faces,attr) in enumerate(shells()+toes(None)):
        sizes.append(len(faces))
        fs.append(faces+len(types))
        vs.append(points)
        ws.append(np.broadcast_to(np.eye(len(names))[names.index(owner)],(len(points),len(names))))
        types=np.r_[types,np.full(len(points),i+1 if i<3 else 0)]
    return np.concatenate(vs),np.concatenate(fs),np.concatenate(ws),types


def camera(theta,elev):
    c,s=np.cos(theta),np.sin(theta)
    h,v=np.cos(elev),np.sin(elev)
    return np.array([[c,s,0],[s*v,-c*v,-h],[s*h,-c*h,v]])


def clay(p,f,tag,angle,dim=570,color=False,show_mask=False):
    normals=np.asarray(trimesh.Trimesh(p,f,process=False).vertex_normals)
    r=camera(*angle)
    scr=p@r.T
    z=.926*dim/np.max(np.ptp(scr[:,:2],axis=0))
    scr[:,:2]=z*(scr[:,:2]-(scr[:,:2].max(0)+scr[:,:2].min(0))*.5)+dim/2
    depth,im=raster(scr,f,np.c_[normals,tag],dim,dim)
    ok=depth>-90
    if show_mask:
        return ok
    norm=im[:,:,:3]
    sun=unit(np.array([-.31,-.57,.8]))
    key=np.maximum(0,(norm@sun+.2)/1.2)
    edge=np.clip(norm@r[2],0,1)
    tone=.34+.65*key+.15*(1-edge)**2+.08*np.clip(norm[:,:,2],0,1)
    zimg=np.where(ok,depth,0)
    for size,amp in ((2,.27),(9,.32),(23,.19)):
        blur=gaussian_filter(zimg,size)/np.maximum(.00001,gaussian_filter(ok.astype(float),size))
        tone*=1-amp*np.clip((blur-zimg)*z/size,0,1)
    palette=[[142,117,99],[246,211,162],[131,99,69],[46,27,19]] if color else [[186,177,157],[222,210,182],[148,130,114],[47,34,32]]
    rgb=np.array(palette)[np.rint(im[:,:,3]).astype(int)]*tone[:,:,None]
    rgb[~ok]=[48,56,60]
    return Image.fromarray(rgb.clip(0,255).astype('uint8'))


def sheet(src,out,views=("drawing","orth","side","high"),dim=494,cols=2,poses=None):
    p,f,w,tag=geom(src)
    img=Image.new("RGB",(dim*cols,dim*((len(views)+cols-1)//cols)),(31,35,39))
    for k,name in enumerate(views):
        v=p
        if poses is not None:
            v=np.einsum("nij,nj->ni",(w@poses[k][:,:3].reshape(w.shape[1],12)).reshape(-1,3,4),np.c_[p,np.ones(len(p))])
        img.paste(clay(v,f,tag,VIEW[name],dim,color=True),((k%cols)*dim,k//cols*dim))
    img.save(out)
