"""Paint in millimetres on both LODs. A second finish changes dye, trim and heraldry."""
import numpy as np
from equipment.texture import noise, smooth
from forms import MATERIALS

# Colour in sRGB bytes, then roughness and metalness.
PALETTE={
    'Steel':(115,132,147,.375,.78), 'Edge':(165,186,202,.29,.80),
    'Iron':(51,57,65,.465,.66), 'Brass':(201,141,63,.355,.73),
    'Oak':(141,77,39,.63,.01), 'Hide':(150,77,39,.57,.01),
    'Wrap':(79,40,26,.63,.015), 'Bone':(210,160,91,.58,.02),
    'Lacquer':(147,50,27,.56,.02)
}
IVORY=(234,207,151)
PITCH=(52,31,26)
INDIGO=(32,53,79)
RUST=(152,57,33)

def stripe(u,w,aa=.95):
    return 1-smooth(abs(u),w-aa,w+aa)

def blend(c,col,f):
    return c+(np.array(col,dtype=np.float32)-c)*np.clip(f,0,1)[:,None]

def wood(x,z,p):
    # Saw cuts and growth rings with an occasional elongated knot.
    knot=np.exp(-((x-37.)%141.-70.)**2*.0018-((z+34.)%303.-152.)**2*.00052)
    u=x+2.6*noise(.028*x,.008*z)+1.2*noise(.061*x,.013*z)+.8*p+13*knot
    wave=np.sin(u*1.65+.74*noise(.106*x,z*.021))
    grain=np.sin(.42*u+noise(.05*x,.007*z))
    pores=np.minimum(0,noise(.71*u,.036*z)+.35)
    return 6.7*wave+6.6*grain+23*pores+12*noise(.21*u,.019*z)-33*knot

def eddy(x,z,r,alt,n,a,base):
    # Two opposed river crests, hand-cut breaks inside a narrow pinstripe.
    d=np.hypot(x,z)
    t=np.arctan2(z,x)
    R=r['diameter']/2-r['lip']-7
    B=r['boss']+18
    u=(d-B)/(R-B)
    v=(2*t-4.1*u+.30*np.sin(t*2)+.18)%(np.pi*2)
    cream=np.float32((229,198,139) if not alt else (202,210,164))
    c=blend(base,(152,44,23) if not alt else (29,92,81),np.ones_like(u))
    p=u+.006*n+.003*a
    if not alt:
        band=(1-smooth(v,.44+.99*p,.49+.99*p))*smooth(v,.01,.05)*smooth(p,.15,.85)
        band*=smooth(p,.025,.10)*(1-smooth(p,.85,.9))
        tail=stripe(v-1.24-p*.89,.056,.02)*smooth(p,.37,.53)*(1-smooth(p,.81,.88))
        cut=stripe(v-.26-p*.22,.060,.017)*smooth(p,.36,.83)
        c=blend(c,(64,28,21),stripe(p-.83,.045,.009)*.78)
        c=blend(c,cream,np.maximum(band*(1-cut),tail))
    else:
        phase=np.cos(6*t+1.85*u)
        c=blend(c,(25,49,46),stripe(p-.50,.235,.011))
        c=blend(c,cream,stripe(phase-3*(p-.49),.22,.04)*stripe(p-.5,.29,.02))
        c=blend(c,(205,135,58),stripe(phase+3*(p-.49),.112,.03)*stripe(p-.5,.29,.02))
    c=blend(c,cream,stripe(p-.135,.015,.01)+stripe(p-.92,.018,.009))
    c=blend(c,PITCH,1-smooth(d-B,-2,7)+smooth(d-R,-5,1))
    return c

