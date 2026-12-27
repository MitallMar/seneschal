"""One rule for any wrist measured on the six P2 rigs, no identity conditionals."""
import sys,math,time,subprocess
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from scipy.interpolate import RBFInterpolator
from arm import polar,params,save,read
import forge02 as stock
from leather import sheet,steps,smooth
from fit import invoke,root
class Automatic(stock.Hound):
    def pattern(self,t,u):
        arch=self.p['arch']
        taper=6*(1-smooth(t/.08))+6*(1-smooth((1-t)/.08))
        a=u*(arch-taper+2*math.cos(3*math.pi*t))
        return self.cut(a,False)*(1-t)+self.cut(a,True)*t,a
    def belt(self,i,center,width):
        k=str(i);arch=self.p['arch']
        width=17.
        def base(a):return 3.95*(1-smooth((min(a,360-a)-arch-3)/12))
        def band(name,mat,x,y,w,d,h):
            grid=[]
            for a in steps(x,y,max(3,math.ceil((y-x)/(10 if self.low else 5)))):
                grid.append([self.point(z,a,base(a)+d+h*.5) for z in steps(center-w/2,center+w/2,1 if self.low else 2)])
            self.slot('strap' if name!='keeper' else name,mat,name+k,sheet(grid,h),
                [(center,t,base(t)+d) for t in (x,y)],width=w,depth=h,arc=[x,y])
        band('belt','Wrap',arch-13,360-arch+13,width,0.,3.55)
        a=arch+58
        step=math.degrees(14/self.r(center,a))
        band('tail','Hide',a+step*.60,a+step*3.4,15,2.85,2.55)
        band('keeper','Wrap',a+step*1.52,a+step*1.97,21,2.95,4.55)
        self.clasp(k,center,a,5.25,width)
        for u,s in enumerate([1,-1]):self.pin('lock'+k+str(u),center,s*(arch-7),7.22,3.8)
        if not self.low:
            for j in range(2):self.stud('hole'+k+str(j),center,a+(2.42+j*.62)*step,5.17,1.52,mat='Iron',h=.48)
    def make(self):
        self.leather()
        low,high=self.p['belt_z'];self.belt(0,low,17.);self.belt(1,high,17.)
        for k,r in enumerate(self.p['shields']):self.shell(k,*r)
        return self.program()
