"""Deterministic per-chart colour, small relief and roughness for a packed UV atlas."""
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
from .actions import smooth


def rgb(code):
    return np.array(list(bytes.fromhex(code)),dtype=np.float32)


def mix(a,b,x):
    return a+(b-a)*x[...,None]


def paint_chart(chart, look, rng):
    kind=chart["kind"]
    _,_,w,h,pad=chart["tile"]
    y,x=np.mgrid[0:h,0:w].astype(np.float32)
    u,v=x/(w-1),y/(h-1)
    tone=chart["tone"].astype(np.float32)
    m,n=tone.shape
    yy=np.interp(v,chart["arc"][1:-1],np.arange(m))
    tint=map_coordinates(tone,[yy,u*n],order=1,mode="grid-wrap")
    def grain(sx,sy=None):
        rows=max(2,int(h/(sy or sx)))
        cols=max(3,int(w/sx))
        r=rng.standard_normal((rows+3,cols),dtype=np.float32)
        return map_coordinates(r,[1+rows*v,u*cols],order=3,mode="grid-wrap")
    macro,patch,burr,tooth=grain(74),grain(21),grain(6),grain(2)
    flakes=.46*macro+.39*patch+.19*burr+.11*tooth
    height=flakes*.16
    if kind in ("ivory","horn"):
        # Mineral laminae streak along the growth direction. Leave a scuffed leading face.
        ivory,edge,root=map(rgb,(look["ivory"],look["edge"],look["root"]))
        streak=grain(21,173)+.52*grain(5,85)+.22*grain(2,34)
        if kind=="horn":
            bright=.34+.65*smooth(v*1.65)
            wear=smooth((v-.7)*4)
        else:
            top=np.cos(u*2*np.pi)
            bright=(.55+.24*top)*(1-.63*smooth((v-.60)*2.1))
            wear=1-smooth(v*5.7)
            bright += .27*wear
            if chart["label"]=="keel":
                bright+=.15*np.cos(14*np.pi*u+.42*macro)
            else:
                bright-=.39*np.exp(-((v-.31)**2/.046))*smooth((top-.52)*2.)
                bright+=.24*np.exp(-((top-.25)**2/.042))
        lamina=np.sin(2*np.pi*(37*u+.31*macro+.08*patch+v*.63))
        surface=bright+.111*flakes+.119*streak+.04*lamina
        edge_zone=smooth(2.8*(surface-.83))
        chips=smooth(3.9*(-flakes-.60+wear*.20))
        col=mix(root,ivory,smooth(surface))
        col=mix(col,edge,edge_zone*.73)
        col*= (1+.055*flakes+.022*streak-.108*chips)[...,None]
        height+=.22*streak-.68*chips+.098*burr+.11*lamina
        rough=.62+.052*flakes+.14*chips-.075*wear
        ao=.978-.08*chips
    else:
        hide,shadow=rgb(look[kind]),rgb(look["shadow"])
        # Fine interlocking furrows and broad creases, darker at the stretched ends.
        wave=2*np.pi*(y/23+.54*np.sin(2*np.pi*u*3+2*v)+.25*macro+.083*patch)
        lines=np.exp(-5.4*(1+np.cos(wave)))
        folds=lines*(.66+.23*np.sin(2*np.pi*u*2))+smooth((.83-tint)*8)
        pits=smooth((-burr-.81)*2.4)
        albedo=.94+.15*flakes-.235*folds+.03*tooth
        col=mix(shadow,hide,np.clip(albedo,.1,1.3))
        col+=np.maximum(0.,patch)[...,None]*np.array([3.,2.,.8])
        if kind=="back":
            col=mix(col,np.broadcast_to(rgb(look["hide"]),col.shape),.42*(1-np.cos(2*np.pi*u)))
        if kind=="nail":
            col*=.83+.24*(1-v[...,None])
        height+=-.54*folds+.161*burr+.041*tooth-.118*pits
        rough=.774+.055*flakes+.048*folds
        ao=.962-.125*folds-.049*pits
    col*=tint[...,None]
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*.5
    dy=np.gradient(height,axis=0)
    normal=np.stack([-dx,dy,np.ones_like(dy)],-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    orm=np.stack([ao,rough,np.zeros_like(ao)],-1)
    for tex in (col,127.5*(1+normal),orm*255):
        yield np.pad(np.clip(np.round(tex),0,255).astype("uint8"),((pad,pad),(pad,pad),(0,0)),mode="edge")


def texture(mesh, look, out):
    rng=np.random.default_rng(look["seed"])
    size=look["side"]
    atlas={name:np.full((size,size,3),bg,np.uint8) for name,bg in
           [("BaseColor",(68,47,38)),("Normal",(128,128,255)),("ORM",(255,190,0))]}
    occupied=np.zeros((size,size),bool)
    for c in mesh.charts:
        x,y,w,h,p=c["tile"]
        region=np.s_[y-p:y+h+p,x-p:x+w+p]
        if occupied[region].any():
            raise ValueError("atlas overlap")
        occupied[region]=True
        for canvas,pixels in zip(atlas.values(),paint_chart(c,look,rng),strict=True):
            canvas[region]=pixels
    for name,pixels in atlas.items():
        Image.fromarray(pixels).save(out/(name+".png"),compress_level=3)
    return float(occupied.mean())
