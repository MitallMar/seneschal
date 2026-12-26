"""F03 wet slate over the accepted topology and its own atlas."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from coat import *
def paint(xyz,pig,tag,names):
    valid=(tag>0)
    idx=tag[valid]
    v=xyz[valid]
    c=srgb(pig[valid])
    x,z,y=v.T;y=-y
    rng=np.random.default_rng(20261226)
    def group(*starts):return np.isin(idx,[i for i,s in enumerate(names) if s and s.startswith(starts)])
    shield=group('shield')
    eyes=group('eye.','iris.','pupil.','glint.')
    joint=group('ankle.','knee.','socket.','elbow.','carpus.','pivot.')
    claw=group('palm.R','finger.R')
    accent=group('inclusion','posterior')
    sx=x*.87-y*.33
    sy=x*.28+y*.98
    macro=noise(rng,sx,sy*1.65,z,9.)
    stria=noise(rng,sx,sy*3.1,z*1.4,29.)
    middle=noise(rng,sx,sy,z,53.)
    grain=noise(rng,x,y,z,196.)
    sand=noise(rng,x,y,z,439.)
    chips=smooth((grain+middle*.4+.26*stria-.85)*2.1)
    planes=noise(rng,sx,sy*1.5,z,16.)
    radial=np.sqrt((x/.435)**2+(y/.316)**2)
    course=radial+.027*stria+.05*macro
    ridge=np.exp(-((course-.87)/.022)**2)*smooth((middle+1.6)*.5)
    sharp=np.exp(-((course-.75)/.014)**2)*smooth((stria+.3)*.65)
    border=smooth((radial-.9)*12)*smooth((z-.245)*50)
    broad=smooth(2*(macro*.48+.26*stria+planes*.65))
    flake=smooth((middle*.62+grain*.25+sand*.23-.48)*3.3)
    s=np.where(shield,1.,.5).astype('f4')
    s[eyes]=0
    s[joint]=.23;s[claw]=.72;s[accent]=.37
    mottling=.075*macro+.064*planes+.065*stria+.061*middle+.050*grain+.044*sand
    mult=1+s*mottling
    col=c*mult[:,None]
    # Cold greenschist with ochre wear and dark growth bands.
    soot=shield*(1-.78*border)*smooth((z-.255)*15)*(.53+.33*broad)
    slate=np.array([.29,.365,.36],'f4')*mult[:,None]+.025*middle[:,None]
    col+=(slate-col)*soot[:,None]
    col+=(np.array([.79,.713,.528],'f4')-col)*(shield*border*(.61+.13*grain))[:,None]
    col+=(np.array([.798,.72,.56],'f4')-col)*(s*(.19*chips+.11*flake)+shield*ridge*.40)[:,None]
    col*=1-(shield*sharp*.23+s*.067*smooth((-.94-grain+.22*middle)*3))[:,None]
    upper=group('palm.R');lower=group('finger.R');wrist=group('wrist.R')
    var=(.031*planes+.019*stria+.018*grain)
    wet_rock=np.array([.342,.408,.383],'f4')+var[:,None]
    col[upper|wrist]=(.66*wet_rock+.34*col)[upper|wrist]
    amber=np.array([.878,.759,.484],'f4')+var[:,None]
    col[lower]=(.33*col+.67*amber)[lower]
    col[accent]=(.63*col+.37*amber)[accent]
    leg=group('propus.','merus.','arm.','palm.L','tip.','finger.L')
    col[leg]=(.69*col+.31*wet_rock)[leg]
    band=np.exp(-((course-.944)/.037)**2)*smooth((z-.235)*25)*shield
    col+=(np.array([.847,.782,.582],'f4')-col)*(band*(.63+.14*grain))[:,None]
    streak=shield*smooth((z-.298)*16)*np.exp(-((sy+.012*stria+.024*macro-.137)/.007)**2)
    col+=(np.array([.584,.652,.534],'f4')-col)*(.42*streak)[:,None]
    col[eyes]=c[eyes]
    col[joint]=col[joint]*.81
    rough=np.clip(.61+.048*stria+.039*sand-.058*flake-.14*claw-.134*shield-.099*shield*border+.08*joint,.32,.82)
    rough[eyes]=.22
    # Height in metres. The displaced surface is evaluated at texel centres and converted to tangent-space normals.
    h=s*(.00068*macro+.00039*planes+.00033*stria+.00026*middle+.000115*grain+.000065*sand+.00018*chips)
    h+=shield*(.00065*ridge-.0009*sharp)
    height=np.zeros(tag.shape,'f4')
    height[valid]=h
    normal=np.zeros_like(pig)
    for axis,sign in [(1,-1),(0,1)]:
        before=np.roll(xyz,1,axis)
        after=np.roll(xyz,-1,axis)
        same=(np.roll(tag,1,axis)==tag)&(np.roll(tag,-1,axis)==tag)
        distance=np.sqrt(np.sum((after-before)**2,axis=2))
        deriv=(np.roll(height,-1,axis)-np.roll(height,1,axis))/np.maximum(distance,1e-6)
        normal[:,:,1-axis]=np.where(same,sign*np.clip(deriv,-.48,.48),0.)
    normal[:,:,2]=1.
    nn=normal[valid]
    nn/=np.linalg.norm(nn,axis=1)[:,None]
    orm=np.ones((len(nn),3),'f4');orm[:,1]=rough;orm[:,2]=0
    return saturate(col),orm,nn*.5+.5
def build(d):
    start=time.monotonic()
    assert not (root/'00-stage/STOP.md').exists()
    approval=root/'90-review/F03/UV-v01.md'
    assert 'принято' in approval.read_text(encoding='utf-8-sig').splitlines()[0].lower()
    d.mkdir(exist_ok=False,parents=True)
    xyz,pig,tag,names=fields(glb(model))
    valid=tag>0
    col,orm,normal=paint(xyz,pig,tag,names)
    nearest=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    for data,filename in [(col,'BaseColor.png'),(orm,'ORM.png'),(normal,'Normal.png')]:padded(d,tag,valid,nearest,data,filename)
    result=variant(d)
    result.update(seconds=round(time.monotonic()-start,2),painted_pixels=int(valid.sum()),islands=len(names)-1,shell_pixels=int(np.isin(tag,[1,2]).sum()),approval=sha(approval),art={p.name:sha(p) for p in art.glob('*.png')},atlas=sha(source/'atlas.json'))
    print(result)
    save(d/'proof.json',result)
if __name__=='__main__':build(Path(sys.argv[1]))
