"""Directional material study. UV charts of Valve01. Only texture data leave this step."""
from pathlib import Path
import numpy as np, cv2 as cv, sys, json, hashlib, time
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitter02'))
sys.path.insert(0,str(HERE))
import mesh
import field as F
from field import old
from numpy import sin,cos,exp,abs
cv.setNumThreads(3)
T=np.float32(np.pi*2)
def sat(x):return np.clip(x,0.,1.)
def sm(x):
    x=sat(x)
    return x*x*(3-2*x)
def bell(x):return exp(-np.square(x))
def rgb(c):return np.array(list(bytes.fromhex(c)),dtype='f') if isinstance(c,str) else c
def mix(a,b,x):
    a,b=rgb(a),rgb(b)
    return a+(b-a)*sat(x)[...,None]
def ramp(a,b,c,x):return mix(mix(a,b,x*2),c,2*x-1)
def blend(a,b,t):return a+(b-a)*t
def blur(a,r):return cv.GaussianBlur(a.astype('f'),(0,0),r)
def remap(a,u,v,mode=cv.BORDER_WRAP):
    # Fold all whole repetitions explicitly. Some OpenCV builds clamp distant
    # cubic samples to a single edge row, producing long streaks in the relief.
    def fold(x,n):
        if mode==cv.BORDER_WRAP:return np.remainder(x,1.)*n
        span=n-1
        return span-abs(np.remainder(x*n,span*2)-span)
    return cv.remap(a,fold(u,a.shape[1]).astype('f'),fold(v,a.shape[0]).astype('f'),
                    cv.INTER_CUBIC,borderMode=mode)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sheet(path):
    img=cv.imdecode(np.fromfile(path,dtype='uint8'),cv.IMREAD_COLOR)[::-1]
    # Remove the light gradient; isolate pores and variations larger than pores.
    raw=cv.cvtColor(img,cv.COLOR_BGR2GRAY).astype('f')
    soft=blur(raw,1.3)
    broad=cv.resize(blur(cv.resize(raw,(128,128),interpolation=cv.INTER_AREA),3.7),raw.shape[::-1],interpolation=cv.INTER_CUBIC)
    def norm(a):return np.clip(a/max(1.,a.std()),-2.8,2.4)
    line=norm(raw-soft)
    middle=norm(soft-broad)
    hue=norm(img[:,:,0].astype('f')-.68*img[:,:,2].astype('f'))
    return np.stack((middle,line,hue),axis=-1)
