"""Small original material tiles, no external image sources. Dimensions in metres through UV."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from pathlib import Path
import math,sys,hashlib,json
dest=Path(sys.argv[1])
dest.mkdir(parents=True,exist_ok=False)
rng=np.random.default_rng(26_12_2026)
n=512
y,x=np.indices((n,n),dtype='f4')/n
T=math.tau
def field(nx,ny,q=x,v=y):
    a=rng.standard_normal((ny,nx),dtype=np.float32)
    return ndi.map_coordinates(a,[v*ny,q*nx],order=3,mode='grid-wrap')
def rgb(hex):return np.array(list(bytes.fromhex(hex)),dtype='f4')
def blend(a,b,t):return a+(b-a)*t[:,:,None]
def save(name,col,height,rough,amount,metal=None):
    deriv=[(np.roll(height,-1,k)-np.roll(height,1,k))*.5 for k in (1,0)]
    normal=np.stack([-amount*deriv[0],amount*deriv[1],np.ones_like(x)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[:,:,None]
    orm=np.stack([np.ones_like(x),np.clip(rough,.21,.97),np.zeros_like(x) if metal is None else metal],axis=-1)
    for suffix,data in [('Color',col),('Normal',(normal*.5+.5)*255),('ORM',orm*255)]:
        Image.fromarray(np.uint8(np.clip(data,0,255))).save(dest/(name+'_'+suffix+'.png'))
def wood():
    warp=.008*field(3,5)+.0018*field(11,13)+.003*np.sin(T*(4*x+1*y))
    knot=np.zeros_like(x)
    for cx,cy,r in ((.22,.58,.055),(.68,.76,.032),(.46,.19,.038),(.82,.31,.026)):
        dx=x-cx;dy=y-cy
        d=np.sqrt((dx*.54)**2+dy**2)
        warp-=dy*np.exp(-(d/(r*1.35))**2)*.94
        knot+=np.exp(-(d/(r*.52))**2)*(.73+.12*np.cos(230*d))
    w=y+warp
    high=field(17,223,x,w)
    fibers=field(8,83,x,w)
    wide=field(3,16,x,w)
    stripe=np.maximum(0,np.cos(T*(37*w+.13*fibers+.56*wide)))**3.8
    split=np.clip((field(12,191,x,w)-1.4)*1.3,0,1)
    grain=rng.standard_normal(x.shape)
    v=np.clip(.5+.109*wide+.073*fibers+.065*high-.15*stripe-.38*split-.5*knot+.025*grain,.03,.98)
    height=.32*high+.7*fibers-.66*stripe-2.7*split-knot+grain*.08
    save('Oak',blend(rgb('503526'),rgb('bf945e'),v),height,.77-.103*v+.022*grain,.19)
    center=np.sqrt(((x-.39)*.9)**2+(y-.61)**2)+field(7,7)*.006
    rings=np.maximum(0,np.sin(168*center))**4
    end=np.clip(.47+.076*field(13,13)-.19*rings+.049*grain,0,1)
    save('End',blend(rgb('64442e'),rgb('b59565'),end),end*1.8,.788+.023*grain,.5)
    dent=field(20,25)+.38*field(84,98)+.18*grain
    rust=np.clip((field(5,5)+.3*dent-.75)*.83,0,1)
    steel=blend(rgb('332f2c'),rgb('6a716c'),np.clip(.46+.13*dent,0,1))
    save('Iron',blend(steel,rgb('72442c'),rust*.82),dent,.49+.27*rust+.045*dent,.145,.83-.62*rust)
    thread=(np.sin(x*64*T)*np.cos(y*62*T)+.65*np.cos(x*128*T)+.65*np.cos(y*124*T))
    weave=np.clip(.62+thread*.09+.06*field(13,15)+.04*grain,0,1)
    save('Canvas',blend(rgb('72604c'),rgb('cab89a'),weave),thread,.862+.013*grain,.12)
    save('Blanket',blend(rgb('374c4b'),rgb('738c82'),weave),thread,.842+.018*grain,.12)
    copper=np.clip(.52+.06*dent+.045*grain+.074*field(8,8),0,1)
    patina=np.clip((field(6,7)+.4*dent-1.2)*.7,0,1)
    save('Copper',blend(blend(rgb('664124'),rgb('dfaa57'),copper),rgb('537168'),patina),dent,.44+.29*patina+.04*dent,.102,.81-.57*patina)
wood()
with (dest/'sources.json').open('x') as out:json.dump({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.glob('*.png')},out,indent=2)
print('Original tiles',len(list(dest.glob('*.png'))))
