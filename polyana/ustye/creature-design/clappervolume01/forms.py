"""Solid proxy meshes from sampled joint positions, in centimetres."""
import sys,math,json
import numpy as np
from pathlib import Path
from scipy.interpolate import CubicSpline,make_interp_spline
from scipy.ndimage import gaussian_filter1d
from functools import lru_cache
from math import sin,cos,pi
V=np.array
Y=V([0,1.,0]);Z=V([0,0,1.]);X=V([1.,0,0])
def unit(d):
    return d/np.maximum(np.linalg.norm(d,axis=-1,keepdims=True),1e-8)
def lerp(a,b,f):return a+(b-a)*f
def step(a,b,t):
    t=np.clip((t-a)/(b-a),0,1)
    return t*t*(3-2*t)
@lru_cache(None)
def layout(n,k):
    i,j=np.indices((n-1,k))
    a=i*k+j;b=i*k+(j+1)%k
    return np.vstack([np.stack([a,b,b+k,a+k],axis=2).reshape(-1,4)])
def loft(p,material):
    n,k=p.shape[:2];v=p.reshape(-1,3)
    f=layout(n,k)
    faces=f.tolist()+[list(range(k-1,-1,-1)),list(range(k*(n-1),k*n))]
    if isinstance(material,str):colors=[material]*len(faces)
    else:
        colors=material.reshape(-1).tolist()
        colors.extend([colors[0],colors[-1]])
    return v,faces,colors
def merge(parts):
    done=0;vs=[];faces=[];mats=[]
    for v,f,c in parts:
        vs.append(v);faces.extend([[i+done for i in row] for row in f])
        done+=len(v);mats+=c
    return np.concatenate(vs),faces,mats
def ellipsoid(o,u,v,w,col,n=10,k=14):
    if np.cross(u,v)@w<0:v=-v
    a=np.linspace(-1.5,1.5,n)[:,None,None];b=np.arange(k)[None,:,None]*2*pi/k
    return loft(o+np.sin(a)*w+np.cos(a)*(np.cos(b)*u+np.sin(b)*v),col)
def rod(a,b,r,s,col,k=12):
    delta=b-a;axis=unit(delta);u=unit(np.cross(axis,Y));v=np.cross(axis,u)
    f=V([0.,0.,.04,.36,.78,.97,1.,1.]);rad=V([.12*r,.78*r,r,.66*r+.34*s,.29*r+.71*s,s,.75*s,.12*s])
    t=np.arange(k)[None,:,None]*2*pi/k
    center=a+delta*f[:,None]+axis*V([-.83*r,-.56*r,0,0,0,0,.54*s,.76*s])[:,None]
    return loft(center[:,None]+rad[:,None,None]*(np.cos(t)*u+np.sin(t)*v),col)
def creature(r):
    C,H=r['Thorax'];D=unit(H-C);U=np.cross(D,Y);N,T=r['Head'];K=unit(N-T);J=np.cross(K,Y)
    p=[]
    # Shared chest, shoulder and rump profile. Nose faces -X.
    points=[];ys=[];zs=[];ups=[]
    for u,y,z,h in [(-4.52,.38,.31,0),(-3.85,1.17,.97,.05),(-2.87,1.96,1.63,.19),
                     (-1.6,2.52,2.31,.27),(-.49,2.56,2.55,.28),(.22,2.42,2.49,.18)]:
        points.append(N+u*K+h*J);ys.append(y);zs.append(z);ups.append(J)
    for u,y,z,h in [(-3.02,2.67,2.76,.08),(-1.88,3.2,3.13,.02),(0,3.51,3.48,0),
                     (2.8,3.52,3.46,.01),(5.4,3.69,3.56,.18),(7.52,3.85,3.64,.35),
                     (9,3.15,3.03,.29),(10.1,2.04,1.95,.27),(10.68,.22,.21,.08)]:
        points.append(C+u*D+h*U);ys.append(y);zs.append(z);ups.append(U)
    L=len(points);q=np.linspace(0,L-1,36)
    interp=lambda a:CubicSpline(np.arange(L),a)(q)
    path=interp(points);up=unit(interp(ups))
    az=(np.arange(24)*2*pi/24)[None,:,None]
    verts=path[:,None]+np.cos(az)*interp(ys)[:,None,None]*Y+np.sin(az)*interp(zs)[:,None,None]*up[:,None]
    p.append(loft(verts,'ivory'))
    p.append(ellipsoid(T-.09*K,.56*Y,.42*J,.42*K,'nose'))
    for s in [-1,1]:
        side='L' if s>0 else 'R'
        o=N-2.34*K+J*.77+Y*(s*1.99)
        p.append(ellipsoid(o,.455*J,.445*K,.385*Y,'black'))
        p.append(ellipsoid(o+.315*s*Y+.13*J-.08*K,.076*J,.077*K,.056*Y,'milk',6,8))
        ear=N-.58*K+J*2.35+s*Y*1.83
        e=unit(K*.76+Y*(s*.63)+.26*J);v=unit(np.cross(e,J));u=unit(np.cross(v,e))
        p.append(ellipsoid(ear,.96*v,1.19*u,.354*e,'ivory'))
        p.append(ellipsoid(ear-.25*e,.72*v,.91*u,.18*e,'peach'))
        for base in ['Hind','Fore']:
            arm=base+side;front=base=='Fore'
            heel,knee=r[arm+'Upper'];paw,toe=r[arm+'Paw']
            p.append(rod(heel,knee,1.03 if front else 1.65,.71 if front else 1.13,'ivory'))
            p.append(rod(knee,paw,.75 if front else .86,.43,'ivory'))
            axis=unit(toe-paw);perp=np.cross(Y,axis)
            p.append(ellipsoid((toe+paw)*.5+perp*.11,.62*Y,.35*perp,1.05*axis,'peach'))
    tail=V([H+1.65*D]+[r['Tail%02d'%j][0]for j in range(10)]+[r['Tail09'][1]])
    tail=CubicSpline(np.arange(12),tail)(np.linspace(0,11,30))
    tan=unit(np.gradient(tail,axis=0));v=unit(np.cross(tan,Y));u=unit(np.cross(v,tan))
    a=np.arange(12)[None,:,None]*2*pi/12
    radial=np.linspace(.52,.095,len(tail))[:,None,None]
    p.append(loft(tail[:,None]+radial*(u[:,None]*np.cos(a)+v[:,None]*np.sin(a)),'peach'))
    return merge(p),path,interp(ys),interp(zs),up