def cells(u,v,nx,ny,seed):
    # Periodic weighted granules. Distances are evaluated before the polar warp.
    rng=np.random.default_rng(seed)
    w,h=nx*12,ny*12
    x,y=np.meshgrid(np.arange(nx),np.arange(ny))
    im=np.ones((h,w),np.uint8)
    im[((y+rng.random(x.shape))*12).astype(int),((x+rng.random(x.shape))*12).astype(int)]=0
    im=cv.copyMakeBorder(im,32,32,32,32,cv.BORDER_WRAP)
    d,l=cv.distanceTransformWithLabels(im,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
    edge=((l!=np.roll(l,1,1))|(l!=np.roll(l,1,0))).astype('uint8')
    e=cv.distanceTransform(1-edge,cv.DIST_L2,5)
    # Equal radius at opposite sides of the wrap.
    iy,ix=np.where(im==0)
    val=(np.sin(((iy-32)%h)*.261+((ix-32)%w)*.399+seed)*.5+.5).astype('f')[l-1]
    top=sm(1-d/(3.7+val*4.4))*sm(e*.6)
    return tuple(remap(a[32:-32,32:-32],u,v) for a in (top,sm(e/3.3),val))
def state_maps(w):
    # Read the actual five original simulated shapes, in original row order.
    arr=old.load_data(w.parent/'Bellows01/P17/solution.npz')
    mesh=arr[list(old.P17),:23*56].reshape(5,23,56,3)
    du=np.roll(mesh,-1,2)-np.roll(mesh,1,2)
    dv=np.gradient(mesh,axis=1)
    n=unit(np.cross(du,dv))
    bend=(unit(np.roll(mesh,-1,2)-mesh)+unit(np.roll(mesh,1,2)-mesh))
    convex=-(bend*n).sum(-1)
    areas=np.linalg.norm(np.cross(du,dv),axis=3)
    return convex.astype('f'),np.log(areas/areas[0:1]).astype('f')
class Tile:
    def __init__(self,w,name,kind,scale=1):
        self.w,self.kind,self.name=w,kind,name
        self.net=kind!='A'
        x,y,a,b=old.ATLAS[name]
        self.h,self.wid=(b-y-18)*scale,(a-x-18)*scale
        self.scale=scale
        self.u,self.v=np.meshgrid((np.arange(self.wid,dtype='f')+.5)/self.wid,(np.arange(self.h,dtype='f')+.5)/self.h)
        self.a=self.u*T
        self.rng=np.random.default_rng(20261230+31*list(old.ATLAS).index(name))
        self.wide=self.noise(9, max(4,int(self.h/105)))+.45*self.noise(22,max(7,int(self.h/45)))
        self.mid=self.noise(39,max(7,int(self.h/24)))+.47*self.noise(80,max(15,int(self.h/12)))
        self.grit=self.noise(178,max(34,int(self.h/5)))+.48*self.noise(404,max(66,int(self.h/2)))
        self.grain=self.rng.standard_normal(self.u.shape,dtype='f')
    def noise(self,nx,ny,x=None,y=None):
        return remap(self.rng.normal(size=(ny,nx)).astype('f'),self.u if x is None else x,self.v if y is None else y)
    def klein(self,key,x,y,periodic=True):
        t=sheet(self.w/'samples'/(key+'.png'))
        # Blend opposite ends of a crop. Coordinates flow with the creature.
        if periodic:
            q=x%1
            r=remap(t,q*.77+.11,y,cv.BORDER_REFLECT_101)
            mask=sm((q-.84)/.16)
            r=mix(r,remap(t,(q-1)*.77+.11,y,cv.BORDER_REFLECT_101),mask)
        else:r=remap(t,x,y,cv.BORDER_REFLECT_101)
        return r.transpose(2,0,1)
    def foot(self):
        # Equalise the curved sole with upper surface and add arc length below its rim.
        end=int(self.h*.356)
        u,v=self.u[:end],self.v[:end]
        x,y,z,nx,ny,nz=mesh.sole(self.w,end,self.wid)
        a=np.arctan2(y,x)
        r=np.hypot(x,y)
        t=sat((v-F.V0)/(F.V1-F.V0))
        along,cross=F.armcoords(a,r)
        along,cross=along.astype('f'),cross.astype('f')
        # Continue over the slope of each ray, normal to the local shoreline.
        ext=np.maximum(.0,.121-z)*sm((.98-nz)/.78)
        x=x+ext*nx; y=y+ext*ny
        def n(k):return self.noise(k,k,x*.7+.5,y*.7+.5)
        stone=n(19)+.45*n(46); fine=n(97)+.52*n(210); sand=n(406)
        grain=self.grain[:end]
        X=x*.72+.5+.004*stone+.0011*fine
        Y=y*.72+.5+.004*n(22)+.001*n(122)
        studs,wall,shade=cells(X,Y,66,66,18)
        grit,border,_=cells(X,Y,184,184,211)
        # Discontinuous wavy rows of calcite along, and across, real ridges.
        p=abs(cross+.038*stone+.018*fine)
        lateral=bell((p-.64)/.16)
        medial=bell(p/.24)
        shoulder=sm((v-.052)/.093)
        lane=sat(lateral+.53*medial)*shoulder
        rhythm=(.5+.5*cos(r*153+sin(15*a)+.34*cos(18*a+64*t)+.34*stone))
        rim=bell((v-.078)/.031)
        branch=bell((sin(cross*5+stone*.45)+.71*sin(r*90+stone))/.37)
        network=sat(.74*lane+.29*rim+.33*branch+.24*stone)
        dot=sat((.38+.96*network)*studs+.19*grit)
        cleft=(1-wall)*sm(.36+.25*fine+.27*stone)
        tide=sm((v-.014)/.083)
        dirt=(1-tide)*.36
        chain=bell((p-.56-.095*sin(r*51+a*6)-.066*stone)/.134)
        spine=bell((cross+.125*sin(29*r+2*a)+.035*fine)/.17)
        beads,_,_=cells(X+.005*stone,Y+.003*fine,43,43,971)
        along_chain=sm(.26+.54*stone+.34*rhythm+.19*fine)
        cluster=sat(chain*.96+spine*.92)*sm((r-.194)/.12)*sm((z-.024)/.06)
        arc=bell((z-.066-.008*sin(41*r+3*a)-.006*stone)/.013)
        halo=sm((.13-z)/.08)
        tracery=sat(cluster*(.61+beads+.42*along_chain)+arc*.45)
        body=.46+.053*stone+.026*fine+.021*sand+.058*medial+.032*lane-.13*cleft-.064*(1-border)-.13*halo
        bone=sat(.21*lane*rhythm+.82*dot+.064*network+.13*grit-.036*stone)
        ht=1.92*dot+.4*grit+.18*wall-.17*cleft+.068*fine+.055*sand+.018*grain+.87*lane*rhythm
        pigment=0
        if self.net:
            b,l,h=self.klein('reef',X*2.35,Y*2.35,False)
            pit,m,_=self.klein('pumice',X*3.1,Y*3.1,False)
            body+=.042*b+.025*l+.031*pit+.013*m
            bone=sat(.60*bone+.26*sm(.2+b*.48)+.09*pit)
            ht=.64*ht+.44*b+.09*l+.20*pit+.055*m
            pigment=sm(.38+.31*h)*.22
        bone=sat(.72*bone+.63*tracery+.42*beads*tracery)
        ht+=2.2*tracery+2.65*beads*tracery+.35*arc
        col=ramp('2b1c21','884725','c78549',body)
        col=mix(col,'53343a',halo*(.32+.13*stone))
        col=mix(col,'665251',pigment+sm(.13+.32*stone)*.21)
        col=mix(col,ramp('a06437','d39b59','efce95',.5+.13*stone+.17*shade+.09*sand),bone)
        col*=((1-dirt)*(.96+.037*grain+.024*stone))[...,None]
        col*=(1-.19*cleft-.09*(1-border)+.038*grain)[...,None]
        if self.net:
            # Broader dorsal fields follow each arm and break into embedded nodules.
            centre=sm((.82-p+.074*stone+.038*fine)*4.7)*sm((z-.045)/.065)
            front=sm((r-.21+.021*stone+.013*fine)*15)
            face=sat(centre*front)
            rimline=bell((face-.58)/.19)
            shell=ramp('765139','b68858','e6c692',.54+.088*stone+.063*fine+.046*pit+.04*m+.12*rhythm+.16*tracery)
            dark=sm(.51+.45*halo-.2*stone-.29*beads)
            col=mix(col,'463039',.35*dark)
            col=mix(col,shell,face*(.51+.115*stone+.094*pit))
            col=mix(col,'f4dab3',sat(.29*rimline+.47*tracery+.09*dot))
            col*=((1-.12*sm((.53-face)*6.)*front*shoulder-.20*cleft-.05*(1-wall)+.033*m))[...,None]
            ht+=1.17*face+.54*rimline+.21*pit+.37*tracery
        return col,ht,.785-.105*bone+.044*fine+.04*cleft,.88+.09*tide-.17*cleft-.075*(1-border)
    def body(self):
        u,v,a=self.u,self.v,self.a
        ma,mi,g,z=self.wide,self.mid,self.grit,self.grain
        t=sat((v-.35)/.634)
        s=.333+(old.TIP-.333)*t
        roll=1.42*sin((s/1.75-.04)*3.2)+1.12*s/1.75
        phi=a-roll
        k=5*phi+.38*cos(3*a-.7*s)
        dorsal=F.ridge_wave(a,s)
        head=sm((s-1.11)/.36)
        fold=sm((s-.74)/.2)*sm((1.76-s)/.24)*sm((-sin(a)+.21)/.91)
        waves=s*50+sin(2*a+4*s)+.6*sin(a*5)
        throat=sin(waves)-.26*sin(2*waves+1.2)
        turning=(1-head)*roll/T+head*(.5*sin(1.40*np.pi*t)+.22*t-.222)/T
        strand=u-turning+.006*ma+.0019*mi+.00055*g
        fibre=self.noise(98,22,strand)
        thread=self.noise(310,52,strand+.0008*fibre)
        burl=self.noise(39,12,strand)
        compression=self.noise(29,214,u,v+.004*sin(a*4+v*18)+.002*ma)
        primary=sin(k)+.40*sin(10*phi+1.4)+.19*cos(15*phi)
        crest=cos(dorsal)
        ridge=blend(primary,crest,head*.7)
        ridge=blend(ridge,throat,fold*.85)
        # The split is at u=13/85, not at the atlas border. Five lobes.
        petal=cos(T*5*(u-13/85-.1))
        bud=sm((v-.875)/.058)
        ridge=blend(ridge,petal,bud)
        seam=sm((-petal-.46)*2)*bud
        flare=sm((v-.947)/.038)
        rind=sm((.41+.36*ridge+.23*head+.15*burl+.16*ma+.062*mi+.027*g-.55*fold-.34*seam))
        raised=sm((rind-.36)*2.1)
        crack=bell((rind-.48)/.12)*sm(.55+.55*mi)
        dry=sm(.44+.26*ma+.17*mi+.23*ridge+.14*head)
        dots,wall,weight=cells(u+.003*ma+.0015*mi+.0004*g,v+.002*burl+.001*mi,86,163,309)
        grains,edge,_=cells(u+.0009*mi,v+.00045*mi,187,344,756)
        pore=(1-edge)*sm(.19+.25*mi+.19*g)
        ridgelets=bell((np.arccos(np.clip(crest,-1,1))-1.14)/.49)*(.5+.5*cos(106*s+2.6*sin(a*6+s*7)+.63*cos(s*41)))
        organic=sat(.41+.37*rind+.42*ridgelets+.19*ma)
        granules=(.87*dots+.27*grains)*organic*(1-.64*fold)
        crease=bell((.25*ma+.28*fibre+thread)/.37)*sm(.3+.23*mi)
        channel=sm(.4-.5*ridge+.07*mi)*(.7+.3*dry)
        broad=.49+.094*ridge+.052*ma+.04*mi+.041*burl+.034*fibre+.028*thread+.021*g-.10*channel
        broad+=fold*(.073*throat+.065*compression)+.037*head
        streak=.22*fibre+.092*thread+.076*mi+.062*g+.027*z
        ht=streak*(1-.46*fold)+.61*rind-.32*crack-.16*crease+.93*granules+.35*grains-.23*pore
        ht+=fold*(.28*compression+.14*mi)+.44*ridgelets*head
        pigment=0
        if self.net:
            b,l,h=self.klein('cord',strand*2,v*2.55+.035*ma+.009*mi)
            r,p,c=self.klein('hide',u*2+.023*ma+.012*mi,v*3.25+.045*sin(a*3+5*v)+.012*mi)
            coral,ca,_=self.klein('reef',u*3+.014*ma,v*5.7+.019*mi)
            b=blend(b,r,.36+.23*head)
            b=blend(b,coral,.23*rind)
            broad+=.084*b+.033*l+.019*p+.014*ca
            ht=.70*ht+.45*b+.11*l+.061*p+.046*ca
            pigment=sm(.4+.27*c+.13*h)*.23
            granules*=.68
        # Large skin folds and scuffed horn caps, interrupted by bare leather.
        path=cos(13*phi+.81*sin(7*phi)+1.2*sin(22*v+4*a)+.25*mi)
        stem=sm((v-.26)/.14)*sm((.78-v)/.125)
        long=u-roll/T+.009*ma+.002*mi
        sinew=self.noise(73,13,long)
        strip=self.noise(186,31,long+.0015*sinew)
        bundle=self.noise(26,9,long)
        delam=sm(.28+.62*ridge+.14*ma+.19*mi+.26*burl-.21*fold+.055*g)
        porcelain=sm((delam-.73)*5)
        etched=bell((delam-.71)/.10)
        salt=sat((.2+.63*head+.38*bud)*porcelain+.31*stem*dry*porcelain)
        scale=self.noise(21,46,u+.005*ma,v+.009*mi+.004*g)
        split=bell((bundle+mi*.19+g*.055)/.18)*sm(.45+.4*ma+.1*mi)
        broad+=stem*(.065*sinew+.052*strip+.036*path+.034*bundle-.18*split)-.049*fold
        ht+=stem*(.56*sinew+.28*strip+.72*bundle-.94*split)+.74*salt-.29*etched
        flesh=ramp('2a1c24','7e442e','c08456',broad)
        horn=ramp('533228','b5753b','e9bb78',broad-.046+.046*dry+.043*weight)
        col=mix(flesh,horn,rind*.87)
        col=mix(col,'654b45',.13*channel+pigment)
        col=mix(col,'edd1a5',sat(.79*granules+.084*grains+.16*ridgelets*head+.15*raised*dry))
        col=mix(col,ramp('835736','c79764','e8c999',broad+.10*scale+.04*g),salt*.81)
        col=mix(col,'622629',.61*flare+.30*seam)
        col*=((1-.22*etched*(1-.5*stem)-.11*split*stem+.025*thread+.021*g))[...,None]
        col*=((1-.20*seam-.15*crack-.09*pore-.072*crease+.028*z))[...,None]
        rough=.705+.059*ma+.045*mi+.038*g+.043*channel-.061*raised-.12*flare
        ao=.977-.13*channel-.17*pore-.18*crack-.10*(1-wall)-.1*seam
        if self.net:
            # Horn grows in islands on the outer curve. The hinge remains soft.
            mantle=sm((sin(a)+.72)/.77)*sm((v-.596)/.21)
            armour=sat(.94*mantle+.92*bud)
            front=v-.746-.036*cos(5*a+2.6)-.023*ma-.008*mi
            back=v-.876-.022*cos(5*a+.21)-.013*ma-.007*mi
            path=cos(dorsal+.12*ma+.036*mi)
            strip=sm((path+.375+.19*ma+.14*mi)*1.58)
            limb=sm((petal+.58+.17*ma+.16*mi)*1.63)
            broad=sat(sm(front*38)*(1-sm(back*59))*(.44+.56*strip)*mantle)
            divided=sm((v-.855+.022*ma+.012*mi)*31)*limb*sm((.984-v)/.044)
            cap=sat(broad+divided)
            cap=blend(cap,blur(cap,7.8),.43)
            edge=bell((cap-.5)/.18)
            tip=sm((v-.965)/.016)
            space=sm(.68-.55*petal-.17*mi)*bud
            enamel=sm((.18+scale*.31+g*.19+.16*c+.09*mi))
            chip=sat(.54+.23*coral+.17*ca+.14*scale)
            buff=.54+.072*ma+.062*mi+.086*b+.046*l+.033*p+.041*thread+.046*scale
            shield=ramp('694632','b98b5b','e9cda3',buff)
            # Quiet stretches of ochre tendon between the worn, calcified shields.
            warm=ramp('29202a','6c4334','bb865c',.48+.123*ridge+.06*ma+.056*mi+.077*b+.033*l+.022*thread)
            col=mix(col,warm,sat(.19+.34*armour+.28*fold-.11*stem))
            col=mix(col,shield,cap*(.47+.28*chip))
            cortex=sm(.47+.25*coral+.135*ca+.24*ma+.071*g+.16*scale)
            ox=sm(.26+.21*ma+.12*scale+.12*coral+.094*c)
            col=mix(col,'70503c',sat(.31*ox*cap))
            col*=((1+.074*coral*armour+.043*ca*armour-.115*crack+.028*g*cap))[...,None]
            ht+=.56*cortex*cap+.29*coral*armour+.063*ca*armour
            col=mix(col,'fae1ac',sat(.31*edge+.19*cap*enamel+.18*tip))
            col=mix(col,'482329',sat(.47*space+.2*seam+.24*tip))
            col*=((1-.113*sm((.41-cap)*4)*armour+.034*ca+.022*g-.085*crease))[...,None]
            col=mix(col,'684337',sat(.065+.092*stem))
            ht+=1.92*cap+.44*edge+.27*enamel*cap+.31*chip*cap
            rough=sat(rough-.071*cap+.045*chip-.05*enamel*cap)
            ao=sat(ao-.075*space)
        for base,to in zip(self.foot(),[col,ht,rough,ao]):
            q=sm((v[:len(base)]-.262)/.09)
            if to.ndim==3:q=q[...,None]
            to[:len(base)]=blend(base,to[:len(base)],q)
        return col,ht,rough,ao

    def sheath(self):
        u,v=self.u,self.v
        ma,mi,g,z=self.wide,self.mid,self.grit,self.grain
        bend=u-.023*v+.0038*ma+.0013*mi+.00047*g
        a=bend*T
        stream=self.noise(46,5,bend)
        thread=self.noise(198,11,bend+.001*stream)
        hair=self.noise(448,28,bend)
        lip=bell((v-.414-.019*mi-.009*g)/.108)
        under=sm((v-.55)/.27)
        root=sm((v-.012)/.23)
        grain=sin(a*6-1.6*v)+.51*cos(a*9+.7)+.33*cos(a*4-.91*v)
        band=v+.025*sin(5*a+2)+.018*sin(a*12)+.012*ma+.004*g
        age=self.noise(16,54,u,band)
        chip=sm((age+.33*mi-.47)*2.1)*(.22+.78*lip)
        split=bell((self.noise(34,5,bend)+.051*mi+.013*g)/.118)*sm(.18+.41*ma+.28*mi)
        weather=sat(.36*lip+.13*grain+.21*stream+.14*mi+.37*chip)
        tone=.36+.079*grain+.063*ma+.049*mi+.042*stream+.053*thread+.026*hair+.058*age+.19*root+.067*lip-.16*under
        ht=.33*stream+.16*thread+.088*hair+.074*age+.061*g+.047*z-.62*split+.42*chip
        if self.net:
            b,l,h=self.klein('horn',bend*2,.72*v+.028*ma)
            tone+=.076*b+.053*l-.024*h
            weather=sat(weather+.087*b+.13*l)
            ht=.68*ht+.44*b+.16*l
        edge=sm((band-.209+.063*stream+.025*mi+.012*g)*21)*root
        chips=sm(.51+.32*age+.21*mi+.25*g+.14*z)
        growth=bell((band-.251-.016*mi)/.025)+bell((band-.32-.015*ma)/.012)
        scar=bell((self.noise(18,9,u+.08*v)+.04*mi+.021*g)/.06)*sm(.19+.37*mi)
        ht+=1.17*edge+.41*age+.43*growth+.32*chips+.14*g-.79*scar
        col=ramp('271e23','775035','c79259',tone)
        col=mix(col,ramp('855439','c89d6c','ebd7ad',tone),weather*.86+lip*.18)
        col=mix(col,ramp('886343','c7a572','eddbbb',tone+.08*chips+.054*g),edge*(.29+.23*lip+.31*chips))
        col*=((1-.42*split-.12*chip+.048*z-.29*scar-.18*growth+.047*g))[...,None]
        if self.net:
            col=mix(col,'382430',.28*(1-edge))
            col=mix(col,'ead8ad',sat(.13*lip+.28*chips*edge+.105*growth))
        return col,ht,.67+.057*mi+.047*thread-.14*weather+.07*split,.65+.34*root-.22*under-.19*split
    def sac(self):
        u,v,a=self.u,self.v,self.a
        ma,mi,g,z=self.wide,self.mid,self.grit,self.grain
        curve,area=state_maps(self.w)
        def lookup(arr):
            return remap(arr,u,np.clip((v-.018)/.95,.0,22/23))
        fade=sm(v/.17)*sm((.984-v)/.26)
        shade=sm(v/.28)*(.78+.22*sm((1-v)/.20))
        root=sm((.43-v)/.33)
        t=(v-.018)/.95
        wave=a+.23*t+.037*sin(3*a+1.4*t)+.06*sin(2*a-3*t)
        p=wave/T+.004*ma+.0015*mi+.0004*g
        rib=cos(7*wave-.72)+.32*cos(4*wave+1.5)+.22*cos(10*wave+.2)
        hollow=sat(-lookup(curve[3])*.98)
        press=sat(-lookup(area[3])*.9)
        tension=sat(lookup(area[1])*2)
        # Separate creases from the relaxed P17 signature. Baked to a small extra
        # chart for the live Godot treatment, kept out of the three GLB maps.
        bunch=self.noise(62,11,p)
        cord=self.noise(143,17,p+.002*bunch)
        fil=self.noise(316,44,p)
        tiny=self.noise(282,170,p+.0005*mi)
        pores,edge,_=cells(p+.001*mi,v+.002*g,158,105,604)
        vein=bell((self.noise(17,7,p+.001*mi,v+.007*ma)+.075*mi+.03*g)/.125)*sm(.45+.42*ma)
        dimple=bell((bunch-.35*mi)/.22)*sm(.44+.42*mi)
        pigment=0
        high=.08*cord+.047*fil+.031*tiny+.034*g+.022*z+.25*pores
        height=.131*bunch+.057*mi-.095*dimple-.053*vein
        tone=.515+.091*rib+.067*ma+.043*mi+.045*bunch+.025*cord+.028*fil-.066*dimple-.10*root+.019*g
        if self.net:
            b,l,h=self.klein('sac',p*2+.008*ma,.87*v+.043*sin(a*4)+.007*mi)
            r,e,sub=self.klein('bladder',p*2+.2,v*1.14+.034*sin(a*3+v))
            # Do not transfer Klein's white specular glints as fixed pigment.
            vessel=sm((h-.7)*1.02)*sm((.13-b)*1.65)
            vein=sat(.32*vein+.8*vessel)
            tone+=.065*np.minimum(b,.93)+.054*r+.022*np.minimum(l,.61)+.025*e
            height=.75*height+.117*b+.112*r-.067*vessel
            high=.58*high+.056*l+.055*e
            pigment=sm(.34+.23*h+.29*sub)*.24
        sinew=self.noise(84,13,p+.002*mi)
        draw=sm(.09+.46*bunch+.19*mi+.18*g)
        dark=bell((bunch+.34*mi+.09*g)/.33)*sm(.26+.44*ma)
        cordage=.54*sm((.63-v)/.43)+.33*sm((v-.5)/.32)+.28
        height+=cordage*(.23*sinew+.12*fil-.41*dark+.36*draw)
        tone+=(.048*sinew-.12*dark+.13*draw+.03*fil)*cordage+.031*rib
        col=ramp('210f20','772633','c1664c',tone)
        col=mix(col,'40112b',.58*vein+.15*hollow+pigment)
        col=mix(col,'d39573',sat(.13*pores+.030*edge+.09*draw))
        col=mix('661e2a',col,.35+.65*fade)
        col*=((.65+.35*shade)*(.982+.037*z-.13*(1-edge)))[...,None]
        if self.net:
            shadow=sm(.37-.44*rib+.14*mi+.11*g)
            branches=sm((h-.42)*1.4)*sm((.36-b)*1.27)*fade
            col=mix(col,'360e22',.28*shadow+.38*branches)
            glow=sm(.12+.37*draw+.29*rib+.14*mi+.21*r)
            col=mix(col,'bb4651',sat(.305*glow+.070*fade))
            col*=((.92+.094*fade+.054*l+.023*fil))[...,None]
            height+=.16*draw-.17*branches
        ht=(height+high)*(.28+.72*fade)
        rough=.518+.035*ma+.034*mi+.029*g+.027*fil-.034*rib+.032*vein
        ao=.69+.29*shade-.078*dimple-.10*(1-edge)
        crease=fade*sat(.28+.76*hollow+.56*press+.18*mi)
        dent=fade*sat(.38+.55*hollow+.55*press+.24*mi-.39*bunch)
        secondary=crease*(.52*bunch+.23*cord+.13*fil+.18*mi-.45*dimple)-.72*dent
        self.extra=(secondary,dent,fade*(.53+.47*tension))
        return col,ht,rough,ao
    def throat(self):
        u,v,a=self.u,self.v,self.a
        ma,mi,g,z=self.wide,self.mid,self.grit,self.grain
        q=u+.004*ma+.0017*mi
        fil=self.noise(183,22,q)
        cord=self.noise(79,9,q)
        pleat=cos(5*(a-T*13/85-T*.1))
        gum=bell((pleat-.37)/.38)
        folds=sin(20*a+.41*sin(10*a)+.34*mi+1.62*v)
        wet=sm((v-.047+.013*mi+.007*g)/.185)
        fine=.031*fil+.025*g+.048*mi
        ht=.116*fil+.13*cord+.08*mi+.027*z+.22*folds+.12*g+.35*gum
        tone=.505+fine+.048*ma+.064*cord+.07*folds+.052*pleat+.115*gum
        if self.net:
            b,l,h=self.klein('lip',q*4,v*.57+.03*ma)
            tone+=.082*b+.032*l
            ht=.82*ht+.19*b+.09*l
        col=mix(ramp('633324','b57248','eab886',tone),ramp('370c20','922638','dd6b58',tone),wet)
        dark=sm((v-.50)/.445)
        col*=((1-.82*dark)*(.985+.021*z))[...,None]
        col*=((1+.068*cord+.035*fil+.035*mi))[...,None]
        if self.net:
            col=mix(col,'4a0b27',.24*wet)
            col=mix(col,'e78365',.21*gum*wet*(1-dark))
            col*=((.97+.052*b+.032*l))[...,None]
        return col,ht,.49-.226*wet+.037*mi+.043*cord+.06*dark,1-.75*dark
    def tooth(self):
        u,v=self.u,self.v
        stria=self.noise(42,5,u+.009*self.wide)
        tooth=.24+.92*v+.028*stria+.045*self.mid
        col=ramp('633225','cd974e','ffe3ab',tooth)
        col=mix(col,'8a3026',sm((.31-v)/.26))
        return col,.07*stria+.026*self.grit,.58-.23*v+.027*self.mid,.59+.41*sm(v/.65)
def normals(ht,s=1.):
    b=blur(ht,.68)
    dx=(np.roll(b,1,1)-np.roll(b,-1,1))*.5*s
    dy=-np.gradient(b,axis=0)*s
    return unit(np.stack((dx,dy,np.ones_like(dy)),axis=-1))
def write(path,a):
    assert np.isfinite(a).all()
    ok,x=cv.imencode('.png',np.rint(a[::-1,:,::-1]).clip(0,255).astype('uint8'),[cv.IMWRITE_PNG_COMPRESSION,5])
    assert ok
    x.tofile(path)
def generate(w,out,kind):
    then=time.monotonic()
    out.mkdir(parents=True,exist_ok=False)
    images={k:np.zeros((2048,2048,3),dtype='f')for k in ['Hide','ORM','Relief']}
    # The armor and edge rectangles are unreferenced on Valve01.
    images['Relief'][:]=[127.5,127.5,255]
    images['ORM'][:]=[255,191,0]
    for name in ['body','sheath','sac','throat','tooth']:
        t=Tile(w,name,kind)
        col,ht,rough,ao=getattr(t,name)()
        strength={'body':2.17,'sheath':1.94,'sac':1.92,'throat':1.31,'tooth':.82}[name]
        normal=normals(ht,strength)
        orm=np.stack((sat(ao),np.clip(rough,.24,.92),np.zeros_like(ao)),axis=-1)
        x,y,a,b=old.ATLAS[name]
        for k,r in zip(images,[col,255*orm,(normal+1)*127.5]):
            images[k][y:b,x:a]=np.pad(np.pad(r,((0,0),(9,9),(0,0)),mode='wrap'),((9,9),(0,0),(0,0)),mode='edge')
        if name=='sac' and kind=='B':
            h,dent,full=t.extra
            xy=normals(h,1.8)[:,:,:2]
            extra=np.dstack((.5+.5*xy,dent,full))
            ok,buf=cv.imencode('.png',np.rint(sat(extra[::-1,:,[2,1,0,3]])*255).astype('uint8'))
            assert ok
            buf.tofile(out/'Wrinkle.png')
        print(kind,name,round(time.monotonic()-then,2),col.mean((0,1)).round(1),float(rough.mean()),flush=True)
    for k,img in images.items():write(out/(k+'.png'),img)
if __name__=='__main__':
    w=Path(sys.argv[1])
    for key in sys.argv[3:]:generate(w,w/sys.argv[2]/key,key)