def deep(x,z,d,r,alt,n,a,base):
    w=r['width']/2
    h=r['height']
    top=257+.12*(h-754)
    dx=np.abs(x)
    u=dx/w
    v=(z+h-top)/h
    face=(d>118-r['bow']*u**2)
    # The slats continue on the concave side. Keep the two pale cuts on the obverse only.
    elm=(40,79,80) if not alt else (123,46,34)
    c=blend(base,elm,face*.96)
    jit=.7*n+1.3*a
    lozenge=dx/94+np.abs(z)/132
    path=z+239-1.12*dx+jit
    rim=1-smooth(w-dx,19,32)
    # Keep both chisel cuts on the left shoulder even at the narrowest parameter setting.
    q=x+.575*w-.47*(z-100.)+jit*.5
    sign=stripe(q+25,13,1.3)
    sign2=stripe(q-25,13,1.3)
    marks=(sign+sign2)*stripe(z-.09*(x+.575*w)-103+1.4*n,52,2)
    if not alt:
        bands=np.maximum(stripe(path,5),stripe(path+22,1.7))
        ink=np.maximum(marks,bands)
        shade=1-smooth(path,-39,-28)
        c=blend(c,(18,43,52),shade*face)
        c=blend(c,IVORY,ink*face*.98)
        c=blend(c,(189,128,62),stripe(lozenge+.007*n-1.43,.017,.007)*face)
    else:
        c=blend(c,(52,32,38),smooth((.71-v)*h+dx*.42,-12,9)*face*.85)
        c=blend(c,IVORY,(stripe(path-26,15)+stripe(path+6,3)+marks)*face)
        c=blend(c,(186,128,61),stripe(path+128,7)*face)
    c=blend(c,(27,19,17),face*(1-smooth(lozenge,1.12,1.24)+.85*rim))
    return c

def gate(x,z,r,alt,n,a,base):
    w=r['width']/2
    v=(z-.275*r['height'])/r['height']
    u=abs(x)/w
    shake=.9*n+1.45*a
    # Alternating glazed shields of the two leaves. A single broken painted path crosses the joints.
    field=(211,188,140) if not alt else (49,62,65)
    ink=INDIGO if not alt else (189,117,43)
    c=blend(base,field,np.ones_like(z))
    p=(v+.442)*r['height']-abs(x)*.77+shake
    c=blend(c,ink,1-smooth(p,-24,-20))
    c=blend(c,ink,stripe(p-44,19)+stripe(p-11,4))
    c=blend(c,(185,68,31) if not alt else (227,203,149),stripe(p+56,8))
    # A rock-cut channel widens at the foot.
    shoe=(v+.75)*r['height']+.49*abs(x)+shake
    c=blend(c,field,stripe(shoe,23)+stripe(shoe+49,3))
    c=blend(c,ink,stripe(shoe-8,3))
    q=x-.45*(z-105)+shake
    double=(stripe(q-82,11)+stripe(q-123,11))*stripe(z-.20*x-86,52)
    c=blend(c,RUST if not alt else IVORY,double)
    c=blend(c,(53,35,27),.57*(1-smooth(w-abs(x),22,36)+1-smooth(abs(x),r['backbone']*.46,r['backbone']*.60)))
    return c

