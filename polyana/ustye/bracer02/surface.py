"""Detailed and field meshes; the second finish is the Rig01 colour control.
Reuse Hammer01 atlas, packing and geometry assertions and Bracer01 shell maps."""
from pathlib import Path
import math,sys,importlib.util
import numpy as np,bpy
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('reference',root/'bracer01/finish.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
stock=old.stock
stock.MATERIALS=stock.MATERIALS+('Thread',)
# Derive local material codes from the Sculta part. Keep packing and shading separate.
original_sections=stock.sections
def sections(ob,turns):
    for chart in original_sections(ob,turns):
        tag=ob.name.split('.')[0]
        if tag=='Hide_body' or tag=='Hide_body_lod':chart.kind=9
        if tag.startswith('Wrap_belt'):chart.kind=10
        if tag.startswith('Bronze_ring'):chart.kind=11
        if tag.startswith('Wrap_facing'):chart.kind=12
        if tag.startswith('Iron_hole'):chart.kind=13
        yield chart
stock.sections=sections
def old_colours(attrs,r,low):
    mapping=np.array([0,1,2,3,4,5,6,7,7,5,6,3,6,4,-1])
    saved=attrs[:,:,3].copy()
    attrs[:,:,3]=mapping[saved.astype(int)]
    base=old.paint(attrs,r,low)[0]
    attrs[:,:,3]=saved
    return base
def paint(attrs,r,low):
    ref=old_colours(attrs,r,low)
    base,rm,nor=[q.copy() for q in ref]
    noise=stock.noise;ease=stock.smooth
    relief=np.zeros(attrs.shape[:2],np.float32)
    station=r['profile']
    for k in range(14):
        mask=attrs[:,:,3]==k
        if not mask.any():continue
        pos=attrs[mask]
        x,y,z,_,axis,edge,bev,_,_=pos.T
        a=np.degrees(np.arctan2(x,-y));rad=np.hypot(x,y)
        u=np.radians(a)*rad
        v=z
        mid=noise(x*.068-y*.038+.006*z,z*.058+.019*x)
        large=noise(.024*x-.029*y,.018*z+.012*y)
        grain=noise(u*.96+.14*v,1.3*v)
        pits=ease(grain+.25*mid,.89,1.37)
        fine=noise(x*1.72-.65*y,.77*x+1.65*z)
        weather=noise(.14*u+.03*v,.23*v)
        hi=np.maximum(0,edge)
        dark=np.minimum(0,edge)
        shade=8*mid+6*large+3*weather+4*fine+4*grain+32*hi+22*dark
        R=.06-.055*hi+.03*grain
        h=grain*.037+fine*.019+.105*hi+.075*dark
        if k<3:
            # L09. Inherit the actual longitudinal bands, not an arbitrary tint.
            profile=np.array(r['shells']['leaf'+str(k)])
            center,b,along=[np.interp(z,profile[:,0],profile[:,j]) for j in (1,2,3)]
            distance=np.abs((a-center)/b)
            rim=ease(distance,.84,1.)
            shaft=(a-center)/b
            filament=noise(shaft*41+mid*.4,along*8)
            ridge=np.exp(-((shaft-.1)*11)**2)
            cell=base[mask,:3]*255.
            tone=cell*(.98+(.04*mid)[:,None])+((18*hi+11*ridge+18*rim-11*large+5*filament-5*pits)[:,None])*[1.,.92,.8]
            rough=.42-.08*ridge+.06*large+.033*filament+.08*rim
            metal=.055
            h+=.097*filament+.086*mid+.06*rim
        elif k in (3,4,11,13):
            co={3:[211,151,73],11:[203,147,72],4:[53,46,43],13:[28,18,14]}[k]
            tone=np.array(co)+(shade+34*hi+12*bev-32*pits+9*large)[:,None]*[1.,.89,.59]
            rough=.292+R+.11*pits
            metal=.71 if k in (3,11) else .49
            h+=-.13*pits
        elif k in (7,8):
            co=[221,182,117] if k==7 else [239,213,162]
            tone=np.array(co)+(shade+5*grain)[:,None]*[1.,.91,.73]
            rough=.52+R
            metal=.012
            h+=.07*grain
        else:
            c={5:[126,66,34],6:[63,30,20],9:[146,78,39],10:[88,40,23],12:[67,32,19]}[k]
            # Pebbled waxed hide with burnished edges and recessed tooling.
            crease=noise(.52*u+mid,.26*v+.9*mid)
            bright=shade+4*crease+6*large-11*pits
            rough=.528+R+.034*crease-.026*mid
            h+=.092*crease-.062*pits
            if k==9:
                # The dark seam below each plate follows the true transferred outline.
                radials=np.asarray(station['radii'])
                j=((a%360)*radials.shape[1]/360).astype(int)%radials.shape[1]
                row=np.interp(z,station['stations'],np.arange(len(radials)))
                raw=radials[np.rint(row).astype(int),j]
                outside=ease(rad-raw,1.1,3.8)
                for guide in r['shells'].values():
                    knots=np.array(guide)
                    c0,r0=[np.interp(z,knots[:,0],knots[:,n]) for n in (1,2)]
                    du=(np.abs(a-c0)-r0)*np.pi/180*rad
                    dz=np.maximum(knots[0,0]-z,z-knots[-1,0])
                    width=np.maximum(du,dz)
                    bright-=outside*(42*(1-ease(width,-2,4.7))+11*(1-ease(width,1,8.)))
                dz=np.minimum(z-np.interp(a,station['angles'],station['wrist']),
                    np.interp(a,station['angles'],station['recess'] if r['design']['recess'] else station['elbow'])-z)
                bright-=19*(1-ease(dz,6.,15.))
                bright-=9*(1-ease(65.-abs(a),1.,8.))
                bright-=11*(1-outside)
                line=1.-ease(abs(dz-11.1),.3,1.2)
                bright-=22.*line*outside
                h-=.19*line*outside
            if k in (5,10):
                # Raised lips along the two main strap edges.
                off=37*r['design']['recess']*ease(a%360,201.,266.)
                iz=np.minimum(np.abs(z-73),np.abs(z-159+off))
                groove=1-ease(np.abs(iz-6.2),.2,.95)
                bright+=17*ease(iz,6.6,8.4)-17*groove
                h-=.21*groove
            tone=np.array(c)+bright[:,None]*[1.,.81,.56]
            metal=.018
        base[mask,:3]=np.clip(tone/255.,.018,.993)
        rm[mask,1]=np.clip(rough,.21,.9)
        rm[mask,2]=metal
        relief[mask]=h
    gy,gx=np.gradient(relief);v=np.stack([-gx,-gy,np.ones_like(gx)],axis=2)
    nor[:,:,:3]=.5+.5*v/np.maximum(np.linalg.norm(v,axis=2,keepdims=True),.001)
    return [[base,rm,nor],ref]
stock.paint=paint
def configure():
    # Keep our edits in this module. The shared templates remain unchanged.
    import inspect
    source=inspect.getsource(stock.make_pair)
    before='size=512 if low else 1024'
    assert source.count(before)==1
    exec(source.replace(before,'size=512 if low else 2048'),vars(stock))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    old.horn=dict(np.load(Path(args[0])/'horn.npz'))
    configure()
    for path in map(Path,args[1:]):
        if (path/'coat').exists():raise FileExistsError(path/'coat')
        stock.finish(path,path/'coat')
        print('BR_COAT',path.name,flush=True)
