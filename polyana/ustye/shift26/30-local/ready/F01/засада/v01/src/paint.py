"""Detachable dry talus pigmentation for F01 v02. The unit mesh stays untouched. Adult parent scale 1.5."""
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
    rng=np.random.default_rng(625127)
    def group(*starts):return np.isin(idx,[i for i,s in enumerate(names) if s and s.startswith(starts)])
    def color(code):return np.array(list(bytes.fromhex(code)),np.float32)/255
    def mix(a,b,t):return a+(b-a)*t[:,None]
    sy,sx=np.where(valid)
    patches=load(source/'atlas.json')
    boxes=np.asarray([[0,0,1,1]]+[e['box_uv'] for e in patches],np.float32)
    turns=np.asarray([False]+[e['turn'] for e in patches])[idx]
    iu=(sx.astype('f4')+.5)/N;iv=1-(sy.astype('f4')+.5)/N
    u0=(iu-boxes[idx,0])/boxes[idx,2];v0=(iv-boxes[idx,1])/boxes[idx,3]
    u=np.where(turns,1-v0,u0);t=np.where(turns,u0,v0)
    shield=group('shield')
    eyes=group('eye.','iris.','pupil.','glint.')
    joint=group('ankle.','knee.','socket.','elbow.','carpus.')
    palm=group('palm.R');finger=group('finger.R');teeth=group('tooth.')
    accent=group('inclusion')
    slate=color('635c58');warm=color('857465');bedding=color('716962')
    basalt=color('534942');fossil=color('a69279');calcite=color('bca78d');green=color('636b65')
    # The reference G03 plates have a sub-horizontal seam and irregular, angled cap fragments.
    # Baked in rest coordinates so each joint keeps its own surface during the reveal.
    X=x*1.5;Y=y*1.5;H=z*1.5
    macro=noise(rng,X,Y,H,6.1)
    chip=noise(rng,X,Y,H,17.)
    flake=noise(rng,X,Y*1.19,H,49.)
    grain=noise(rng,X,Y,H,141.)
    sand=noise(rng,X,Y,H,279.)
    # Broken horizontal beds; jumps and sloping plate boundaries create isolated facets.
    block=np.floor((X+.15*Y-.37*H+.018*chip)*5.2)
    jump=.042*np.sin(4.14*block)+.014*np.cos(1.45*block)
    h=Y*.87+.135*X-.52*H+.035*macro+.011*chip+.004*flake+jump+.216
    bed=h/.31+.035*np.sin(X*13.8)
    f=bed-np.floor(bed)
    lamina=np.exp(-((f-.385)/.063)**2)
    crack=np.exp(-((f-.548)/.019)**2)
    band=smooth((f-.14)/.038)*smooth((.39-f)/.064)
    mask=smooth((.90+.7*chip+.52*macro)*1.25)
    stripe=band*mask
    top=group('shield_top')
    terrace=np.floor((X*.91+Y*.23+.011*chip)*6.13)
    fracture=np.floor((Y-.29*X+.048*macro+.023*chip)*7.4)
    variation=np.sin(18.716*terrace+11.73*fracture)
    side=smooth((.42*variation+.31*chip+.61*macro+.53))
    col=mix(slate,warm,side)
    col=mix(col,bedding,.35+.21*variation)
    col=mix(col,green,.37*smooth((-chip+.41*variation-.27)*1.3))
    col=mix(col,basalt,.70*stripe)
    col=mix(col,fossil,.52*lamina*mask)
    col=mix(col,basalt,.64*crack)
    fine=np.sin((H*.48+X*.134)*160+grain*3.1)
    col+=(.019*fine+.024*flake+.018*grain+.014*sand+.013*chip)[:,None]
    shards=smooth((.61*flake+.32*grain+.24*chip-.62)*2.6)
    col=mix(col,calcite,.42*shards)
    col[joint]=(.69*col+.31*basalt)[joint]
    col[accent]=(.25*col+.75*fossil+(.044*chip+.021*flake)[:,None])[accent]
    col[eyes]=(.71*c+.29*basalt)[eyes]
    # The author's tube has 12 sectors. Positive sine is the top of a jaw.
    up=np.sin(2*np.pi*u)
    active=smooth((t-.302+.031*chip)/.112)*smooth((1.04-t)/.097)
    edge=.045*flake+.067*chip
    interior=palm*smooth((up-.30+edge)/.19)+finger*smooth((-up-.27+edge)/.20)
    reveal=saturate(active*interior)
    reveal[teeth]=.94
    visible_when_open=np.load(mine/'work/ambush/positions/inner.npy')[valid]
    reveal*=.078+.922*visible_when_open
    yellow=mix(color('cc641d'),color('f4af42'),smooth(.66+.39*chip+.13*grain))
    yellow=mix(yellow,color('ffd078'),.48*shards)
    yellow[teeth]=(.62*yellow+.38*color('f8c575'))[teeth]
    col=mix(col,yellow,reveal)
    rough=np.clip(.81+.048*grain-.059*shards+.035*chip-.21*reveal,.49,.95)
    rough[eyes]=.51
    height=np.zeros(tag.shape,'f4')
    h=.00062*chip+.00033*flake+.00009*grain+.000062*sand+.00021*shards+.00039*lamina-.00072*crack-.00034*band
    h[eyes]=0
    height[valid]=h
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
    for key,sel in [('shield',shield),('bands',stripe>.65),('joints',joint),('inclusions',accent),('jaw_inside',reveal>.8),('jaw_outside',(palm|finger)&(reveal<.02))]:
        stats[key]=dict(texels=int(sel.sum()),original_median_rgb=np.median(c[sel]*255,axis=0).tolist(),median_rgb=np.median(saturate(col[sel])*255,axis=0).tolist())
    return saturate(col),orm,nn*.5+.5,stats
def build(d):
    start=time.monotonic()
    assert not (root/'00-stage/STOP.md').exists()
    approval=root/'90-review/F01/движение-v02.md'
    assert 'принято' in approval.read_text(encoding='utf-8-sig').splitlines()[0].lower()
    d.mkdir(exist_ok=False,parents=True)
    xyz,pig,tag,names=fields(glb(model))
    valid=tag>0
    col,orm,normal,stats=paint(xyz,pig,tag,names)
    nearest=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    for data,filename in [(col,'BaseColor.png'),(orm,'ORM.png'),(normal,'Normal.png')]:padded(d,tag,valid,nearest,data,filename)
    result=variant(d)
    result.update(seconds=round(time.monotonic()-start,2),painted_pixels=int(valid.sum()),islands=len(names)-1,palette=stats,atlas=sha(source/'atlas.json'),art={p.name:sha(p) for p in art.glob('*.png')},approval=sha(approval),G03=sha(root/"00-stage/assets/stone01/G03.glb"),strata=sha(root/"00-stage/Etude/strata.gdshader"),frame=sha(root/"00-stage/frames/setup06/pair_0.png"))
    print(result)
    save(d/'proof.json',result)
if __name__=='__main__':build(Path(sys.argv[1]))