def paint(field,recipe,low):
    code=recipe['code']
    base=np.ones((2,*field.shape[:2],4),np.float32)
    orm=np.ones_like(base)
    relief=np.zeros((2,*field.shape[:2]),np.float32)
    for k,key in enumerate(MATERIALS):
        mask=field[:,:,3]==k
        if not mask.any():continue
        x,y,z,_,axis,edge,bevel,_,_=field[mask].T
        d=-y
        u=x+.46*y
        v=z-.33*y
        macro=noise(.018*u,.015*v)
        swirl=noise(.095*u+.7*macro,.066*v)
        salt=noise(.51*u,.58*v)
        rand=noise(.98*u,.81*v)
        stroke=noise(.103*(u-.48*v),.022*v)
        red,green,blue,rough,metal=PALETTE[key]
        tex=np.float32((red,green,blue))
        tone=10*macro+6*swirl+4*salt+3*rand+37*edge+9*bevel
        height=.043*swirl+.04*rand+.021*salt+.21*edge
        wear=smooth(.79*salt+.33*macro+.39*swirl+.19*rand,.96,1.52)
        scuff=stripe(((u+.31*z+macro*2)%77)-32,1.2,.7)*smooth(.9*macro+.55*swirl,.43,1.32)
        metalness=np.full_like(x,metal)
        gloss=rough-.081*edge+.037*swirl+.027*salt
        if key in ['Steel','Iron','Edge','Brass']:
            # Burnished glints, darkened seats and a handful of tool marks.
            # Opposed planes keep the ridge and sides of the boss free of projection streaks.
            cold=noise(.28*(x-.77*y),.27*(z+.39*y))
            fine=noise(.65*(x-.42*y),.72*(z+.71*y))
            hammered=np.maximum(0,(noise(.21*u,.25*v)+cold)*.64-.48)
            tone=7*macro+6*swirl+8*stroke+7*(salt+cold)+5*fine+41*scuff-19*hammered+18*bevel+48*edge
            height=.058*(salt+fine)+.03*(swirl+cold)-.14*hammered-.14*scuff+.19*edge
            gloss-=.048*stroke+.035*bevel
            if key=='Steel' and code=='E35':
                tex=np.float32((83,97,111))
            if key=='Steel' and code=='E36':
                tex=np.float32((77,87,105))
        if key=='Wrap':
            angle=recipe['cant']*np.pi/180.
            x,z=np.cos(angle)*x+np.sin(angle)*z,-np.sin(angle)*x+np.cos(angle)*z
            phase=(z+2.55*np.arctan2(y,x))%16.
            seam=stripe(phase-7,1.,.55)*(abs(z)<73)
            tone+=-36*seam+18*stripe(phase-5,1.6)+7*swirl
            height+=.09*salt-.24*seam
        if key in ('Hide','Bone'):
            tone+=9*swirl+5*stroke-23*wear
            height+=.094*salt+.045*rand
            if key=='Bone':
                dist=np.hypot(x,z)
                angle=np.arctan2(z,x)
                seam=stripe(dist-recipe['diameter']/2+recipe['lip']-5,1.6)
                stitches=smooth(np.cos(angle*88),-.18,.16)*seam
                tone+=-25*seam-62*stitches
                height+=-.15*seam+.2*stitches
        if key=='Oak' or (key=='Lacquer' and code=='E36'):
            grain=wood(z,x,macro) if code=='E36' and key=='Lacquer' else wood(x,z,macro)
            tone+=grain*.85+3*stroke
            height+=.004*grain
            if code=='E12':
                w=recipe['width']/2
                t=(x+w-6.)/((2*w-12.)/7.)
                seam=1-smooth(abs(t-np.round(t)),.006,.052)
                tone+=11*np.sin(np.floor(t)*2.65)-33*seam
                height-=.25*seam
            if code=='E35':
                tone-=44*stripe(((x+24)%48)-24,1.05)
        if key=='Lacquer':
            height+=.081*salt+.018*rand
            tone+=5*swirl+3*salt
        for alt in (0,1):
            c=np.broadcast_to(tex,(len(x),3)).copy()
            if key=='Steel' and alt:
                c=blend(c,(74,96,116) if code=='E12' else (152,160,164),np.full_like(x,.87))
            if key=='Brass' and alt:
                c=blend(c,(188,168,113),np.full_like(x,.62))
            if key=='Lacquer' and code=='E35':
                c=eddy(x,z,recipe,alt,salt,macro,c)
            if code=='E12' and key=='Oak':
                c=deep(x,z,d,recipe,alt,salt,macro,c)
            if key=='Lacquer' and code=='E36':
                c=gate(x,z,recipe,alt,salt,macro,c)
                floor_y=recipe['height']*.275-recipe['height']
                c=blend(c,(57,41,38),.6*(1-smooth(z-floor_y,45,138)))
            if key in ('Oak','Lacquer'):
                c=blend(c,(168,100,51),.31*wear+.68*scuff)
            rgb=c+tone[:,None]*np.float32([1,.95,.87])
            base[alt,mask,:3]=np.clip(rgb/255.,.018,.993)
            orm[alt,mask,1]=np.clip(gloss,.24,.84)
            orm[alt,mask,2]=metalness
            relief[alt,mask]=height
    result=[]
    for i in range(2):
        gy,gx=np.gradient(relief[i])
        amp=.62 if low else .96
        normal=np.ones_like(base[i])
        n=normal[:,:,:3]
        n[:]=np.stack((-amp*gx,-amp*gy,np.ones_like(gx)),axis=2)
        n[:]=.5+.5*n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.0001)
        result.append((base[i],orm[i],normal))
    return result
