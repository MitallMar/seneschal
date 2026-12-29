"""Shape only the outer skin over the unchanged 3.2 m centreline and original bind rig."""
import numpy as np
from pattern import BANDS,L,N,STEP,pose,dimensions,unit,hump,soft,around,smooth
from spine import tusk,tusk_r,radius
from form import joint,basis
TAU=2*np.pi

def lay_out(s,a):
    # Piecewise monotone arc distances. Never let a slanted cuff fold a neighbouring row back.
    x=np.r_[0.,(BANDS[:,None]+np.array([-.025,0.,.025])).ravel(),L]
    t=x[:,None]
    target=around(t,a)[0]
    target[0]=0.;target[-1]=L
    assert np.min(np.diff(target,axis=0))>.006
    return np.stack([np.interp(s,x,dst) for dst in target.T],axis=1)

def skin_weights(d):
    # Cubic compact support over four neighboring poses. Duplicates at the ends are merged.
    f=d/STEP
    j=int(np.floor(f)); u=f-j
    w=[(1-u)**3/6,(4-6*u*u+3*u**3)/6,(1+3*u+3*u*u-3*u**3)/6,u**3/6]
    out={}
    for i,wt in enumerate(w):
        name=joint(max(0,min(N,j+i-1)))
        if wt>1e-8:out[name]=out.get(name,0.)+wt
    return out

def coarse_wave(a,d):
    return np.sin(2*a+18*d)+.72*np.cos(5*a+11*d)

def trunk(v,s,n,weights):
    p,F,_=pose('M5_Cinch',0)
    a=np.arange(n)[None,:]*TAU/n
    x=np.cos(a); z=np.sin(a)
    d=lay_out(s,a)
    step=np.diff(d,axis=0)
    assert step.min()>0
    _,gap,idx,seed,lip,width=around(s[:,None],a)
    i=np.minimum((d/STEP).astype(int),N-1)
    k=(d/STEP-i)[...,None]
    ctr=p[i]*(1.-k)+p[i+1]*k
    M=F[i]*(1.-k[...,None])+F[i+1]*k[...,None]
    f=unit(M[:,:,:,1]);up=unit(np.cross(M[:,:,:,0],f))
    side=np.cross(f,up)
    back=soft(-.48,.15,z)
    crown=soft(.28,.99,z)
    # Large muscular swells, two long tendon ridges, short creases and flattened bearing surface.
    phase=d*TAU
    dome=hump((abs(x)-.54-.055*np.sin(phase*1.6))/.22)*back
    centre=hump(x/.27)*crown
    rise=.0019*np.sin(phase*2.35+.78*np.cos(2*a))+.0021*np.sin(phase*.92+.48)
    ventral=soft(-.37,-.98,z)
    pressure=soft(.19,.62,d)*(1-soft(2.33,2.77,d))
    core=radius(d)
    soften=soft(.016,.039,abs(gap))
    pleat=np.sin(d*TAU/.043+.57*np.sin(4*a+11*d)+.46*np.cos(3*a-20*d))
    folds=(.00086*pleat-.00123*pleat**4+.00053*np.sin(phase*39+5*a))*soften
    foldroot=-.0019*hump((abs(gap)-.028)/.005)
    muscular=.0041*dome+.0028*centre+rise+.0013*np.sin(2*a+phase*.93)+.0023*soften
    humpneck=.012*hump((d-3.028)/.109)*back+.0045*hump((d-.18)/.127)*back
    # The upper and outer edge take the relief. The flanks stay within the shoe gauge.
    peak=soft(.027,.006,abs(gap))*(.0102+.0020*np.cos(seed*1.41)+.0053*crown)
    peak+=.0023*hump((gap-.012)/.006)*back
    profile=peak*lip*(1.+.081*np.sin(a*7+seed)+.057*np.sin(a*13-d*11))
    r=core+muscular+folds+foldroot+profile+humpneck
    guard=core+.0079+.0002*np.cos(3*a+seed)
    flat=np.minimum(r,guard)
    flankpress=pressure*soft(.54,.91,abs(x))
    r=r*(1.-flankpress)+flat*flankpress
    # The two bearing collars keep their full inner lips against the cuffs.
    contact=(.00185*hump((s[:,None]-1.240)/.028)+.00234*hump((s[:,None]-2.091)/.029))
    r+=contact*soft(.77,.98,x)
    # A supple central tendon, alternating ridges and a receding collar near each root.
    r+=.0020*centre+.0015*dome-.0019*hump((gap+.029)/.007)*back
    r+=.0023*soften*back*np.sin(phase*1.44+.55*coarse_wave(a,d))*(1.-flankpress)
    xx=x*r*(1.+.03*back*(1.-pressure))
    # Angular scutes and a pale, slightly wider, compressed ventral tread.
    zz=z*r
    foot=core*.89*1.
    zz=np.maximum(zz,-foot+.00014*soften*(1+np.cos(phase*36)))
    zz+=.0010*ventral*np.cos(4*a+phase*1.72)
    zz=np.maximum(zz,-foot)
    # Recess the buried trunk cap. The cheek folds, not a cut cylinder, meet the horns.
    bridge=1.-.84*soft(3.128,3.200,d)
    ctr=ctr-.024*soft(3.153,3.2,d)[...,None]*f
    v[:n*len(s)]=(ctr+(side*xx[...,None]+up*zz[...,None])*bridge[...,None]).reshape(-1,3)
    weights.extend(skin_weights(t) for t in d.ravel())
    print('MATERIAL ROWS',len(s),'min axial pitch',step.min(),'max tilt',np.max(abs(d-s[:,None])))