def ground(p,floor):
    x,y=p[...,0],p[...,1]
    r=np.hypot(x,y)
    q=.5-.5*np.cos(5*(np.arctan2(y,x)-pi/5))
    r*=1+.255*q**2*np.clip((r-8)/8,0,1)
    return np.interp(r,*np.array(floor).T)
def center(b):
    h=b['A.Mouth'][1];rad=np.linalg.norm(h[:2])
    s=np.linspace(0,2*pi,65)[:-1,None]
    vec=np.cos(s)*X+np.sin(s)*Y
    # From the base, over the outer mantle and down into the throat.
    rings=[(2,-11.6),(8.2,-11.8),(10,-9.6),(11.3,-4.75),(11.1,-.38),(10.1,.83),
           (rad+1.3,h[2]+.16),(rad+.44,h[2]+.4),(rad,h[2]+.22),
           (rad*.92,h[2]-.56),(rad*.95,-2.5),(rad*.98,-6.5),(rad*.71,-10.65),(.7,-11.28)]
    pts=np.stack([vec*x+Z*z for x,z in rings])
    mats=V(['base','base','base','base','green','green','lip','lip','plum','plum','dark','dark','dark'])
    return loft(pts,np.repeat(mats[:,None],64,axis=1))
def lobe(b,c,t):
    # Local transverse sections join the six branch pairs, including the curled edge.
    joints=V([b[c+'.Axis1'][0]]+[b[c+'.Axis'+str(i)][1] for i in range(1,9)])
    radial=unit(joints[0]*[1,1,0]);T=np.cross(Z,radial)
    controls=[]
    for i,axis in enumerate(joints):
        row=[]
        for side,sign in [('R',-1),('L',1)]:
            if i<2 or i==8:
                vec=T*([2.35,4.55,0,0,0,0,0,0,.34][i])*sign
                u=axis+vec*.54;v=axis+vec
            else:
                stem=c+'.'+side+str(i)
                v=b[stem+('.Pad' if i<5 else '.Edge')][1]
                u=b[stem+'.Pad'][1] if i>=5 else lerp(axis,v,.54)
            row.extend([v,u] if side=='R' else [u,v])
            if side=='R':row.append(axis)
        controls.append(row)
    data=V(controls)
    # Distribute the bend across several rings when the wrist turns back onto the petal.
    sgn=1 if c=='A' else -1
    press=step(2.85,3.54,t)*(1-step(4.41,4.92,t)) if c in 'AE' else 0
    if press:
        target=data.copy()
        p=joints[7]; turn=step(3.92,4.42,t)
        side=V([1.,sgn,1.])
        for i in range(3,9):
            root=target[i,2]
            if i>=4:
                frac=(i-4)/3
                root=lerp(joints[4],p,frac)+side*V([1.45,.32,1.85])*sin(pi*frac)
                if i==8:root=p+side*V([2.35,.04,1.05])
                root=lerp(root,lerp(joints[3],joints[8],(i-3)/5)+side*V([.5,2.1,2.6])*sin(pi*(i-3)/5),turn)
            outside=V([[-.9,6.6,2.4],[.65,4.7,4.35],[2.5,3.25,4.55],[2.6,2.5,3.95],[1.3,1.5,3.3],[.08,.14,.245]][i-3])
            inside=V([[-3.4,-5.7,1.2],[-3.8,-5.1,-.35],[-3.6,-3.9,-2.85],[-2.2,-2.55,-3.22],[-.4,-3.4,-1.62],[-.11,-.19,-.16]][i-3])
            w=[6.8,6.5,5.45,4.3,3.1,.3][i-3]
            outside=lerp(outside,w*V([-.42,.84,.12]),turn)
            inside=lerp(inside,w*V([.67,-.62,-.25]),turn)
            span=V([inside,inside*.54,V([0.,0.,0.]),outside*.54,outside])
            target[i]=root+span[::sgn]*side
            if i==7:
                target[i,::sgn][:2]=lerp(data[i,::sgn][:2],target[i,::sgn][:2],turn)
        data=lerp(data,target,press)
    # Smooth control net, while retaining the outermost contact stations.
    rr=8;u=np.linspace(0,rr,33)
    basis=make_interp_spline(np.arange(rr+1),np.eye(rr+1),k=2)(u)
    table=basis@data.reshape(9,-1)
    table=table.reshape(-1,5,3)
    k=32;theta=2*pi*np.arange(k)/k
    q=np.cos(theta);layers=np.sin(theta)
    W=make_interp_spline([-1,-.54,0,.54,1],np.eye(5),k=2)
    mid=W(q)@table
    width=W(q,nu=1)@table
    along=np.gradient(mid,axis=0)
    # Anchor normal to the central axis when an edge rolls underneath.
    stable=unit(np.cross(np.gradient(table[:,2,:],axis=0),table[:,-1]-table[:,0]))
    n=unit(np.cross(along,width))
    n=unit(lerp(n,stable[:,None],.55))
    w=np.interp(u,np.arange(9),[1.9,2.35,2.3,2.21,1.99,1.66,1.45,1.46,.36])
    dist=layers[None,:,None]*w[:,None,None]
    x=mid+n*dist
    x+=n*dist*.035*np.cos(u[:,None,None]*pi*1.9)
    x=gaussian_filter1d(x,.74+press*.93,axis=0,mode='nearest')
    i,j=np.indices((len(u)-1,k));uu=u[i]+.125
    side=np.cos((j+.5)*2*pi/k)
    mats=np.where((uu>4.25)&(abs(side)>.84),'hot',
          np.where((abs(side)>.95)|(uu>7.72),'rim',np.where(j<16,'green','base')))
    return x,mats
