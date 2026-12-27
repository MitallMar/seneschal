"""M3 geometry. Raised sacrum and creased hide behind a worn mineral cutting surface."""
import numpy as np
from .actions import unit, smooth, UP
from .surface import Surface, PI, circle, power


def body(mesh, a):
    # Longitudinal widths, underside, ridge, fold darkness. Blended across the spine.
    rows = [
        (-.80,.24,.77,1.15,.85),(-.74,.44,.60,1.33,.96),(-.63,.58,.53,1.47,1.),
        (-.54,.650,.52,1.54,1.02),(-.48,.683,.49,1.56,1.),(-.405,.71,.475,1.582,1.),
        (-.35,.687,.49,1.566,.98),(-.325,.651,.521,1.531,.78),(-.29,.666,.51,1.55,1.),
        (-.217,.676,.51,1.58,1.04),(-.125,.63,.54,1.568,1.),(-.081,.591,.558,1.537,.84),
        (-.054,.592,.55,1.545,.98),(.035,.57,.566,1.53,1.),(.125,.515,.59,1.516,.99),
        (.175,.49,.611,1.51,.91),(.197,.455,.631,1.49,.72),(.225,.475,.606,1.521,.97),
        (.26,.471,.62,1.55,1.),(.286,.45,.63,1.54,.81),(.31,.459,.62,1.57,.96),
        (.35,.476,.615,1.631,1.03),(.394,.48,.607,1.645,.99),(.419,.45,.627,1.616,.78),
        (.46,.49,.59,1.662,1.),(.525,.51,.57,1.693,1.03),(.574,.503,.552,1.681,.95),
        (.598,.479,.571,1.666,.81),(.628,.508,.55,1.699,1.),(.702,.524,.546,1.705,1.03),
        (.785,.513,.567,1.68,1.),(.883,.478,.598,1.605,.92),(.96,.41,.685,1.504,1.),
        (1.03,.319,.839,1.417,.99),(1.084,.20,.984,1.333,.91),(1.102,.105,1.07,1.269,.86)]
    rings,tones=[],[]
    t = circle(44)
    for j,(y,w,lo,hi,val) in enumerate(rows):
        top = np.cos(t)
        x = w*power(np.sin(t),.92)*(1+.016*np.sin(5*t+y*13)+.014*np.cos(9*t-y*8))
        z = (hi+lo)/2+(hi-lo)*.5*power(top,.951)+.007*np.cos(6*t+7*y)+.005*np.sin(11*t+3*y)
        z -= (.016+.012*np.sin(6*y))*np.exp(-30*(1-top))
        band = y+.029*np.sin(t*2+.16)*np.cos(y*7)+.018*np.sin(t*3-y*2)
        rings.append(np.stack([x,band,z],1)*a.scale)
        tones.append((.905+.122*top+.031*np.cos(3*t+y*5))*val)
    def skin(p):
        k=float(smooth((p[1]/a.scale[1]+.17)/.54))
        return {"hips":k,"chest":1-k}
    mesh.loft("mantle",skin,"back",a.scale*[0,-.856,.964],rings,a.scale*[0,1.128,1.193],tone=tones)
    def tail_owner(p):
        if "tail_tip" not in a.bones:
            return "tail"
        mix=float(smooth(.5+(p[1]-a.home("tail_tip")[1])/(.105*a.scale[1])))
        return {"tail":1-mix,"tail_tip":mix}
    mesh.sweep("tail",tail_owner,"hide",a.scale*[0,.92,1.176],a.scale*[0,1.26,1.296],
               [(t,r*a.scale[0],r*a.scale[2]) for t,r in
                [(.08,.098),(.23,.137),(.36,.121),(.42,.095),(.48,.108),(.58,.095),(.78,.069),(.91,.042),(.97,.021)]],
               n=18,exponent=.89)