def organs(v,parts):
    p,F,_=pose('M5_Cinch',0)
    for name,(start,end,n) in parts.items():
        if name=='trunk':continue
        row=v[start:end].reshape(-1,n,3)
        ctr=row.mean(axis=1,keepdims=True)
        a=np.arange(n)[None,:]*TAU/n
        t=np.linspace(0,1,len(row))[:,None]
        # Sculpt only surfaces of the existing organs. No change to jaw pivots or anchor bones.
        if name.startswith('jaw'):
            striation=.057*np.sin(a*3+2*t)+.042*np.sin(a*5-3*t)
            bevel=.06*np.cos(4*a)+.035*np.cos(8*a)
            notches=-.20*hump((t-.53-.012*np.cos(4*a))/.028)*soft(.3,1.,np.cos(a*2))
            tooth=.12*hump((t-.41)/.027)+.076*hump((t-.275)/.034)+.093*hump((t-.566)/.025)
            scale=1.+(.093+striation+bevel+notches+tooth)*soft(.10,.29,t)*(1.-soft(.75,.99,t))
            row[:]=ctr+(row-ctr)*scale[...,None]
        elif name.startswith('socket'):
            # Fold the lip around the emerging horn. The terminal disk lies inside the base.
            sign=-1. if name.endswith('_A') else 1.
            radius=np.array([.023,.031,.039,.043,.045,.042,.044,.046,.043,.044,.047,
                             .048,.048,.051,.052,.049,.039,.023])[:,None]
            ang=sign*(.095+1.00*soft(.23,.94,t))
            forward=np.concatenate((np.sin(ang),np.cos(ang),-.24*soft(.4,.99,t)),axis=1)
            forward=unit(forward)
            across=unit(np.cross([[0.,0.,1.]],forward))
            above=unit(np.cross(forward,across))
            cx=sign*(.018+.015*t+.040*t**3)
            cy=-.068+.151*t-.034*t**5
            cz=-.010*t**3
            root=np.stack((cx,cy,cz),axis=2)
            v1=above[:,None]*np.cos(a)[...,None]+across[:,None]*np.sin(a)[...,None]
            r=radius*(1.+.042*np.sin(7*a+4*t)*np.sin(t*np.pi)+.032*np.cos(3*a-4*t))
            row[:]=p[-1]+(root+v1*r[...,None])@F[-1].T
        elif name.startswith('grip'):
            scale=1.+.11*hump((t-.69)/.17)+.039*np.cos(5*a+3*t)-.066*hump((t-.43)/.06)
            row[:]=ctr+(row-ctr)*scale[...,None]
        elif name=='pad':
            raised=soft(.078,.106,row[:,:,2])
            row[:,:,2]+=raised*(.003*np.cos(5*a+1.6*t)+.0015*np.sin(t*21)+.002*np.cos(9*a))
        elif name.startswith('hook'):
            scale=1.+.050*np.cos(3*a+2*t)*soft(.74,.32,t)
            row[:]=ctr+(row-ctr)*scale[...,None]