def fit_surface(d,name):
    x=np.load(d/(name+'.npz'))
    L=read(d/(name+'.json'))['arm']
    a=x['a'];z=x['z'];rest=np.max(x['rest'],0)
    # Neutral to neutral RBF. Sample the source interior (excluding ease)
    # on the very same relative sections as the destination.
    base=read(d/'pattern.json')
    ref=np.array(base['radii'])
    src=np.array([np.interp(z/L*base['arm'],base['stations'],row) for row in ref.T]).T
    src=np.roll(src,len(a)//2,1)
    orig=polar(a[None,:],src,z[:,None]*base['arm']/L)
    target=polar(a[None,:],rest,z[:,None])
    picks=np.ix_(np.r_[0:69:6,69],np.arange(0,90,5))
    o=orig[picks].reshape(-1,3)
    goal=target[picks].reshape(-1,3)
    field=RBFInterpolator(o/100.,goal-o,smoothing=.00001)
    predicted=orig+field(orig.reshape(-1,3)/100.).reshape(orig.shape)
    rough=params(predicted)[1]
    sweep=x['sweep'];nearest=x['signed'];cos=x['angles']
    delta=sweep-rest
    ok=(cos>.5)&np.isfinite(delta)&(abs(delta)<L*.054)&((x['target']-sweep)*nearest>=-.03)
    relief=np.where(ok,np.clip((2.3-nearest)/np.maximum(cos,.5),0,12.),0).max(0)
    hard=np.maximum.reduce([rest+2.7,x['target']+relief,rough+2.45,np.where(ok,sweep,0.).max(0)+2.4])
    smooth2=lambda v:gaussian_filter(v,(1.2,1.15),mode=('nearest','wrap'))
    r=smooth2(hard)
    for _ in range(4):r+=smooth2(np.maximum(0,hard-r))
    mid=float(np.median(rest[(z>.32*L)&(z<.58*L)]))
    # Preserve enough longitudinal room for three scutes on a slender limb.
    arch=float(np.clip(124.-.76*mid,70.,102.))
    lo=max(34.,.114*L)
    end=float(np.clip(.4*L+1.88*mid,.54*L,.83*L))
    aa=np.arange(-120.,121.,4.)
    danger=nearest.min(0)
    setbacks=np.max(np.where((z[:,None]<.21*L)&(danger<1.6),z[:,None],0),axis=0)
    setbacks=gaussian_filter1d(np.interp(aa,a,setbacks),1.25)
    lower=np.maximum(lo,setbacks+8.)
    upper=end-(end*.22)*np.clip(abs(aa/arch),0.,1.1)**1.4
    first=float(max(lower.max()+14,lo+29))
    last=float(max(first+30,upper[abs(aa)<=arch].min()-18))
    upper=np.maximum(upper,last+16.)
    def cut(t,curve):return float(np.interp(t,aa,curve))
    axis=.565*arch
    shields=[]
    for i,angle in enumerate([0,axis,-axis]):
        a0=cut(angle,lower)+(12 if i==0 else 13)
        a1=cut(angle,upper)-(13 if i==0 else 17)
        ideal=[3.5,2.95,3.22][i]
        j=abs(a-angle).argmin()
        local=float(np.interp(.5*(a0+a1),z,r[:,j]))+6
        span=2*local*math.sin(math.radians((axis-4.)*.5))
        if i:span=min(span,2*local*math.sin(math.radians(arch-axis-16)))
        length=min(a1-a0,max(23,span)*ideal)
        a0+=(a1-a0-length)*.47;a1=a0+length
        shields.append([a0,a1,angle,ideal,10.6 if not i else 8.8,[2,-3,3][i]])
    return dict(name=name,unit='mm',arm=L,stations=z.round(4).tolist(),radii=np.roll(r,len(a)//2,axis=1).round(4).tolist(),
        layer=0,ease=.6,protrusions=[],angles=aa.tolist(),wrist=lower.round(3).tolist(),elbow=upper.round(3).tolist(),
        recess=upper.round(3).tolist(),belt_z=[first,last],shields=shields,arch=arch)
def make(d,row,phase):
    p=fit_surface(d,row['body'])
    out=d/'item'
    stock.Hound=Automatic
    if not (out/'raw.glb').exists():stock.generate(p,dict(recess=0.),out)
    invoke(d,'parts',root/'hammer01/audit_mesh.py',[d/'parts.json',out],'AUDIT')
    invoke(d,'links',root/'bracer02/links.py',[d/'links.json',out],'BR_LINK')
    invoke(d,'screen',root/'bracer02/screen.py',[d/'base',d/'hits.json',1,1,'raw',out],'BR_SECONDS')
    hits=read(d/'hits.json')['results']
    print(row['body'],[(k,v['cases'],len(v['fail'])) for k,v in hits.items()],flush=True)
    collisions=[f for v in hits.values() for f in v['fail']]
    selected=out
    if collisions and all(set(t['parts'])=={'Wrap_belt1'} for t in collisions):
        p['belt_z'][1]=max(p['belt_z'][0]+30,min(t['axial'][0] for t in collisions)-23.)
        selected=d/'retry'
        stock.generate(p,dict(recess=0.),selected)
        invoke(d,'retryParts',root/'hammer01/audit_mesh.py',[d/'retryParts.json',selected],'AUDIT')
        invoke(d,'retryLinks',root/'bracer02/links.py',[d/'retryLinks.json',selected],'BR_LINK')
        invoke(d,'retryScreen',root/'bracer02/screen.py',[d/'base',d/'retryHits.json',1,1,'raw',selected],'BR_SECONDS')
        hits=read(d/'retryHits.json')['results']
    save(d/'result.json',dict(selected=selected.name,failures=sum(len(v['fail']) for v in hits.values())))
    if phase=='all':invoke(d,'finish',root/'bracer02/surface.py',[d,selected],'BR_COAT')
