"""Sample the built mesh, not a second hand-authored navigation plane.
Two overlapping support surfaces are joined at the staircase. Distances are in metres."""
import sys,json,time,heapq
from pathlib import Path
import numpy as np
from scipy.ndimage import median_filter,minimum_filter,maximum_filter,distance_transform_edt
from PIL import Image
from erosion import EmbreeScene,TriangleMesh,W,R
def load(raw):
    pos=[];face=[];idx=[];names=[];n=0
    for i,(g,k) in enumerate(raw['keys']):
        if k in ('water','fire','core') or g[:2] in ('93','94','14','15','22'):continue
        p=raw['v'+str(i)];faces=raw['f'+str(i)];ids=raw['i'+str(i)]
        pos.append(p);face.append(faces+n);n+=len(p)
        idx.append(ids[faces[:,0]]+len(names))
        names.extend([(g,k,j) for j in range(ids.max()+1)])
    return np.concatenate(pos),np.concatenate(face),np.concatenate(idx),names
class Terrain:
    def __init__(self,a,f,idx,names):
        self.pos=a;self.face=f;self.idx=idx;self.names=names
        self.scene=EmbreeScene();self.mesh=TriangleMesh(self.scene,a,f)
    def shoot(self,xy,z,ray=(0,0,-1),details=False):
        o=np.empty((len(xy),3),'f')
        o[:,:2]=xy;o[:,2]=z
        d=np.empty_like(o);d[:]=ray
        if details:return self.scene.run(o,d,output=1)
        return self.scene.run(o,d,query='DISTANCE')
    def ground(self,xy,z):
        return z-self.shoot(xy,z)
    def explain(self,x,y,z):
        r=self.shoot([[x,y]],z,details=True)
        a=r['primID'][0]
        if a<0:return 'void'
        name,k,i=self.names[self.idx[a]]
        return (name,k,int(i),round(z-float(r['tfar'][0]),3))
T=.125
X0=-15.;Y0=0.;nx=241;ny=321
def sample(tr):
    yy,xx=np.mgrid[:ny,:nx]
    X=xx*T+X0;Y=yy*T+Y0
    xy=np.stack([X.ravel(),Y.ravel()],axis=1)
    x,y=xy.T
    results=[]
    for level in range(3):
        aim=np.minimum(1.7,-.9+y*.164)+np.clip((y-24)/6,0,1)*.92
        if level==2:
            aim=1.62+np.clip((x-8.75)/1.23,0,1)*.31+np.clip((y-19.56)/6.29,0,1)*3.94
        if level==1:
            aim=np.full_like(x,-3.)
            sta=(x>3.36)&(x<5.64)&(y<25.21)
            aim[sta]=np.maximum(-3.,1.61-(y[sta]-15.)*.486)
        hit=tr.shoot(xy,aim+.79,details=True)
        h=aim+.79-hit['tfar']
        normal=hit['Ng']
        # A boot spans grooves narrower than a shank. Agreement of five of nine
        # footprint samples prevents a single steep chamfer invalidating an avenue.
        h[normal[:,2]<=.001*np.linalg.norm(normal,axis=1)]=-26.
        h=median_filter(h.reshape(ny,nx),size=3).ravel()
        valid=(h>aim-.91)&(h<aim+.76)
        if level==2:valid&=(x>8.38)&(x<11.6)&(y>18.49)&(y<27.52)
        if level==1:valid&=(x>-5.77)&(x<5.81)&(y>14.66)&(y<28.48)
        else:valid&=(abs(x)<14.45)&(y>.17)&(y<38.4)
        h=np.where(valid,h,-26.)
        up=tr.shoot(xy,h+.025,(0,0,1))
        clear=up>1.82
        # Reinforce low obstacles with a head, torso and shin test.
        free=np.minimum(up,5.)
        for ratio in [0,.25,.5,.75]:
            dx=np.cos(ratio*np.pi);dy=np.sin(ratio*np.pi)
            for s in [-1,1]:
                d=(dx*s,dy*s,0)
                for z in [.38,.91,1.53]:
                    dist=tr.shoot(xy,h+z,d)
                    clear&=dist>.237
        h=h.reshape(ny,nx)
        valid=valid.reshape(ny,nx)
        cap=clear.reshape(ny,nx)
        # 0.25 m test disk for edge support, exclude hidden cliffs.
        mask=np.array([[0,1,1,1,0],[1,1,1,1,1],[1,1,1,1,1],[1,1,1,1,1],[0,1,1,1,0]],bool)
        low=minimum_filter(h,footprint=mask)
        high=maximum_filter(h,footprint=mask)
        ok=valid & cap & (high-h<.365) & (h-low<.42)
        results.append((h,ok,valid,free.reshape(ny,nx)))
        im=np.zeros((ny,nx,3),'uint8');im[valid]=(122,71,57);im[ok]=(86,166,135)
        im[valid&~cap]=[149,105,66]
        im[::40,:,2]=188;im[:,::40,2]=188
        Image.fromarray(im[::-1]).resize((nx*2,ny*2),0).save(W/'qa'/['upper.png','lower.png','high.png'][level])
    return results