def fit(x,path,radii,t):
    # Compress only the proxy skin near the mammal. Joint positions remain untouched.
    amp=step(1.44,1.8,t)*(1-step(4.05,4.35,t))
    if amp<1.e-6:return x
    for _ in range(2):
        v=x.reshape(-1,3)
        d=v[:,None]-path[None]
        length=np.linalg.norm(d,axis=2)
        idx=(length-radii[None,:]).argmin(axis=1)
        w=np.arange(len(idx))
        inside=np.maximum(0,radii[idx]-length[w,idx])
        v+=unit(d[w,idx])*inside[:,None]*amp
    return x
def frame(b,r,t,floor):
    animal,path,ys,zs,up=creature(r)
    animal[0][:,2]=np.maximum(animal[0][:,2],ground(animal[0],floor)+.015)
    obj={'Mouse':animal,'Throat':center(b)}
    for c in 'ABCDE':
        x,mats=lobe(b,c,t)
        if c in 'AE':x=fit(x,path,ys-.018,t)
        x[:,:,2]=np.maximum(x[:,:,2],ground(x,floor)+.055)
        obj[c]=loft(x,mats)
    return obj
def build(src,anim,out):
    d=np.load(anim/'Readback.npz');floor=json.loads((src/'Measured.json').read_text('utf8'))['floor']
    coords={};topo={}
    for i in range(len(d['rig'])):
        b=dict(zip(d['names'],d['rig'][i]));r=dict(zip(d['limbs'],d['rat'][i]))
        result=frame(b,r,i/60,floor)
        for k,(v,f,m) in result.items():
            assert np.isfinite(v).all()
            coords.setdefault(k,[]).append(v.astype('f'))
            if not i:topo[k]=[f,m]
    for k in coords:print(k,len(coords[k][0]),len(topo[k][0]))
    np.savez(out/'Skin.npz',**{k:np.stack(a) for k,a in coords.items()})
    (out/'Faces.json').write_text(json.dumps(topo),encoding='utf8')
if __name__=='__main__':build(*map(Path,sys.argv[-3:]))
