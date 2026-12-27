"""Object-space dye, compression, hand-painted slip and scuffing. No input photographs."""
import numpy as np
from forms import MATERIALS
from pigment import blend,stripe,wood,paint as first
from equipment.texture import noise,smooth

COLORS={
    'honey':(((195,130,61),(222,171,91),(135,49,26),(85,40,25)),
             ((142,77,43),(176,103,54),(53,92,81),(54,33,24))),
    'estuary':(((132,91,52),(183,138,76),(31,85,92),(48,50,51)),
                ((211,156,82),(232,188,115),(153,55,34),(92,44,31)))
}
BASE={'Iron':(53,61,65),'Steel':(109,131,150),'Brass':(202,145,73),'Linen':(224,170,93),
      'Hide':(111,51,29),'Oak':(83,42,27),'Wrap':(70,36,26)}
MILK=(241,217,165)
def wicker(field,r,low,finish):
    material=finish['palette']
    palettes=COLORS[material]
    base=np.ones((2,*field.shape[:2],4),np.float32)
    orm=np.ones_like(base)
    relief=np.zeros(field.shape[:2],np.float32)
    p=r['pitch']
    w=r['rib']*.5
    R=r['brace']
    for kind,key in enumerate(MATERIALS):
        mask=field[:,:,3]==kind
        if not mask.any():continue
        x,y,z,_,axis,edge,bevel,_,_=field[mask].T
        # Decorative coordinates follow the shifted board. The leather grip stays at zero.
        z=z+(r['drop']*r['height'] if key in ('Char','Edge','Lacquer','Iron','Oak','Steel') else 0)
        u=x+.37*y
        v=z-.27*y
        cloudy=noise(.029*u,.021*v)
        grain=noise(.114*u+.7*cloudy,.135*v)
        pore=noise(.73*(x-.35*y),.64*(z+.39*y))
        rough=.58-.066*edge+.043*grain+.026*pore
        metal=.01
        tone=8*cloudy+5*grain+7*pore+26*edge+11*bevel
        h=.07*pore+.075*grain+.22*edge
        if key in ['Iron','Steel','Brass']:
            metal=.71
            rough-=.195
            tone+=11*grain+8*pore+22*edge+8*bevel
            h+=.052*grain-.08*np.maximum(pore-.53,0)
        if key=='Oak':
            tone+=wood(x,z,cloudy)*.73
        if key in ('Char','Edge'):
            ix=np.round(x/p)
            iz=np.round(z/p)
            xg=x-p*ix
            zg=z-p*iz
            over=((ix+iz)%2)==0
            if low:
                weft=(over & (abs(zg)<w)) | (abs(xg)>w)
            else:weft=np.full(x.shape,key=='Char')
            band=np.where(weft,zg,xg)
            row=np.where(weft,iz,ix)
            long=np.where(weft,x,z)
            overpass=np.where(weft,over,~over)
            valley=1-smooth(abs(np.where(weft,xg,zg)),w-.6,p*.5)
            sheen=.43+.53*np.cos(band*np.pi/(2*w))
            light=np.where(overpass,.98,.53)+np.where(overpass,-.18,.19)*(1-valley)
            hue=12*np.sin(row*13.679)+9*noise(long*.012,row*25)
            veins=noise(band*.92+.36*cloudy,long*.032+row*1.72)
            spare=~((abs(xg)<=w)|(abs(zg)<=w))
            tone=tone*.55+7*veins+hue
            h+=.11*veins+.3*sheen
            if low:h+=np.where(spare,-.25,light*.55)
        if key=='Wrap':
            a=np.deg2rad(r['cant'])
            along=z*np.cos(a)-x*np.sin(a)
            run=(along+np.arctan2(y,x*np.cos(a)+z*np.sin(a))*2.35)%14
            seam=stripe(run-7,1.3)*(y>-25)
            tone-=34*seam
            h-=.21*seam
        for alt,palette in enumerate(palettes):
            swatch=BASE.get(key,palette[2])
            c=np.broadcast_to(np.float32(swatch),(len(x),3)).copy()
            if key in ('Char','Edge'):
                c=np.where(weft[:,None],np.float32(palette[0]),np.float32(palette[1]))
                c=c*(light*sheen)[:,None]
                if low:c=blend(c,(52,29,18),spare*.94)
                # Occasional dyed stakes distinguish the two makers at a distance.
                marked=(np.abs(row)==(4 if material=='honey' else 5)) & (~weft if material=='honey' else weft)
                c=blend(c,palette[2],.54*marked)
            if key=='Wrap' and material=='estuary':
                c=blend(c,MILK,(y<-40)*.87)
            if key=='Hide':
                c[:]=palette[3]
            if key=='Lacquer':
                d=np.hypot(x,z)
                theta=np.arctan2(z,x)
                if r['stock']['heart']=='rose@1':
                    c[:]=palette[2]
                    seam=stripe(d/R-.735,.014,.006)*(np.cos(theta*52)>.03)
                    border=stripe(d/R-.875+.045*np.cos(theta*8),.014,.009)
                    c=blend(c,MILK,seam*.98+border*.93)
                    c=blend(c,(45,25,19),1-smooth(d/R,.62,.7))
                else:
                    alpha=z/(r['height']*.5)
                    inside=(abs(x)/R-.14*alpha)
                    c=blend(c,MILK,stripe(inside-.55,.035,.01))
                    c=blend(c,MILK,stripe(inside-.43,.015,.007))
                    c=blend(c,(32,31,29),.4*stripe(inside-.26,.09))
            if key=='Iron' and material=='honey':
                # Twin cuts in the boss, projected on the outer face only.
                u0=x-.54*z
                logo=(stripe(u0-9,3.8)+stripe(u0+9,3.8))*stripe(z,16)*(y<-148)
                c=blend(c,(232,184,106),logo)
            if key=='Steel':
                c=blend(c,(34,64,78) if not alt else (110,58,43),.56*np.ones_like(x))
            if key=='Brass' and alt:
                c=blend(c,(186,189,176),np.full_like(x,.72))
            base[alt,mask,:3]=np.clip((c+tone[:,None]*np.float32([1,.95,.8]))/255,.006,.996)
            orm[alt,mask,1]=np.clip(rough,.23,.87)
            orm[alt,mask,2]=metal
        relief[mask]=h
    a,b=np.gradient(relief)
    normal=np.ones_like(base[0])
    n=normal[:,:,:3]
    n[:]=np.stack((-b,-a,np.ones_like(a)),axis=2)
    n[:]=.5+.5*n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.0001)
    return [(base[k],orm[k],normal) for k in range(2)]

def painter(spec):
    return first if spec['palette']=='river' else lambda field,r,low:wicker(field,r,low,spec)