def leg(mesh, animal, k):
    a,b,c,d,pole,side,lengths,row,group = animal.limbs[k]
    front = k[1:]=="1"
    size = animal.spec["size"]
    sx,sy,sz = animal.scale
    rad = np.array(row["radius"])*(.65*sx+.35*sz)*(size["forearm"] if front else 1.)
    U,L,F = [name+"."+k for name in ("upper","lower","foot")]
    def organic(i,t,v,ring,center):
        fac = .014*np.sin(5*v+6*t)+.023*np.cos(3*v-7*t)+.012*np.cos(8*v-9*t)
        return ring+(ring-center)*fac[:,None]
    prof = [(.027,.37),(.081,.68),(.15,.915),(.235,1.035),(.32,1.09),
            (.395,1.06),(.432,.986),(.458,1.004),(.536,.952),(.614,.856),
            (.68,.803),(.76,.849),(.822,.802),(.902,.65),(.962,.43),(.991,.19)]
    direction = unit(b-a)
    mesh.sweep("shoulder."+k,U,"hide",a-.86*rad[0]*direction,b+.83*rad[0]*direction,
               [(t,r*rad[0],r*rad[0]*1.09,.0,.045*np.sin(PI*t),.91 if i==6 else 1.)
                for i,(t,r) in enumerate(prof)],hint=(0,1,0),n=24,warp=organic,exponent=.91)
    direction = unit(c-b)
    prof = [(.018,.28),(.055,.614),(.126,.875),(.227,1.01),(.294,1.075),(.359,1.115),(.396,1.095),
            (.435,1.058),(.482,1.087),(.55,1.056),(.65,.978),(.727,.841),(.748,.786),(.788,.809),
            (.812,.779),(.84,.701),(.86,.738),(.89,.71),(.927,.62),(.96,.498),(.991,.218)]
    mesh.sweep("forearm."+k,L,"hide",b-.83*rad[1]*direction,c+.44*rad[1]*direction,
               [(t,r*rad[1],r*rad[1]*(1.11 if front else .94),.0,.021*np.sin(PI*t),.75 if i in (7,12,15) else 1.)
                for i,(t,r) in enumerate(prof)],hint=(0,1,0),n=24,warp=organic,exponent=.89)
    fw,fl,fh = row["foot"]*np.array([sx,sy,sz])
    # Wide pressure pad with a nearly flat sole, rounded leading edge and separate toes.
    t=circle(24)
    def pad(label,x0,x1,y0,y1,w,h,top,kind):
        rings,tones=[],[]
        for f,r in [(.02,.24),(.08,.61),(.18,.86),(.36,.996),(.5,1.),(.67,.96),(.81,.8),(.93,.52),(.98,.283)]:
            x=x0+(x1-x0)*f+w*r*power(np.sin(t),.83)
            y=np.full_like(x,y0+(y1-y0)*f)
            neck=h*(1+top*f)
            z=neck*(1+power(np.cos(t),.72)*r)
            rings.append(d+np.stack([x,y,z],1))
            tones.append(.84+.17*np.cos(t))
        mesh.loft(label,F,kind,d+[x0,y0,h],rings,d+[x1,y1,h*(1+top)],tone=tones,priority=.91)
    pad("pad."+k,0,0,-.66*fl,1.15*fl,fw,.62*fh,.57,"hide")
    count = 4 if front else 3
    for i,f in enumerate(np.linspace(-1,1,count)):
        x = .763*f*fw
        y = (-1.09+.13*f*f)*fl
        w = fw*(.269 if front else .353)
        pad(f"digit.{k}.{i}",x,x*.66,y,-.066*fl,w,.365*fh,.34,"hide")
        mesh.oval(f"nail.{k}.{i}",F,"nail",d+[x,y+.033*fl,.33*fh],
                  (w*.687,.125*fl,.176*fh),n=12,m=7,exponent=.8)
    if not front:
        mesh.oval("heel."+k,F,"hide",c+[0,0,-.044*sz],(.114*sx,.124*sy,.132*sz),n=18,m=10)


