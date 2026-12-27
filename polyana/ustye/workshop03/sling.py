"""Measure both issued representations. Fit pads to the outside of the vambrace.
Sections intersect triangles at both boundaries of the strap, including long faces.
"""
import numpy as np
from roots import CARD, require, actor, item, Actor, Glb
from carry import Arm, R, mat, X,Y,Z,apply,unit
from leather import Shop,rect,oval

def section(tri,u,width):
    lo,hi=u-width/2,u+width/2
    t=tri[(tri[:,:,0].min(1)<=hi)&(tri[:,:,0].max(1)>=lo)]
    a=t.reshape(-1,3)
    b=np.roll(t,1,axis=1).reshape(-1,3)
    data=[a[(a[:,0]>=lo)&(a[:,0]<=hi)]]
    for x in [lo,hi]:
        use=(a[:,0]<x)!=(b[:,0]<x)
        l,r=a[use],b[use]
        data.append(l+(r-l)*((x-l[:,0:1])/(r[:,0:1]-l[:,0:1])))
    return np.concatenate(data)

def contour(yz,gap,n):
    t=np.linspace(0,np.pi,n)
    normals=np.column_stack([-np.sin(t),np.cos(t)])
    w=(normals@yz.T).max(1)+gap
    return np.array([np.linalg.solve(normals[i:i+2],w[i:i+2]) for i in range(len(t)-1)])

