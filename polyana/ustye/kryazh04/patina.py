"""Layer colour and low-relief carving in object coordinates and transfer to the articulated UV set."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from numba import njit,prange,set_num_threads
from math import sin,cos,floor,sqrt,exp,pi,atan2
import cv2
from PIL import Image
from body import require, REFERENCE

set_num_threads(min(7,os.cpu_count() or 2))
cv2.setNumThreads(3)


@njit(inline="always")
def roll(i,j,k):
    n=(i*242399+j*580741+k*7735021)&0xffffffff
    n=((n^(n>>15))*0x21f0aaad)&0xffffffff
    n=((n^(n>>15))*0x735a2d97)&0xffffffff
    return ((n^(n>>15))&65535)/32767.5-1.


@njit
def N(x,y,z):
    i,j,k=floor(x),floor(y),floor(z)
    a,b,c=x-i,y-j,z-k
    a*=a*(3-2*a)
    b*=b*(3-2*b)
    c*=c*(3-2*c)
    lo=(roll(i,j,k)*(1-a)+roll(i+1,j,k)*a)*(1-b)+(roll(i,j+1,k)*(1-a)+roll(i+1,j+1,k)*a)*b
    hi=(roll(i,j,k+1)*(1-a)+roll(i+1,j,k+1)*a)*(1-b)+(roll(i,j+1,k+1)*(1-a)+roll(i+1,j+1,k+1)*a)*b
    return lo*(1-c)+hi*c


@njit(inline="always")
def sat(x):
    return min(1.,max(0.,x))


@njit(inline="always")
def ramp(x,lo,hi):
    s=sat((x-lo)/(hi-lo))
    return s*s*(3-2*s)


@njit(inline="always")
def bell(x,c,w):
    return exp(-((x-c)/w)**2)


@njit(inline="always")
def furrow(q):
    # Recessed fold and rolled edge.
    return .66*cos(q-.77)-1.38*exp(-4.4*(1-cos(q+.56)))+.25*sin(q*2+.32)


@njit
def hide(x,y,z,t,u,v,s,nx,ny,nz,ao):
    a=abs(x)
    side=1 if x>0 else -1
    # Short brushwork follows the skin, longer strokes go over the haunch.
    coarse=N(3.21*x+.4,y*2.35,z*2.63)
    mid=N(10.47*x,9.78*y-1.,9.2*z+.11)+.49*N(20*x+21*z,21*y,23*z-12*x)
    fine=N(65*x-18*y,52*y,64*z)+.61*N(122*x,112*y,119*z+.3)
    pore=N(270*x,294*y,276*z)
    ink=.57*coarse+.406*mid+.27*fine+.194*pore
    b=.57*sin(5.31*y-4.1*a+3*z+side)+.17*mid+.11*fine
    fore=ramp(a,.83,1.429)*ramp(y,.015,-.475)
    centre=ramp(y,.04,-.534)*ramp(z,.87,1.42)*ramp(a,1.28,.804)
    rump=ramp(y,-.871,-.03)*ramp(y,1.62,1.168)
    hip=ramp(y,.33,.79)*ramp(z,1.58,1.135)
    wrist=bell(z,.394,.174)
    elbow=bell(z,.939,.371)
    cols=a-.128*y+.14*z
    # These are oblique and interrupted folds, not a series of rings.
    strap=a-.925-.34*(y+1.031)-.088*sin(y*4+.15*side)+.014*mid
    crest=centre*(.39*sin(23*cols+b)+.16*furrow(54*cols+.5*b)+.17*cos(32*y+5*a+b))
    flank=1.12*a+.56*y+.64*z+.147*sin(y*3.-.88*z+.3*side)+.021*sin(11*a+y)+.008*mid
    deltoid=ramp(z,.785,1.38)*ramp(a,.55,1.04)*ramp(a,1.815,1.36)*ramp(y,.2,-.235)
    fold=crest+deltoid*(.76*furrow(14.6*flank+.67*b)+.173*furrow(31*flank+.627*b))
    crease=bell(strap,0.,.042)*deltoid
    groove=bell(strap,-.098,.058)*deltoid
    side_fold=y+.146*cos(2.62*a+1.02*z)+.112*sin(3.2*y+.9*a-2.03*z+side*.25)
    fold+=rump*(1-.76*hip)*(.58*furrow(23.4*side_fold+.63*b+.57*sin(x*3+y*3))+.11*furrow(43*side_fold+.63*b))
    f=z+.15*y-.09*sin(4.3*a+.16*side)+.084*cos(5.7*y+4*a-1.6*z)+.06*coarse
    fold+=fore*(.52*furrow(22.8*f+.5*b)*elbow+.31*furrow(19*(a-.23*y-.46*z)+b)*elbow)
    fold+=fore*wrist*1.03*furrow(59*(z+.05*y-.025*cos(6*x+4*y))+.41*b)
    fold+=hip*(.38*furrow(34*(z-.15*y+.1*sin(x*5.7))+b)+.45*furrow(44*z-.51*y+.54*b)*wrist)
    ripple=N(x*28-z*9+.7*mid,y*12+z*13,z*17)*.41+.38*N(a*14.1+y*18,16*y,33*z+39*x)
    # Finer weathering changes direction at joints.
    drag=N(114*x+68*y,48*y-15*z,84*z+4*mid)+.48*N(154*x-72*z,80*y,147*z)
    line=.7*N(a*76+y*28+z*17,21*y+27*z,x*52-z*38)+.4*drag+.34*pore
    muscle=sin(21*(a-.35*z)+1.2*b)*fore*elbow
    wear=ramp(ink+.2*line+.22*fold,.2,.98)
    # One family of asymmetric wrinkles curls along the arm toward the dorsum.
    arch=z-1.42+.89*(y+.534)**2+.535*(a-1.56)+.056*sin(5*y+side*.6)+.012*mid
    tendon=(.164*bell(arch,-.113,.092)-.26*bell(arch,-.209,.038)
            +.14*bell(arch,-.313,.062)-.32*bell(arch,-.401,.048)
            +.092*bell(arch,-.518,.088)-.12*bell(arch,-.619,.036))
    forebias=ramp(a,.752,1.485)*ramp(y,.06,-.32)*bell(z,1.15,.62)
    wrap=(y+1.24-.43*(z-1.4)+.14*sin(3.8*a-.34*side)+.023*mid)
    shoulder=(.136*bell(wrap,-.37,.054)-.155*bell(wrap,-.31,.064)
              +.113*bell(wrap,-.186,.066)-.23*bell(wrap,-.113,.066)+.091*bell(wrap,.02,.105))
    ridge=bell(a,.615,.39)*ramp(y,-.302,-.738)*ramp(z,1.384,1.857)
    # A few long load lines: converging forward across the withers, wrapping the
    # elbow, then shortening above each wrist. Their shapes do not depend on camera.
    strand=a-.28*(y+1.23)+.037*sin(4*y+.65*side)+.011*mid+.04*coarse
    rise=bell(strand,.73,.11)*.19-bell(strand,.473,.058)*.17
    rise+=bell(strand,.941,.064)*.161-bell(strand,.862,.037)*.17
    rise+=.079*sin(46*strand+.39*b)*bell(strand,.617,.39)
    column=rise*ramp(z,1.103,1.818)*ramp(-y,.066,.70)
    sweep=z+.72*(a-1.6)+.19*(y+1.21)-.21*cos(4.4*y-.243*side)+.016*mid+.032*coarse
    armfold=(.209*bell(sweep,1.56,.091)-.302*bell(sweep,1.395,.046)
             +.235*bell(sweep,1.264,.078)-.275*bell(sweep,1.17,.041)
             +.115*bell(sweep,1.073,.046)-.212*bell(sweep,.953,.064))
    aft=bell(y,.407,.54)*ramp(z,1.207,1.874)
    spine=.129*furrow(22*(y+.388*nz+.159*sin(a*3+1.48))+.49*b)*aft
    accent=1.28*tendon*forebias+1.14*ridge*shoulder+column+armfold*forebias+spine
    patina=.498+.174*nz+.057*fold+.025*ink+.041*ripple
    # Warm brown-grey mantle, auburn valleys, worn ochre ridges.
    red=61.+78*patina
    green=46.+66*patina
    blue=39.+60*patina
    ridges=max(0.,fold)
    shadow=max(0.,-fold)
    light=(.966+.051*ink+.046*ripple+.064*line+.061*muscle-.103*shadow+
           .067*ridges-.155*crease+.089*groove+.133*wear+.015*pore)
    light*=(.669+.331*ao)*(1+accent*.791)
    light*=.91+.09*ramp(z,.1,.78)
    h=.0087*fold-.004*crease+.003*groove+.0034*muscle+.0024*ripple+.0016*mid+.00103*line+.00046*fine+.00033*pore
    h=(h+.053*accent)*ramp(z,.135,.39)
    rough=.752+.068*ink+.052*shadow-.074*wear
    if t>=4:
        buff=ramp(v,.40,.92)
        nail=ramp(v,.746,.839)*ramp(nz,-.69,.176)
        light=(.843+.165*buff+.098*nz+.195*ink+.069*line+.15*nail+.036*mid)*(.67+.33*ao)
        red,green,blue=103.+13*nail,77.+14*nail,65.+10*nail
        rough=.762+.06*ink-.112*nail
        h=.0013*line+.0006*fine-.002*bell(v,.774,.042)+.00128*furrow(27*v+mid*.35)
    if t==2:
        red,green,blue=105.,70.,49.
        h=.001*line+.00055*fine
    if t==3:
        red,green,blue=55.,26.,24.
        h=0.
        rough=.67
    occ=sat((.38+.62*ao)*(1.-.088*shadow-.134*crease))
    return red*light,green*light,blue*light,h,occ,rough


@njit
def enamel(x,y,z,u,v,d,nx,ny,nz,ao):
    # Enamel grows in large nonuniform oblique laminae. Weathering divides them into planes.
    broad=N(x*4.74,z*4.35,y*4.04)
    med=N(16.7*x,14.7*z,18*y)+.55*N(38*x,26*z,28*y)
    small=N(61*x,48*z-15*x,85*y)+.63*N(134*x,120*z,96*y)
    grain=N(276*x,217*z,298*y)
    warp=.037*broad+.0125*med+.0042*small+.00068*grain
    q=x-.16*z+.042*sin(3.6*x+1.15*z)+.47*warp
    sep=q*3.13+.118*sin(8.8*x-1.35*z)+.057*sin(12.1*x-2.1*z)
    layer=sep-floor(sep)
    worn=N(14*q,3.8*z,6.*y)+.58*N(26*q,6.3*z,11*y)
    grainline=N(92*q,13*z,23*y)+.66*N(156*q,24*z,37*y)+.51*small+.42*grain
    raw=N(q*9.74,7.3*z,8.8*y)+.51*med+.24*small+.095*grain
    edge=min(1-u,u)*2.1
    rim=min(v,1.-v,edge)
    # Concave stepped flakes. A lighter bevel sits next to a darker face.
    step=(layer-.5)*.49
    seam=bell(layer,.045,.112)+.47*bell(layer,.956,.047)
    top=bell(layer,.826,.139)
    chip=raw-.17*sin(q*57-3*y)
    lip=bell(chip,.075,.096)
    broken=ramp(chip,-.096,.09)
    grit=small*.55+grain*.61
    root=ramp(v,.57,1.0)*(.72+.26*broad)
    chalk=ramp(rim+.016*small+.032*med,.039,.127)
    side=ramp(d,.01,.675)
    face=(1-side)*sat(.55+.55*(-ny))
    stain=ramp(-worn+.184*med-.28*grainline,.56,1.34)
    honey=bell(x-.28*z,-.62,.059)+bell(x-.105*z,.16,.069)+.38*bell(q,.81,.057)
    ochre=sat(.29+.467*honey+.36*stain+.21*seam-.204*top+.15*root+.045*med)
    val=.862+.172*step+.054*top-.094*seam+.043*broken+.079*lip+.026*grainline+.03*grit+.028*med
    val*=.85+.149*chalk+.14*bell(rim+warp,.07,.033)
    val*=.887+.113*ao
    val*=1.-.102*root
    shade=val*(.70+.30*face)
    # The rear part of the shield is a solid, dark keratin collar.
    shoulder=ramp(d+.052*med+.016*small,.29,.88)
    red=(241-31*ochre)*shade
    green=(215-54*ochre)*shade
    blue=(179-67*ochre)*shade
    red=(1-shoulder)*red+shoulder*(104+12*med)
    green=(1-shoulder)*green+shoulder*(73+7*med)
    blue=(1-shoulder)*blue+shoulder*(54+7*med)
    h=.007*step+.0025*top-.0024*seam+.0026*broken+.0010*lip+.00067*grainline+.00041*grit
    h+=.0024*med-.007*(1.-chalk)+.0012*worn
    return red,green,blue,h,(.55+.45*ao)*(.98-.11*seam-.075*(1.-broken)),.706+.062*med-.091*top


@njit(parallel=True)
def evaluate(p,normal,tags,attr,ao):
    out=np.zeros((len(p),6),np.float32)
    for i in prange(len(p)):
        x,y,z=p[i]
        nx,ny,nz=normal[i]
        u,v,s=attr[i]
        t=tags[i]
        if t==1:
            a,b,c,h,o,r=enamel(x,y,z,u,v,s,nx,ny,nz,ao[i])
        else:
            a,b,c,h,o,r=hide(x,y,z,t,u,v,s,nx,ny,nz,ao[i])
        out[i,0]=a;out[i,1]=b;out[i,2]=c;out[i,3]=h;out[i,4]=o;out[i,5]=r
    return out


@njit
def charts(uv,size):
    face=np.full((size,size),-1,np.int32)
    bary=np.zeros((size,size,3),np.float32)
    collisions=0
    for i in range(len(uv)):
        p=uv[i]*size-.5
        a=p[0]
        u=p[1]-a
        v=p[2]-a
        det=u[0]*v[1]-u[1]*v[0]
        if abs(det)<1.e-10:continue
        for y in range(max(0,int(np.ceil(p[:,1].min()))),min(size,int(p[:,1].max())+1)):
            for x in range(max(0,int(np.ceil(p[:,0].min()))),min(size,int(p[:,0].max())+1)):
                b=((x-a[0])*v[1]-(y-a[1])*v[0])/det
                c=((y-a[1])*u[0]-(x-a[0])*u[1])/det
                if b>=0. and c>=0. and b+c<=1.:
                    if face[y,x]>=0 and min(b,c,1-b-c)>.00001:
                        collisions+=1
                    face[y,x]=i
                    bary[y,x,0]=1-b-c
                    bary[y,x,1]=b
                    bary[y,x,2]=c
    return face,bary,collisions


def remap(image,x,y):
    n=len(x)
    pad=-n%384
    px,py=[np.pad(a.astype("f"),(0,pad)).reshape(-1,384) for a in (x,y)]
    return cv2.remap(image,px,py,cv2.INTER_LINEAR).reshape(-1,3)[:n]


def swatches(sample,tag,layer,art,detail):
    """Derive pigment variation in rest space from the creator's material drawing.
    No colour projection on silhouette or pose. The same coordinates travel with the skin.
    """
    hard=tag==1
    if hard.any():
        u,v,s=sample[hard,6:9].T
        lo=np.array([1032,1068,1098,1112,1127,1135,1141,1143,1141],float)
        hi=np.array([688,733,763,783,792,797,791,817,824],float)
        x0=303.+633*u
        x1=408.+579*u
        vf=.032+.935*v
        x=x0*(1.-vf)+x1*vf+14.*np.sin(np.pi*vf)*np.cos(np.pi*u)
        cols=np.linspace(0,1,len(lo))
        y=np.interp(u,cols,lo)*(1.-vf)+np.interp(u,cols,hi)*vf
        paint=remap(art,x,y)
        conceal=np.clip((.46-s)*2.65,0,1)*np.clip((paint[:,0]-99)/60.,0,1)
        # Remove illumination bias from the study. Reintroduce relief using the real normals.
        adjust=(paint-np.array([218.,181.,145.]))*np.array([.78,.76,.71])+[201.,164.,126.]
        old=layer[hard,:3]
        pigment=.73*adjust+.27*old
        layer[hard,:3]=old+(pigment-old)*conceal[:,None]
        layer[hard,3]+=conceal*((paint[:,1]-175.)*.000052)
    flesh=(tag==0)|(tag>=4)
    if flesh.any():
        # Two differently oriented bands of broken ochre brushwork sampled on a swatch
        # of shoulder, wrapped through 3D space. Low frequencies remain procedural.
        x,y,z=sample[flesh,:3].T
        a=1140.+52*np.sin(5.07*x+3.46*y+1.3*z+.52)
        b=876.+48*np.sin(5.4*z-1.702*x-.49*y)
        c=645.+64*np.sin(4.44*x+1.64*z+.69)
        d=563.+61*np.sin(5.21*y+2.17*x-3.68*z)
        micro=0.
        for i,j in ((a,b),(c,d)):
            micro=micro+remap(detail,i,j)
        layer[flesh,:3]+=np.clip(micro,-22,22)*.48
        layer[flesh,3]+=np.clip(micro[:,1],-20,20)*.000062
    return layer


def bake(data,out,size):
    p,f,uv,N,tags,attr,ao=[data[k] for k in ("p","f","uv","normals","tags","attr","ao")]
    # Coordinates are native Blender UV. Flip all maps together only on file output.
    face,bary,collisions=charts(uv.astype(float),size)
    require(collisions==0,"unexpected overlapped texels "+str(collisions))
    ok=face>=0
    iy,ix=np.where(ok)
    src=np.c_[p,N,attr,ao].astype("f")
    art=np.array(Image.open(REFERENCE).convert("RGB"),np.float32)
    detail=art-cv2.GaussianBlur(art,(13,13),2.7)
    canvas=np.zeros((size,size,6),"f")
    tex_scale=np.zeros((len(f),2))
    basis=np.linalg.inv(np.diff(uv,axis=1))@np.diff(p[f],axis=1)
    tex_scale[:]=np.linalg.norm(basis,axis=2)/size
    for k in range(0,len(ix),180000):
        y,x=iy[k:k+180000],ix[k:k+180000]
        tri=f[face[y,x]]
        a=np.einsum("nik,ni->nk",src[tri],bary[y,x])
        labels=tags[tri[:,0]]
        base=evaluate(a[:,:3],a[:,3:6],labels,a[:,6:9],a[:,9])
        canvas[y,x]=swatches(a,labels,base,art,detail)
    require(np.isfinite(canvas).all(),"map values")
    from scipy.ndimage import distance_transform_edt
    ids=distance_transform_edt(~ok,return_distances=False,return_indices=True)
    canvas=canvas[tuple(ids)]
    step=tex_scale[face[tuple(ids)]].astype('f')
    relief=canvas[:,:,3]
    normal=np.empty((size,size,3),np.float32)
    for j in (0,1):
        dv=np.gradient(relief,axis=1-j)
        normal[:,:,j]=-dv/np.maximum(step[:,:,j],.0004)
    normal[:,:,2]=1
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    orm=np.zeros((size,size,3),"f")
    orm[:,:,:2]=canvas[:,:,4:6]
    for name,map_ in (("BaseColor",canvas[:,:,:3]),("Normal",127.5*(1+normal)),("ORM",orm*255)):
        Image.fromarray(np.uint8(np.clip(np.round(map_[::-1]),0,255))).save(out/(name+".png"),compress_level=3)
    Image.fromarray(np.uint16(np.clip((relief[::-1]/.078+.5)*65535,0,65535))).save(out/"Height16.png")
    print("bake",size,"overlap",collisions,"fill",round(ok.mean(),3),"mm",np.percentile(1000*relief,[.01,50,99.99]).round(2))


if __name__=="__main__":
    folder=Path(sys.argv[1])
    out=Path(sys.argv[2])
    out.mkdir(exist_ok=True,parents=True)
    bake(dict(np.load(folder/"surface.npz")),out,int(sys.argv[3]))