def node(p):
    x,y=p[:2]
    return int(round((x-X0)/T)),int(round((y-Y0)/T))
def closest(ok,p,r=2):
    ix,iy=node(p)
    yy,xx=np.where(ok)
    d=(xx-ix)**2+(yy-iy)**2
    i=d.argmin()
    if d[i]*T*T>r*r:raise ValueError((p,'outside support',round(np.sqrt(d[i])*T,2)))
    return int(xx[i]),int(yy[i])
def route(level,start,target):
    h,ok,_,_=level
    dist=distance_transform_edt(ok)
    a=closest(ok,start);b=closest(ok,target)
    queue=[(0,a)]
    prev={a:None};cost={a:0}
    while queue:
        _,p=heapq.heappop(queue)
        if p==b:break
        x,y=p
        for dx,dy in [(0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
            j=x+dx;l=y+dy
            if j<0 or l<0 or j>=nx or l>=ny or not ok[l,j]:continue
            if dy and dx and not (ok[l,x] and ok[y,j]):continue
            dh=abs(h[l,j]-h[y,x])
            if dh>.282:continue
            c=cost[p]+np.hypot(dx,dy)+14*dh+1.6/(dist[l,j]+.11)
            if (j,l) in cost and cost[j,l]<=c:continue
            cost[j,l]=c;prev[j,l]=p
            heapq.heappush(queue,(c+np.hypot(j-b[0],l-b[1]),(j,l)))
    if b not in prev:
        reach=min(prev,key=lambda pt:(pt[0]-b[0])**2+(pt[1]-b[1])**2)
        print('BLOCKED',start,target,'reached',np.array(reach)*T+[X0,Y0],'to',np.array(b)*T+[X0,Y0])
        return []
    p=b;path=[]
    while p!=None:
        j,i=p
        path.append([round(j*T+X0,4),round(i*T+Y0,4),round(float(h[i,j]),4)])
        p=prev[p]
    return path[::-1]
def test():
    tr=Terrain(*load(np.load(W/'build'/('ready.npz' if '--clean' in sys.argv else 'refined.npz'))))
    levels=sample(tr)
    paths={}
    for name,l,a,b in [('entry',0,(-.7,1),(0.,12.5)),('watch',0,(0.,12.5),(-8.8,20.36)),('court',0,(0.,12.5),(1.2,30.52)),('stairs',0,(0.,12.5),(4.34,15.28)),('gallery',1,(4.34,15.28),(-.28,24.38)),('tower',0,(0.,12.5),(8,22.69)),('foot',0,(0.,12.5),(9.75,19.1)),('landing',2,(9.75,19.1),(10.53,26.55))]:
        p=route(levels[l],a,b)
        if p:
            back=route(levels[l],b,a)
            h,ok,_,free=levels[l];xx,yy=zip(*(node(x) for x in p))
            print(name,len(p),len(back),np.array(p)[[0,-1]].round(2).tolist(),round(np.abs(np.diff(np.array(p)[:,2])).max(),3),round(float(free[yy,xx].min()),3))
            paths[name]=p
    (W/'qa'/'paths.json').write_text(json.dumps(paths))
    np.savez(W/'qa'/'nav.npz',upper=levels[0][0],lower=levels[1][0],ok=levels[0][1],ok2=levels[1][1],high=levels[2][0],ok3=levels[2][1])
if __name__=='__main__':test()