def crown(mesh,a):
    scale = a.scale
    tool=a.spec["tool"]
    bowl=tool["type"]=="bowl"
    t=circle(56)
    s,c=power(np.sin(t),.919),power(np.cos(t),.745)
    # From the cutting edge to the shoulders. The bowl has a depressed working seat
    # and two separately measured tusks. The wedge has a central raised ridge.
    rows=[(-1.85,.124,.389,.423),(-1.823,.139,.388,.47),(-1.78,.154,.391,.542),
          (-1.711,.177,.394,.62),(-1.61,.216,.401,.710),(-1.50,.261,.421,.805),
          (-1.395,.309,.46,.91),(-1.278,.347,.503,1.025),(-1.16,.411,.534,1.136),
          (-1.06,.45,.566,1.216),(-.953,.497,.58,1.307),(-.86,.534,.601,1.385),
          (-.756,.543,.641,1.447),(-.633,.533,.697,1.491),(-.495,.489,.745,1.512),
          (-.349,.39,.828,1.48),(-.246,.254,.92,1.421),(-.165,.124,1.02,1.34)]
    widths=[.50,.78,.92,1.,1.095,1.13,1.14,1.14,1.148,1.17,1.18,1.2,1.185,1.15,1.075,.886,.62,.34]
    floor=[.416,.451,.466,.481,.491,.534,.643,.772,.914,1.04,1.182,1.289,1.395,1.461,1.499,1.478,1.42,1.34]
    bowls=[.414,.45,.548,.694,.824,.919,.977,1.087,1.161,1.241,1.328,1.382,1.445,1.457,1.394,1.28,1.22,1.193]
    rings,tones=[],[]
    for j,(y,w,bot,top) in enumerate(rows):
        if bowl:
            w=.5*widths[j]*tool["width"]
            top=bowls[j]
            bot=bot-.008
            # The inside runs low through the centre. The underside is a separate arch.
            z=np.where(c>=0,top+(floor[j]-top)*np.maximum(0,c)**1.62,
                       top+(bot-top)*np.maximum(0,-c)**.61)
            w*=1-.15*smooth((j-10)/5)
        else:
            w *= tool["width"]/.254
            z=bot+(top-bot)*(.5+.5*c)
            z+=.043*max(0,min(1,j/6))*np.exp(-28*(1-np.cos(t)))
            z-=.026*smooth(j/5)*np.exp(-115*(np.abs(s)-.47)**2)*np.maximum(0,c)
        var=np.sin(5*t-4*y)*.006+np.sin(11*t+7*y)*.003
        x=s*w*(1+var)
        yc=y+.010*np.sin(5*t)*min(1,j/4)-.016*s*s*min(1,j/6)
        if bowl:
            # Match both sides of the rolled lip. Independent jitter can invert the bevel.
            x=s*w
            yc=y-.008*s*s*min(1,j/5)
            z+=.032*c*(1-c*c)*min(1,j/5)
        else:
            z+=var*min(1,j/3)*np.abs(s)
        rings.append(np.stack([x,yc,z],axis=1)*scale)
        tones.append(.926+.075*c+.04*np.cos(7*t+1.9*y)+.033*np.sin(10*t-1.6*y))
    mesh.loft("scoop" if bowl else "keel","wedge","ivory",a.points["edge"],rings,
              np.array([0,-.127,1.20])*scale,tone=tones,priority=1.38)
    # Lip, throat and lower jaw are separate from the mineral forehead.
    mesh.sweep("mouth","jaw","mouth",scale*[0,-1.548,.393],scale*[0,-.492,.817],
           [(t,x*scale[0],z*scale[2],0,dz*scale[2]) for t,x,z,dz in [
            (.044,.102,.017,.007),(.154,.208,.027,-.004),(.28,.276,.039,-.012),
            (.47,.333,.063,-.018),(.67,.37,.09,.005),(.79,.33,.13,.003),(.92,.211,.075,.0)]],n=24)
    mesh.sweep("mandible","jaw","hide",scale*[0,-1.551,.366],scale*[0,-.44,.78],
             [(t,x*scale[0],z*scale[2],0,dz*scale[2]) for t,x,z,dz in [
             (.04,.107,.023,.0),(.146,.196,.044,-.012),(.267,.244,.075,-.02),(.431,.314,.095,-.044),
             (.585,.369,.113,-.069),(.704,.382,.15,-.052),(.81,.316,.171,-.04),(.957,.178,.134,-.008)]],
             n=26,exponent=.875)
    if bowl:
        for side,letter in [(-1,"R"),(1,"L")]:
            tip=a.points["tusk."+letter]
            rings,tones=[],[]
            section=circle(24)
            for u in np.linspace(.035,.965,17):
                width=tool["width"]/.886
                p=tip/scale*(u)+np.array([side*.395,-1.54,.552])*(1-u)
                p+=np.array([side*width*.127*np.sin(PI*u),-.101*np.sin(PI*u),.031*np.sin(PI*u)])
                r=.126*(1-u)**.651+.009
                x=r*power(np.sin(section),.926)
                y=r*1.22*power(np.cos(section),.931)
                z=-.08*y-.46*x*np.cos(PI*u)*side
                rings.append((p+np.stack([x,y,z],1))*scale)
                tones.append(1+.061*np.cos(section*4+.9*u))
            mesh.loft("horn."+letter,"wedge","horn",scale*[side*.375,-1.54,.526],
                      rings,tip,tone=tones,priority=1.45)


def create(animal):
    mesh=Surface(animal.bones)
    body(mesh,animal)
    for k in animal.limbs:
        leg(mesh,animal,k)
    crown(mesh,animal)
    mesh.atlas(animal.spec["look"]["side"])
    return mesh
