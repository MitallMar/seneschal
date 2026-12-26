"""Short warm-ash coat, teardrop cheek bands and a tapered bare tail on the approved F02 v02."""
from pathlib import Path
import numpy as np
import sys,time
sys.path.insert(0,str(Path(__file__).parent))
from coat import *
def paint(xyz,pig,tag,names):
    valid=(tag>0)
    idx=tag[valid]
    v=xyz[valid]
    c=srgb(pig[valid])
    x,z,y=v.T;y=-y
    rng=np.random.default_rng(625110)
    def group(*starts):return np.isin(idx,[i for i,s in enumerate(names) if s and s.startswith(starts)])
    def color(code):return np.array(list(bytes.fromhex(code)),np.float32)/255
    body=group('coat')
    face=body&(y<-.12)
    ears=group('ear.')
    eyes=group('eye.','catchlight.')
    legs=group('shoulder.','haunch.','upper.','lower.')
    paws=group('pad.','heel.','toe.')
    tip=group('incisor.')
    whiskers=group('whisker.')
    tail=group('tail')
    nose=group('nose')
    outside=group('haunch.','shoulder.')
    bare=smooth((y-.444)/.049)*tail
    fur=(body|legs|tail).astype('f4')*(1-bare)
    a=np.abs(x)
    n0=noise(rng,x,y,z,18.)
    n1=noise(rng,x,y,z,57.)
    n2=noise(rng,x,y,z,187.)
    grain=noise(rng,x,y,z,539.)
    # Position field steered from muzzle over cheek, then along back and down the haunch.
    muzzle=1-smooth((y+.25)/.17)
    slope=.071*smooth((y+.301)/.174)-.043*smooth((y-.178)/.121)
    fillet=.115+.073*smooth((y+.283)/.14)
    cheek=(1-smooth((np.abs(z-fillet)-.010)/.032))*smooth((-.117-y)/.059)*smooth((a-.006)/.026)*body
    cheek_edge=smooth((-.08-y)/.085)*smooth((a-.02)/.053)*body
    warp_z=z-slope+.006*np.sin(23*y+6*x)+.00085*n0+.00036*n1
    warp_x=x*(1-.35*muzzle)+.004*np.sin(13*y+21*z)+.00083*n0+.00031*n1
    u=warp_x
    t=y+.0015*n0
    w=warp_z
    # Longer fibres follow the rump and upper sleeves downward. Keep the underlying mesh smooth.
    u=np.where(legs,x+.13*z+.0008*n0,u)
    t=np.where(legs,-z,t)
    w=np.where(legs,y+.29*z+.10*x+.0009*n0+.001*n1,w)
    # Tail axis in metres from the source sculpt.
    u=np.where(tail,x-.51*smooth((y-.27)/.40)*.32+.001*n0,u)
    w=np.where(tail,z+.36*y+.001*n0,w)
    stroke=noise(rng,u,t*.102,w,716.)
    under=noise(rng,u*.92,t*.133,w,317.)
    hair=noise(rng,u,t*.091,w,1125.)
    tufts=smooth((stroke+.39*under+.22*hair-.38)*2.5)
    pale=smooth((stroke+.30*hair-.63)*2.5)
    whorls=.017*n0+.012*n1+.010*n2
    coatvariation=(.030*under+.045*stroke+.028*hair+.039*tufts+.032*pale+whorls)*fur
    crown=smooth((z-.161)/.13)
    ash=color('9c8a77')+(color('887765')-color('9c8a77'))*crown[:,None]
    ash+=(color('d7b086')-ash)*smooth((.143-z)/.076)[:,None]
    spine=(1-smooth((a-.006)/.046))*smooth((z-.235)/.045)*body
    ash-=.044*spine[:,None]
    eye_mask=np.exp(-(((a-.063)/.022)**2+((y+.241)/.027)**2+((z-.219)/.025)**2))*body
    ash-=.127*eye_mask[:,None]
    local_tone=(.074+.014*n0)*smooth((-.096-y)/.106)*body*(1-.95*cheek)
    ash-=local_tone[:,None]
    ash+=(color('ffe5ae')-ash)*(.97*cheek+.022*cheek_edge)[:,None]
    col=c.copy()
    col[body]=(.76*ash+.24*c)[body]
    col[legs]=(.72*ash+.28*c)[legs]
    # Preserve paws and interdigital shadows, and warm the ear rim in grazing light.
    col[legs]-=.069*(1-smooth((z[legs]-.04)/.065))[:,None]
    col[paws]=c[paws]*1.09
    col[ears]=c[ears]*1.12+.018*n1[ears,None]+.013*grain[ears,None]
    col[whiskers]=c[whiskers]*1.34
    col[tip]=c[tip]*1.05
    col[nose]=c[nose]*1.09
    # Bare end: subdued, irregular transverse microfolds, fine pitting, no hair.
    station=y*.90+x*.43
    wrinkles=(.5+.5*np.cos(2*np.pi*(station/.00465+.10*n1+.057*n2)))**3
    tailh=color('8d7b6c')+.035*n0[:,None]+.025*n1[:,None]
    roses=(color('c38d77')+.024*n2[:,None]-.071*wrinkles[:,None]+.015*grain[:,None])
    col[tail]=(tailh+(roses-tailh)*bare[:,None])[tail]
    heel=group('heel.')
    col[heel]=(.48*c+.52*color('aa846b')+.043*stroke[:,None])[heel]
    soft=smooth((-.22-y)/.115)*body
    col+=(coatvariation*(1-.4*soft))[:,None]
    rough=np.clip(.78+.018*n1+.045*stroke+.035*grain-.163*bare-.092*paws-.15*tip-.10*ears,.43,.915)
    rough[eyes]=.215;rough[nose]=.51
    height=np.zeros(tag.shape,'f4')
    height[valid]=fur*(.000086*under+.000094*stroke+.000035*hair+.000054*tufts+.00002*n2)+bare*(.000036*grain-.000089*wrinkles)+.000016*grain*(ears|paws)
    normal=np.zeros_like(pig)
    for axis,sign in [(1,-1),(0,1)]:
        before=np.roll(xyz,1,axis)
        after=np.roll(xyz,-1,axis)
        same=(np.roll(tag,1,axis)==tag)&(np.roll(tag,-1,axis)==tag)
        distance=np.sqrt(np.sum((after-before)**2,axis=2))
        deriv=(np.roll(height,-1,axis)-np.roll(height,1,axis))/np.maximum(distance,1e-6)
        normal[:,:,1-axis]=np.where(same,sign*np.clip(deriv,-.29,.29),0.)
    normal[:,:,2]=1.
    nn=normal[valid];nn/=np.linalg.norm(nn,axis=1)[:,None]
    orm=np.ones((len(nn),3),'f4');orm[:,1]=rough;orm[:,2]=0
    stats={}
    for key,sel in [('cheek',cheek>.64),('back',body&(z>.234)&(y>-.12)),('whole_coat',body),('tail_end',bare>.8),('whisker',whiskers),('incisors',tip)]:
        stats[key]=dict(texels=int(sel.sum()),original_median_rgb=np.median(c[sel]*255,axis=0).tolist(),median_rgb=np.median(saturate(col[sel])*255,axis=0).tolist())
    return saturate(col),orm,nn*.5+.5,stats
def build(d):
    start=time.monotonic()
    assert not (root/'00-stage/STOP.md').exists()
    approval=root/'90-review/F02/UV-v02.md'
    assert 'принято' in approval.read_text(encoding='utf-8-sig').splitlines()[0].lower()
    d.mkdir(exist_ok=False,parents=True)
    xyz,pig,tag,names=fields(glb(model))
    valid=tag>0
    col,orm,normal,stats=paint(xyz,pig,tag,names)
    nearest=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    for data,filename in [(col,'BaseColor.png'),(orm,'ORM.png'),(normal,'Normal.png')]:padded(d,tag,valid,nearest,data,filename)
    result=variant(d)
    result.update(seconds=round(time.monotonic()-start,2),painted_pixels=int(valid.sum()),islands=len(names)-1,palette=stats,atlas=sha(source/'atlas.json'),art={p.name:sha(p) for p in art.glob('*.png')},approval=sha(approval))
    print(result)
    save(d/'proof.json',result)
if __name__=='__main__':build(Path(sys.argv[1]))
