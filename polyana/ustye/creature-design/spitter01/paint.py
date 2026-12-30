"""Generate stable UV-space paint, tangent normals and roughness/occlusion fields."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cv2 as cv
import numpy as np
from shape import ATLAS
cv.setNumThreads(3)
T=np.float32(2*np.pi)
def clip(a):return np.clip(a,0.,1.)
def smooth(a):
    t=clip(a)
    return t*t*(3-2*t)
def patch(kind,W,H,id):
    rng=np.random.default_rng(6254+id*71)
    u,v=np.meshgrid(np.linspace(0,1,W,endpoint=False,dtype='f'),np.linspace(0,1,H,dtype='f'))
    a=u*T
    def noise(x,y,tilt=0,dist=0):
        tmp=rng.normal(size=(y,x)).astype('f')
        return cv.remap(tmp,np.mod(u+tilt*v+dist,1)*x,v*(y-1)+.022,
                        interpolation=cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    def stain(freq=1.):
        return sum(weight*noise(max(3,int(x*freq)),max(4,int(x*freq*H/W))) for x,weight in [(10,.56),(24,.32),(65,.22),(105,.15),(250,.115)])
    def colour(code):return np.array(list(bytes.fromhex(code)),dtype='f')
    def mix(x,y,w):
        if isinstance(x,str):x=colour(x)
        if isinstance(y,str):y=colour(y)
        return x+(y-x)*clip(w)[...,None]
    def paint(low,mid,high,t):
        return mix(mix(low,mid,t*2),high,2*t-1)
    mottled=stain()
    grain=stain(3.)
    fine=noise(W//2,H//2)
    specks=noise(int(W/3.3),int(H/3.3))
    cracks=np.zeros_like(u)
    scour=np.zeros_like(u)
    if kind=='body':
        # Spiral skin fibres and longitudinal muscle sheaths run across the joint.
        s=.175+(v-.167)*1.6/.817
        phi=a-1.42*np.sin(s/1.75*3.2-.128)-1.12*s/1.75
        lobes=np.sin(5*phi+.38*np.cos(3*a-.7*s))
        strand=noise(62,23,dist=(phi-a)/T+.004*mottled)
        line=noise(203,48,dist=(phi-a)/T+.002*grain)
        flex=smooth((-np.sin(a)+.21)/.91)*smooth((s-.78)/.18)*smooth((1.70-s)/.24)
        creases=np.sin(s*50+np.sin(2*a+4*s)+.6*np.sin(a*5))
        relief=.17*lobes+.26*mottled+.19*grain+.075*strand+.05*line+.026*fine+.10*flex*creases
        albedo=paint('472d29','826356','d6b78f',.55+.1*lobes+.102*mottled+.081*grain+.092*strand+.083*line+.11*flex*creases)
        border=smooth((v-.909)*14)*(.86+.14*mottled)
        albedo=mix(albedo,'d09e7c',border*.45)
        dust=smooth(.52*mottled+.43*grain-.42)
        albedo=mix(albedo,'c9ab7f',dust*.47)
        ao=.78+.20*smooth((v-.018)/.13)+.085*lobes-.17*flex*(.48-.5*creases)
        albedo*= (.69+.31*smooth((v-.018)/.13))[...,None]
        rough=.66+.061*grain-.035*strand
        strength=1.70
    elif kind=='sac':
        # Velvet streaks go from the pinned seam toward the rounded free pole.
        warp=.034*np.sin(5*v+np.sin(3*a))+.017*np.sin(4*a+v*5)+.003*grain
        b=noise(49,8,dist=warp)
        lines=noise(210,24,dist=warp*.82+.002*b)
        strand=noise(355,42,dist=warp+.001*mottled)
        muscle=np.cos(a*7-.72+1.6*v+.12*np.sin(5*a))
        veins=clip(1-np.abs(noise(13,6,dist=.02*grain))*18)
        hue=.48+.083*muscle+.048*mottled+.042*grain+.068*b+.072*lines+.054*strand
        hue-=.075*veins+.13*smooth((.31-v)*4)+.065*smooth((v-.74)*4)
        albedo=paint('440e20','932a39','e78478',hue)
        ao=.6+.4*smooth(v*4)
        rough=.493+.03*lines-.04*grain
        relief=.068*b+.041*lines+.023*strand+.034*fine+.066*grain+.05*veins
        strength=1.38
    elif kind in ('sheath','armor','edge'):
        # Weathered, streaked keratin. Thin crevices come from narrow isolines.
        waves=.037*np.sin(8*v+3*a)+.019*np.sin(7*a-3*v)+.012*mottled
        lines=noise(64,11,dist=waves)
        fil=noise(224,34,dist=.83*waves)
        scrape=noise(8,77,dist=.017*grain)
        face=stain(.62)
        if kind=='sheath':
            band=.72+.13*mottled+.10*grain
            keratin=smooth((v-.12-.046*grain)*6)*smooth((.872-v)*8)
            crest=np.sin(v*T*16+np.sin(7*a)*2+grain*.7)
            stain2=.16*np.sin(v*T*2.-.8)+.072*crest
            ao=.5+.5*keratin
            osso=clip(.51+.14*face+.077*fil+.09*grain+.072*lines+.38*stain2+.14*v)
            albedo=mix(paint('56322b','926c56','bda38b',.4+.12*mottled),paint('866044','c59f78','f2ddaf',osso),keratin)
            relief=.17*crest+.19*face+.09*fil+.032*fine+.14*grain
        else:
            edge=smooth(12*np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))+.18*grain)
            base=.49+.085*lines+.052*fil+.09*grain+.19*face+.038*scrape+.14*(1-edge)
            albedo=paint('755139','c4a47f','f5e1b5',base)
            relief=.19*face+.063*fil+.124*grain+.06*lines+.031*scrape+.039*fine
            ao=.79+.2*edge
        stone=noise(11,6,dist=.028*mottled)
        cracks=clip(1-np.abs(stone)*26)*smooth(grain+.56*face+.08)
        chips=clip((specks+grain*.5-1.12)*2.)
        relief-=.3*cracks+.089*chips
        albedo*= (1-.55*cracks-.19*chips)[...,None]
        rough=.67+.057*grain+.021*lines
        strength=1.6
    elif kind=='throat':
        ridge=np.sin(a*12+v*2.7+.3*np.sin(2*a))
        strands=noise(116,10,dist=.008*grain)
        rim=paint('713f37','bd866a','ebc59c',.53+.16*mottled+.093*grain+.063*strands)
        blood=paint('2b0c1e','782232','be5350',.46+.085*mottled+.11*ridge+.067*strands+.04*grain)
        albedo=mix(rim,blood,smooth((v-.182+.016*grain)*8.))
        ao=.99-.8*smooth((v-.45)*2)
        albedo*= (1-.91*smooth((v-.38)/.62))[...,None]
        rough=.56-.19*smooth((v-.10)*6)+.02*grain
        relief=.09*ridge+.15*grain+.052*strands+.027*fine
        strength=.9
    else:
        albedo=paint('693b31','c99772','ffe6ba',.4+.79*v+.06*grain)
        relief=grain*.037+.014*fine
        ao=.64+.36*v
        rough=.64-.22*v+.042*grain;strength=.6
    # Finite differencing a height field in tangent space. One texel on either side.
    height=cv.GaussianBlur(relief.astype('f'),(3,3),.52)
    nx=(np.roll(height,1,1)-np.roll(height,-1,1))*strength
    ny=(np.roll(height,1,0)-np.roll(height,-1,0))*strength
    normal=np.stack([nx,ny,np.ones_like(ny)],-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    orm=np.stack([clip(ao),clip(rough),np.zeros_like(u)],-1)
    return [np.rint(x).clip(0,255).astype('uint8') for x in [albedo,(normal+1)*127.5,orm*255]]
def run(folder,lite=False):
    folder.mkdir(exist_ok=False)
    images=[np.zeros((2048,2048,3),dtype='uint8') for _ in range(3)]
    for id,(name,(x,y,a,b)) in enumerate(ATLAS.items()):
        patches=patch(name,a-x-18,b-y-18,id)
        for img,tile in zip(images,patches):
            padded=np.pad(np.pad(tile,((0,0),(9,9),(0,0)),mode='wrap'),((9,9),(0,0),(0,0)),mode='edge')
            img[y:b,x:a]=padded
    for img,name in zip(images,['Hide','Relief','ORM']):
        if lite:
            img=cv.resize(img,(1024,1024),interpolation=cv.INTER_AREA)
            if name=='Relief':
                n=img.astype('f')-127.5
                img=np.clip(127.5+127.5*n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.001),0,255).astype('uint8')
        ok,raw=cv.imencode('.png',img[::-1,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,6])
        assert ok
        raw.tofile(folder/(name+'.png'))
if __name__=='__main__':run(Path(sys.argv[1])/sys.argv[2],'lite' in sys.argv)