class Sling:
    def __init__(self,code,grip=False,card=CARD):
        self.code=code
        self.grip=grip
        self.fit=fit=card['fittings'][code]
        self.cfg=c={**card['shield'],**fit.get('mount',{})}
        self.curve=c['curve']*4/fit['width']
        self.samples=[]
        envelope=[]
        for lod in (False,True):
            a=Actor(actor(code,lod))
            arm=Arm(a,code,grip,card)
            _,p,m=next(arm.frames([0]))
            skin=np.linalg.inv(m)@p@a.ibm
            envelope.extend(a.items[k].triangles(skin) for k in ('E18.L','EQ13.L'))
            if not lod:self.arm=arm
            require(np.allclose(arm.ref[arm.n['Hand.L']],self.arm.ref[self.arm.n['Hand.L']],atol=.01),'LOD skeleton mismatch')
        self.surface=np.vstack(envelope)
        self.center=c['center']*arm.length
        self.y0=fit['height']*c['drop']
        self.basis=R(Y,c['rise'])@np.diag([-1.,-1.,1.])@R(Z,c['toe'])
        self.to_panel=mat([0,0,self.y0],self.basis)
        self.to_panel[0,3]=-self.basis[0,0]*self.center
        # Seat height. Account for the rear surface at the curved edge and the inner bead.
        def height(v):
            q=apply(self.to_panel,v)
            return (q[:,0]**2*self.curve-q[:,1]).max()
        v=self.surface.reshape(-1,3)
        scale=self.scale=fit['width']/608
        mounts=list(zip(fit['bands'],c['widths']))
        if grip:mounts=mounts[:1]
        self.pads=[]
        distance=height(v)+10
        for frac,w in mounts:
            u,width=frac*arm.length,w*scale
            pad=section(self.surface,u,width+30)
            yz=section(self.surface,u,width+2)[:,1:]
            self.pads.append((u,width,pad[:,1].max()+c['clearance'],yz))
            distance=max(distance,height(pad)+c['pad']*scale)
        self.to_panel[1,3]=distance
        self.board=np.linalg.inv(self.to_panel)
    def back(self,u,z):
        m=self.to_panel
        v=0
        for j in range(5):
            x=m[0]@[u,v,z,1]
            v=(x*x*self.curve-m[1,3]-m[1,0]*u)/m[1,1]
        return v
    def support(self,shop,index,pad):
        u,w,h,yz=pad
        c=self.cfg
        shop.group='Elbow' if index==0 else 'Wrist'
        path=contour(yz,c['clearance'],10 if shop.lod else 18)
        top=path[0,1]
        bottom=path[-1,1]
        mid=(top+bottom)/2
        half=(top-bottom)/2
        # A pair of rounded bolsters, with a folded hide leaf under each one.
        def plate(width,length,cut,depth,start,end,col,at=u,level=mid):
            shape=rect(width/2,length/2,cut)+np.array([at,level])
            loops=[]
            for offset in (start,end):
                loops.append(np.array([[x,(depth if depth else self.back(x,z))+offset,z] for x,z in shape]))
            shop.sweep(loops,col)
        plate(w+33,2*half+103,15,None,-9,2,'Bark')
        plate(w+24,2*half+95,14,None,-11,-7,'Saddle')
        padshape=rect(w/2+13,half+8,12)+np.array([u,mid])
        face=rect(w/2+7,half+3,10)+np.array([u,mid])
        shop.sweep([np.array([[x,self.back(x,z)-8,z] for x,z in padshape]),
                    np.array([[x,h+5,z] for x,z in padshape]),
                    np.array([[x,h,z] for x,z in face])],'Suede')
        if not shop.lod:
            for side in (-1,1):
                x=u+side*(w/2+10)
                shop.rod(np.array([x,h+2,bottom]),np.array([x,h+2,top]),2.15,'Cut')
        # Strap wraps the free half of the section. Turn out into a tab above and below.
        outline=np.vstack([[self.back(u,top)-12,top+24],[self.back(u,top)-17,top+7],
                           [h-7,top],path,[h-7,bottom],[self.back(u,bottom)-17,bottom-7],
                           [self.back(u,bottom)-12,bottom-24]])
        # Clamp the short folds to the exposed leaf to avoid inverting them at small heights.
        outline[1,0]=max(outline[2,0]+4,outline[1,0])
        outline[-2,0]=max(outline[-3,0]+4,outline[-2,0])
        t=5.8*self.scale
        spine=np.column_stack([np.full(len(outline),u),outline])
        guides=np.vstack([unit(v) for v in np.diff(spine,axis=0)])
        along=np.vstack([guides[0],[unit(v) for v in guides[:-1]+guides[1:]],guides[-1]])
        normals=np.cross(along,X)
        def strap(x,width,depth,offset,col):
            shape=rect(width/2,depth/2,0 if shop.lod else min(1.3,depth*.3))
            shop.sweep([p+X*(shape[:,0:1]+x)+n*(shape[:,1:2]+offset) for p,n in zip(spine,normals)],col)
        strap(0,w,t,t/2,'Fold')
        if not shop.lod:
            strap(0,w-6,1.3,t+.32,'Saddle')
            for side in (-1,1):strap(side*(w/2-2),1.6,1,t+.22,'Cut')
        for side in (-1,1):
            z=mid+side*(half+27)
            plate(w+4,32,6,None,-16,-10,'Fold',level=z)
            for x in (u-w*.27,u+w*.27):
                shop.rivet(np.array([x,self.back(x,z)-16,z]),r=4.8)
        # Accessible buckle on the upper return. Bridge, tongue, tail, keeper, adjustment holes.
        i=3+int(len(path)*.29)
        normal=normals[i]
        tangent=along[i]
        center=spine[i]+normal*(t+3)
        def buckle(x,y,z=0):return center+X*x+tangent*y+normal*z
        r=w*.52
        for sign in (-1,1):
            shop.bar(buckle(sign*r,-15),buckle(sign*r,15),5,5,'Bronze')
            shop.bar(buckle(-r-1,sign*14),buckle(r+1,sign*14),6,5,'Stud',side=tangent)
        shop.rod(buckle(0,-14,2),buckle(0,15,2),2.6,'Stud',8)
        if not shop.lod:
            for j in range(i+2,len(spine)-4,2):
                spot=spine[j]+normals[j]*(t+.75)
                shop.rod(spot-normals[j],spot+normals[j]*.5,2.4,'Soot')
            j=i+3
            p=spine[j]+normals[j]*(t+2.2)
            shop.bar(p-X*r,p+X*r,11,4,'Bark',side=along[j])
        return dict(station_mm=round(u,2),strap_mm=round(w,2),span_mm=round(top-bottom,2),
                    return_mm=round(float(-yz[:,0].min()),2),pad_mm=round(self.back(u,mid)-h,2))
    def handle(self,shop,lod):
        # The exact flattened grasp section from 02. Only the two brackets change.
        g=Glb(item(self.code,lod))
        v,f=g.mesh()
        v=v@R(Y,30).T
        use=(abs(v[:,0])<17)&(abs(v[:,1])<17)&(abs(abs(v[:,2])-79)<.01)
        longs=f[use[f].all(1)&(np.ptp(v[f,2],axis=1)>150)]
        xy=set(map(tuple,v[longs.flatten()].round(3)))
        use&=np.array([tuple(p) in xy for p in v.round(3)])
        ids,inv=np.unique(f[use[f].all(1)],return_inverse=True)
        require(len(ids)==(60 if lod else 92),'grip selection failed')
        hook=self.arm.hook
        shop.group='Palm'
        shop.add('Bark',apply(hook,v[ids]),inv.reshape(-1,3))
        shop.group='Bridge'
        center=hook[:3,3]
        axis=hook[:3,2]
        for side in (-1,1):
            d=axis*side
            reach=113 if self.code=='orc_m' else 91
            p=center+reach*d
            shop.rod(center+77*d,p,10,'Forge',10)
            if not lod:shop.rod(center+79.2*d,center+84*d,12,'Bronze',10)
            shop.rod(p-d*9,p+d*8,15,'Bronze',10)
            q=np.array([p[0],self.back(p[0],p[2]),p[2]])
            shop.bar(p,q-Y*6,20,16,'Forge',c=2.7)
            if not lod:
                shop.bar(p-Y*5,q-Y*7,8,19,'Steel')
                shop.rivet(p-Y*13,r=6)
            shop.bar(q-Y*10,q+Y*4,63,38,'Bark',c=7)
            shop.bar(q-Y*14,q-Y*8,55,26,'Forge',c=6)
            for z in (-1,1):shop.rivet(q-Y*14+z*X*20,r=5.1)
    def brace(self,shop):
        """Two backing ribs carry the fittings down to a bound cross rail.
        All paths here are in board coordinates. Follow the bent inner face.
        """
        shop.group='Lining'
        w,h=self.fit['width'],self.fit['height']
        def pt(x,z,off):
            return apply(self.board,np.array([x,self.curve*x*x+off,z]))
        def vertical(x0,x1,z0,z1,width,off,thick,col):
            span=z1-z0
            shop.sweep([[pt(x0+(x1-x0)*t+dx,z0+span*t,off+dy)
                         for dx,dy in rect(width*scale/2,thick/2,0 if shop.lod else 1)]
                        for t,scale in [(0,.46),(.035,.94),(.55,1.),(.955,1.),(1,.65)]],col)
        def rail(z,span,width,off,thick,col):
            line=[]
            for x in np.linspace(-span,span,13 if shop.lod else 25):
                size=1-.33*(abs(x)/span)**10
                line.append([pt(x,z+dz,off+dy) for dz,dy in rect(width*size/2,thick/2,0 if shop.lod else 1.1)])
            shop.sweep(line,col)
        def tack(x,z,off,r=5.):
            shop.rivet(pt(x,z,off),self.board[:3,:3]@Y,r)
        lower=-.236*h
        # Both sockets of the hand bridge use the same hardwood splint. On the
        # double strap this second splint braces the board, without a hand grip.
        for u,side in [(self.pads[0][0],1),(self.arm.hook[0,3],-1)]:
            center=apply(self.to_panel,np.array([u,self.back(u,0),0]))
            highx=center[0]+(14 if side==-1 else 9)
            x0=side*w*.156
            tip=.413*h if side==-1 else .385*h
            vertical(x0,highx,-.406*h,tip,46,2.4,8,'Bark')
            vertical(x0,highx,-.398*h,tip-3,35,5.,4,'Fold')
            vertical(x0,highx,-.378*h,tip-14,22,6.6,2.,'Saddle')
            tack(x0, -.38*h,7.3)
            if not self.grip and side==-1:tack(highx,tip-17,7.3)
            if not shop.lod:
                for z in [lower,-.33*h]:
                    x=x0+(highx-x0)*(z+.406*h)/(tip+.406*h)
                    for sign in (-1,1):
                        shop.bar(pt(x-22,z+sign*10,8),pt(x+22,z+sign*10,8),8,5,'Suede',side=self.board[:3,:3]@Z)
        rail(lower,.424*w,49,6.,9,'Bark')
        rail(lower,.418*w,36,10.,4,'Fold')
        rail(lower,.397*w,25,11.,4,'Saddle')
        for side in (-1,1):
            tack(.39*w*side,lower,13.,6.)
            x0=side*.178*w
            for sign in (-1,1):
                x=x0+sign*12
                shop.bar(pt(x-4,lower-24,14),pt(x+4,lower+24,14),9,5,'Suede',side=self.board[:3,:3]@X)
        # A soft inner facing beneath the arm and two light cut marks on the rail.
        span=.329*w
        rail(h*.218,span,h*.146,3.,8.,'Bark')
        rail(h*.218,span-3,h*.135,6.,3.2,'Madder')
        for z in [.157,.279]:
            rail(h*z,span*.85,4.,7.6,1.9,'Suede')
        if not shop.lod:
            for d in (-1,1):
                x=9*d
                shop.bar(pt(x-6,lower-10,13),pt(x+6,lower+10,13),4,2,'Stud',side=self.board[:3,:3]@X)
            for x in np.linspace(-span*.77,span*.77,14):
                for z in [.164,.272]:
                    shop.rod(pt(x-3,z*h-1,8.1),pt(x+3,z*h+1,8.1),1.25,'Cord',5)
    def make(self,dest,lod):
        shop=Shop(lod)
        self.brace(shop)
        pads=[self.support(shop,i,pad) for i,pad in enumerate(self.pads)]
        if self.grip:self.handle(shop,lod)
        count=shop.save(dest,self.to_panel)
        return dict(faces=count,pads=pads,arm_mm=round(self.arm.length,2),board=self.board.round(8).tolist())
