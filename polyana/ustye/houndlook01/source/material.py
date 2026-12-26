"""Three paint treatments on the unmodified Hound atlas. No vertex or rig writer."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,json,time
cv.setNumThreads(2)
work=Path(sys.argv[1]);out=Path(sys.argv[2])
samples=Path(__file__).parent.parent/'samples'
base=work/'original/30-surface/v05/maps/2k'
N=2048
def raster(n):
    return np.memmap(work/('atlas%d.f32'%n),'f','r',shape=((896,1536,15) if n else (N,N,15)))
def rgb(path):
    return cv.imread(str(path))[:,:,::-1].astype('f')
def lum(c):return c[...,0]*.299+c[...,1]*.587+c[...,2]*.114
def sat(x):return np.clip(x,0.,1.)
def ramp(a,b,x):
    k=sat((x-a)/(b-a))
    return k*k*(3-2*k)
def bell(x):return np.exp(-x*x)
def vec(x):return np.asarray(x,dtype='f')
def mix(a,b,x):return a+(b-a)*np.asarray(x,dtype='f')[...,None]
def remap(a,x,y,mode=cv.BORDER_REFLECT_101):
    # OpenCV has a 32767-pixel dimension limit.
    n=x.size
    def grid(q):return np.pad(q.astype('f',copy=False),(0,(-n)%1024)).reshape((-1,1024))
    return cv.remap(a,grid(x),grid(y),cv.INTER_LINEAR,borderMode=mode).reshape((-1,)+a.shape[2:])[:n]
def extend(img,mask):
    _,idx=cv.distanceTransformWithLabels((~mask).astype('uint8'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
    return img[mask][idx-1]
def write(name,data):
    z=np.clip(np.rint(data),0,255).astype('uint8')
    assert cv.imwrite(str(name),z[:,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,5])
def swatch(name):
    c=rgb(samples/(name+'.png'))
    g=lum(c)
    if name=='keratin':f=g-cv.GaussianBlur(g,(0,0),12.)
    else:
        # Keep tangent-aligned tufts, suppress decimation and square latent patterns.
        f=cv.GaussianBlur(g,(0,0),4.6,sigmaY=.72)-cv.GaussianBlur(g,(0,0),5.,sigmaY=3.5)
    return np.clip(f/max(1.,np.std(f)),-2.5,2.5)
def grain(seed,a,b):
    n=np.random.default_rng(seed).standard_normal((1024,1024),dtype='f')
    im=cv.GaussianBlur(n,(0,0),a,sigmaY=b)
    return im/np.std(im)
fine=grain(813,5.,.66)
lock=grain(381,8.,1.33)
mottle=grain(97,5.,4.)
def band(x,y):return remap(mottle,x,y,cv.BORDER_WRAP)
def project(name,mode,region,X,Y):
    ink=rgb(samples/(name+'.png'))
    data=raster(mode)
    mat=data[:,:,13].astype(int)
    part=data[:,:,14].astype(int)
    # Reject background, projected eyes/teeth, outlines and unrelated limbs.
    ok=region(mat,part)&((ink.max(2)-ink.min(2))>9)
    keep=cv.erode(ok.astype('uint8'),np.ones((7,7),np.uint8))!=0
    assert keep.sum()>300
    im=extend(ink,keep)
    # A single side projection cannot cover the hidden face of the leg.
    # Blur only extrapolated colour at the border, leaving visible hairs intact.
    edge=cv.GaussianBlur(keep.astype('f'),(0,0),4.)
    im=mix(cv.GaussianBlur(im,(0,0),6.),im,ramp(.48,.97,edge))
    shade=cv.GaussianBlur(lum(im),(0,0),2.5)
    dist=cv.distanceTransform((~keep).astype('uint8'),cv.DIST_L2,3)
    return remap(im,X,Y),remap(lum(im)-shade,X,Y),remap(dist,X,Y)
r=raster(0)
valid=r[:,:,13]>=0
albedo=rgb(base/'albedo.png')
normal=rgb(base/'normal.png')
orm=rgb(base/'orm.png')
_,padding=cv.distanceTransformWithLabels((~valid).astype('uint8'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
padding-=1
data=r[valid]
material=data[:,13].astype('i')
part=data[:,14].astype('i')
bodyal=albedo[valid]
def render(key):
    start=time.monotonic()
    dest=out/key
    dest.mkdir(parents=True,exist_ok=False)
    col=bodyal.copy()
    rough=orm[valid][:,1].copy()
    deep=np.zeros(len(data),dtype='f')
    level=np.ones_like(deep)
    neural=key=='B'
    hybrid=key=='C'
    fur=swatch('rust') if hybrid else None
    nap=swatch('nap') if hybrid else None
    horn=swatch('keratin') if hybrid else None
    stats={}
    for group in range(10):
        ids=np.flatnonzero(part==group)
        x,y,z,nx,ny,nz,u,v,S,T,L,W,K,mat,_=data[ids].T
        p=col[ids]
        value=lum(p)
        clay=rough[ids]
        h=deep[ids];fac=level[ids]
        side=np.sign(x)
        # Work in source loft coordinates, wrapping around each limb. The rest-pose
        # fields make whiskers and strands move with the skin instead of the camera.
        angle=u*(2*np.pi)
        a=band(530*y+210*x+530,440*z+110*x+40)
        b=band(110*y+320+70*x,97*z+55*x+610)
        hairx=L*1470+32*np.cos(angle*2)+7*a
        hairy=(u*1024+15*np.sin(L*14+np.sin(angle)*2)+.9*a+12*b)
        grain1=remap(fine,hairx,hairy,cv.BORDER_WRAP)
        tuft=remap(lock,hairx*.38,hairy-3*a,cv.BORDER_WRAP)
        fiber=grain1*.78+tuft*.48
        if hybrid:
            # One full image wrap is hidden in the underside of an island.
            fx=140+L*1370+21*np.sin(2*angle+L*10)
            fy=120+u*790+11*b+13*np.cos(angle*3+L*8)
            strand=.73*remap(fur,.63*fx,fy*.87)+.33*remap(nap,.54*fx,fy*.79)
            cover=.96-.55*ramp(.45,.85,y) if group==0 else .86
            fiber=.60*fiber+strand*cover
        skin=(mat==0)
        if skin.any():
            leg=group in (1,2)
            torso=group==0
            ear=group==7
            t=skin
            # The source contains broad triangular brush strokes. Retain the larger
            # anatomical modelling, soften the sharpest paint contrast.
            original=mix(p,vec([114,74,68]),.40)
            fluct=np.clip(value-83,-38,46)
            high=ramp(-.26,.71,nz)
            low=ramp(-.02,-.88,nz)
            noise=.014*a+.03*b
            socks=np.zeros_like(z)
            if leg:
                socks=ramp(.39,.12,z+noise*.58)*.84
                high=ramp(.48,.99,z)*.65
                low=.44*ramp(.36,.83,z)*ramp(-.1,-.82,nx*side)
            elif ear:
                high=.92*ramp(.79,.99,z)
                low*=0
            elif not torso:
                high*=.62
                low*=.53
            if torso:
                tail=ramp(-.51,-.72,y)
                high=high*(1-tail*.45)
                low=low*(1-tail*.87)
                socks+=ramp(-.84,-1.13,y)*.84
            if neural:
                sx=767.5-(y+.035)*612
                sy=447.5+(.555-z)*612
                parts=[group] if leg or ear else [0,5,6]
                pred,detail,distance=project('hide',1,lambda mm,pp:(pp==7) if ear else (mm==0)&np.isin(pp,parts),sx,sy)
                confidence=1-ramp(2,29,distance)
                if leg:
                    confidence*=.35+.65*ramp(-.38,.67,nx*side)
                    confidence*=ramp(.098,.258,z+.012*b)
                if torso:
                    confidence*=1-.88*ramp(.918,1.017,y)
                    confidence*=1-.79*bell((y-.86)/.045)*bell((z-.797)/.026)
                    confidence*=1-.43*ramp(.55,.96,abs(nz))
                if torso:
                    # Under the upper arms there is no corresponding visible colour.
                    # Extend the coat from the flank, never project a painted-on leg.
                    under=mix(vec([96,53,35]),vec([48,31,31]),high)
                    under=mix(under,vec([161,117,78]),low*.83)
                    under=mix(under,vec([47,35,34]),ramp(.845,1.06,y))
                    under=mix(under,vec([128,72,48]),ramp(-.55,-.77,y)*.53)
                else:
                    under=mix(vec([116,69,41]),vec([43,30,31]),socks)
                coat=mix(under,pred,confidence)
                coat=coat*vec([1.04,.90,.90])+vec([4,1,6])
                coat=mix(coat,vec([49,32,31]),socks*.64)
                painted=mix(coat,p,.19)+(.17*fluct+1.3*a+2.9*fiber)[:,None]
                h[t]=np.clip(detail[t],-32,32)*.005
                fac[t]=.51
                clay[t]=178+6*b[t]-10*high[t]-np.clip(detail[t],-20,20)*.4
                stats[str(group)]={'neural_surface':round(float(confidence[t].mean()),3)}
            else:
                basecoat=vec([135,73,53] if hybrid else [106,72,77])
                mantle=vec([50,34,32] if hybrid else [52,38,53])
                cream=vec([207,157,110] if hybrid else [183,134,104])
                top=high*(.95 if hybrid else .86)
                underside=low*(.91 if hybrid else .62)
                if torso:
                    throat=bell((y-.61)/.175)*ramp(.79,.545,z+noise*.58)
                    throat=np.maximum(throat,.7*bell((y-.325)/.208)*ramp(.62,.425,z+noise*.52))
                    underside=np.maximum(underside,throat)
                    saddle=ramp(.66,.32,y)*ramp(-.64,-.42,y)
                    streak=ramp(.75,.91,z+.07*y+noise)*saddle
                    top=np.maximum(top,streak*.56)
                coat=mix(basecoat,mantle,top)
                coat=mix(coat,cream,underside)
                coat=mix(coat,vec([46,33,36]),socks*.92)
                if leg:
                    coat=mix(coat,cream,.27*bell((z-.53)/.22)*ramp(.1,.85,ny))
                    coat=mix(coat,mantle,.45*ramp(.64,.99,z))
                if group in [0,5,6]:
                    # Soft muzzle mask, pale cheek and line above the eye.
                    cheek=bell((y-.827)/.087)*bell((z-.755)/.045)*ramp(.23,.89,abs(nx))
                    eye=bell((y-.869)/.047)*bell((z-.82)/.018)*ramp(.38,.93,abs(nx))
                    coat=mix(coat,cream,sat(cheek*.88+eye*.84))
                    coat=mix(coat,vec([43,31,35]),ramp(.87,1.05,y+.006*a)*.92)
                if ear:coat=mix(coat,vec([50,28,33]),.44)
                variance=(.37*fluct+2.35*a+3.45*b)
                if hybrid:
                    variance-=.17*fluct
                    # Tapered broken flank pattern, only behind the shoulder.
                    window=bell((y+.09)/.34)*bell((z-.76)/.155)*ramp(.22,.80,abs(nx))
                    stripe=window*ramp(.32,.96,np.cos(38*y+14*z+1.67*b+.2*a))
                    variance-=stripe*16
                painted=mix(coat,original,.21)+((7.8 if hybrid else 5.2)*fiber+variance)[:,None]
                h[t]=fiber[t]*(.098 if hybrid else .076)+.028*a[t]
                fac[t]=.55 if hybrid else .61
                clay[t]=183-13*high[t]+8*low[t]+6*b[t]-4*fiber[t]
            p[t]=painted[t]
        blade=np.isin(mat,[10,11,12,19])
        if blade.any():
            t=blade
            groove=remap(fine,L*2470,1024*u+1.4*a+5*b,cv.BORDER_WRAP)
            banding=np.sin(113*L+1.52*b+.28*a)
            wear=ramp(.04,.31,K)
            if neural and group==8:
                proj,detail,dist=project('patina',3,lambda mm,pp:pp==8,767.5-(y-.34)*2110,447.5+(.924-z)*2110)
                ao=(orm[valid][ids,0]/255.)
                q=mix(p,proj*vec([1.16,1.09,.98])*ao[:,None],.65*(1-ramp(2,27,dist)))
                p[t]=q[t];h[t]=np.clip(detail[t],-35,35)*.0055
                clay[t]=147-17*wear[t]+4*b[t]-np.clip(detail[t],-35,35)*.3
            else:
                strand=groove*.55+banding*.46
                if hybrid:strand+=1.38*remap(horn,1170*L,512*u+3*a+9*b)
                tip=ramp(.28,.61,y)
                root=ramp(.365,.13,y)
                if group==5:root*=0;tip*=.68
                gain=1.-(.39 if hybrid else .23)*root+.05*tip
                q=p*vec([.975,.994,1.04])*gain[:,None]
                q=mix(q,vec([222,181,125]),wear*.165)
                if hybrid:
                    grain_age=ramp(.97,.45,np.sin(235*L+2.5*b+.13*a))
                    layer=.12+.26*ramp(.42,.12,y)+.12*grain_age
                    q=mix(q,vec([91,46,22]),layer)
                    q=mix(q,vec([231,179,103]),.31*wear+.1*tip)
                    q+=((banding-1)*6.5)[:,None]
                q+=(strand*(10. if hybrid else 6.5)+3*a)[:,None]
                p[t]=q[t]
                h[t]=strand[t]*.115
                clay[t]=151+18*root[t]-21*wear[t]-14*tip[t]-5*strand[t]
            fac[t]=.83
        if group==9:
            p=p*(vec([.72,.59,.49]) if neural else vec([.86,.70,.60] if hybrid else [.84,.79,.78]))+(fiber*3.5+8*ramp(0,.35,K))[:,None]
            clay[:]=152+7*a
            h[:]=fiber*.05
        # Shared peripheral adjustments leave eye placement and expression intact.
        for code,tint,gloss in [(1,[.86,.81,.82],174),(2,[.81,.80,.85],67),(3,[.76,.71,.75],113),
                                  (4,[1.,.92,.94],92),(5,[1.,.98,.90],89),(6,[.92,.89,.84],121),
                                  (7,[.60,.56,.63],38),(8,[1.,.95,.82],40),(9,[1,1,1],36),
                                  (14,[.83,.77,.75],194),(15,[.86,.83,.84],94),(16,[1.15,.85,.77],161),
                                  (17,[.98,.86,.89],91),(18,[1.,.97,.91],83)]:
            k=mat==code
            if not k.any():continue
            p[k]*=vec(tint)
            clay[k]=gloss+4*a[k]
        col[ids]=p;rough[ids]=clay;deep[ids]=h;level[ids]=fac
    assert np.isfinite(col).all() and np.isfinite(deep).all()
    # Tangent-space detail; no geometric displacement. Chart edges are padded,
    # and finite differences never cross a material or UV split.
    g=deep[padding]
    n=normal[valid]/127.5-1
    n[:,:2]*=level[:,None]
    for axis,sign in ((0,1),(1,-1)):
        k=1-axis
        good=valid&(np.roll(r[:,:,13],1,axis)==r[:,:,13])&(np.roll(r[:,:,13],-1,axis)==r[:,:,13])
        dh=np.roll(g,-1,axis)-np.roll(g,1,axis)
        n[:,k]+=sign*.49*(dh*good)[valid]
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-6)
    mat=orm.copy()
    mat[:,:,1]=rough[padding]
    write(dest/'albedo.png',col[padding])
    write(dest/'orm.png',mat)
    write(dest/'normal.png',(n[padding]+1)*127.5)
    print(key,'seconds',round(time.monotonic()-start,1),'mean paint change',round(float(np.abs(col-bodyal).mean()),2),stats,flush=True)
for k in sys.argv[3:]:
    assert k in ['A','B','C']
    render(k)
