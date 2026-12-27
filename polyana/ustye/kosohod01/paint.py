"""Directional gouache, worn relief, cavity and two controlled material treatments."""
import sys
from mineral import *
from transfer import interp,weights

def color(s):
    return np.array(list(bytes.fromhex(s)),dtype='f')

def clamp(x):
    return np.clip(x,0.,1.)

def pigment(file):
    c=cv.imdecode(np.fromfile(file,'u1'),cv.IMREAD_COLOR).astype('f')
    l=cv.cvtColor(c,cv.COLOR_BGR2GRAY)
    sym=lambda x,s:cv.GaussianBlur(x,(0,0),s)
    layer=sym(l,.64)-sym(l,29)
    return np.clip(layer/max(1.,np.std(layer)),-3.3,3.3)

def samples(work):
    return {name:pigment(work/batch/'samples'/(name+'.png')) for batch,parts in
            [('klein',['slate','hide','ochre']),('klein02',['brush','horn','schist','fleck','strata'])] for name in parts}

def treatment(key,mode,palette,m,s,idx,w,chip,rel):
    parts=s['parts']
    cold=key=='F03'
    deep=mode in ('B','C','D','E','G')
    group=m['part'][idx]
    f=m['f'][idx]
    pts=interp(m['v'],f,w)
    x,y,z=pts.T
    normal=unit(interp(m['n'],idx,w))
    ao=(w*m['ao'][f]).sum(1)
    mat=palette['mat'][group]
    names=palette['names'][group]
    axes,orig=palette['planes']
    X,Y,H=mv(axes[group],pts-orig[group]).T
    # Stable triplanar projections. The local X field runs along the segment.
    lx,ly,lz=mv(axes[group],normal).T
    shift=palette['shift'][group]
    u=X+.2*Y+shift
    v=Y+.44*H+shift*.3
    var=noise(u/61,v/77,85)
    mottled=.74*noise((u+H)/27,v/22,88)+.38*noise(u/11,(v-H)/8,52)
    soft=noise(u/5,v/4,62)
    tip=interp(m['raw'],idx,w)[:,1]/palette['len'][group]
    mix=clamp(ly*ly+.32*lx*lx)
    def marks(k,a,b):
        aa=u+var*4.2+H*.08+mottled*1.5
        zz=H-.28*Y+var*5+shift*.22
        yy=Y+.13*X+shift*.8-2.8*mottled
        return lookup(palette[k],aa*a+90,yy*b+111)*(1-mix)+lookup(palette[k],aa*a-211,zz*b+166)*mix
    swatch=marks('schist' if cold else 'slate',1.68,1.8)
    brush=marks('brush',3.65,4.35)
    scale=marks('fleck',2.45,3.0)
    # Highlight convex worn arrises and paint dark material into concavities.
    dist=m['height'][idx]*w
    dihedral=m['bends'][idx]
    thickness=np.clip(2.35+.59*soft+.53*var+.38*brush,.56,4.8)
    wear=np.max(ramp(.14,1.08,dihedral)*bell(dist/thickness[:,None]),axis=1)
    rim=np.max(ramp(.1,1.24,dihedral)*bell(dist/(3.8*thickness[:,None])),axis=1)
    cavity=np.max(ramp(.09,1.,-dihedral)*bell(dist/3.5),axis=1)
    bright=np.maximum(0.,normal[:,2])*.63+.37*clamp(.65-normal[:,1]*.45)
    # Underpaint in large groups. The material of each form has its own palette.
    out=np.zeros((len(idx),3),'f')
    height=np.zeros(len(idx),'f')
    rough=np.full(len(idx),.752,'f')
    occl=ao*.88
    # Scale density and amount by cloth/rock/edge. No baked directional shadow.
    pigment=.49*swatch+.19*scale+.32*brush
    scratch=marks('horn',2.8,4.3)
    marble=marks('ochre',2.7,2.4)
    t=noise((u+8*mottled)/48,(v+5*var)/7,68)
    flow=.43*mottled+.24*soft+.34*t
    grain=.66*pigment+.18*soft+.25*flow
    lift=clamp(.43+.28*var+.21*flow+.21*grain)
    if cold:
        shadow=color('3b4341' if deep else '464a45')
        middle=color('62716a' if deep else '686f67')
        sun=color('979b80' if deep else '8e9282')
        chalk=color('dfc695' if deep else 'cabb99')
    else:
        shadow=color('49332d' if deep else '493835')
        middle=color('8d593c' if deep else '78523c')
        sun=color('be8450' if deep else 'a57350')
        chalk=color('efbc80' if deep else 'd7af80')
    c=shade(shadow,middle,clamp(.18+.64*bright+.32*lift))
    c=shade(c,sun,clamp(.11*lift+.19*bright+.13*grain+.07*t))
    c=shade(c,shadow,clamp(.44*ao+.32*cavity+.64*bell(tip/.14)+.46*bell((tip-1)/.13)))
    c=shade(c,chalk,clamp((.59*wear+.17*rim)*clamp(.62+.52*bright+.09*brush)))
    out[:]=c+((18 if deep else 11)*grain+5*mottled+6*var+8*rel-5*cavity)[:,None]
    rough[:]=.73-.09*wear-.055*grain+.055*ao
    height[:]=.29*grain+.11*brush+.12*mottled-.31*cavity+.16*wear
    def where(*labels):return np.flatnonzero(np.isin(mat,labels))

    j=where('slate')
    if len(j):
        xyz=pts[j]
        a,b,h=xyz.T
        d=faults(xyz,key)
        lam=stratum(a,b,h)
        side=1-ramp(.14,.66,normal[j,2])
        warm=clamp(.38+.5*var[j]+.14*brush[j]-.21*side)
        if cold:
            dark=color('384044' if deep else '414948')
            body=color('68736d' if deep else '70766f')
            oxide=color('978965' if deep else '89836e')
            pales=color('dcd1a2' if deep else 'c6bea3')
        else:
            dark=color('493735' if deep else '473f3f')
            body=color('866452' if deep else '7a6457')
            oxide=color('af7548' if deep else '987251')
            pales=color('efc189' if deep else 'd9b786')
        tilted=lookup(palette['slate'],(X[j]+var[j]*6)*1.62+504,(Y[j]+mottled[j]*3)*1.62+421)
        strat=lookup(palette['strata'],(X[j]+H[j]*.64)*1.74+355,(H[j]-.11*X[j]+6*var[j])*4.5-275)
        wavy=lookup(palette['brush'],a*2.88+8*var[j],b*3.58+12*mottled[j])
        g=(.46*tilted+.27*brush[j]+.17*wavy+.28*scale[j])*(1-side)+(.64*strat+.28*swatch[j]+.16*wavy)*side
        washed=(.48*bell((lam-.82)*6)-.27*bell(lam*9))*(.48+side)
        floss=.4*mottled[j]+.2*soft[j]+.22*var[j]
        edge=wear[j]
        face=clamp(.56+.15*var[j]+.13*floss+.13*bright[j]+.14*g-.25*side+.24*washed)
        c=shade(dark,body,face)
        c=shade(c,oxide,.38*warm*clamp(.36+.81*bright[j])*(.94 if deep else .69))
        band=clamp(.22+.58*rim[j]+.22*floss+.35*g+.3*rel[j])
        c=shade(c,pales,clamp(edge*(.34+.41*band)+rim[j]*(.16 if deep else .1)+.09*washed))
        c=shade(c,dark*.48,clamp(.98*bell(d*1.04)+.64*cavity[j]+.5*ao[j]))
        c=shade(c,pales,.42*bell((d-2.55)/.79)*clamp(.7+floss))
        out[j]=c+((19 if deep else 12)*g+9*floss+9*washed+4.4*rel[j])[:,None]
        height[j]=.5*g+.21*floss+.13*wavy+.23*washed-.38*cavity[j]+.13*edge
        rough[j]=.8-.085*edge-.065*g+.04*side
    j=where('calcite','matrix')
    if len(j):
        inside=(mat[j]=='calcite')
        c=shade(color('b49363'),color('fbeacc'),clamp(.38+.23*scale[j]+.24*marble[j]+.34*tip[j]))
        c=shade(c,color('fff7dc'),.53*wear[j])
        out[j]=np.where(inside[:,None],c,shade(color('392c25'),color('b6986d'),lift[j]*.66))
        rough[j]=np.where(inside,.48+.11*grain[j],.76)
        height[j]=.38*scale[j]+.14*marble[j]
    j=where('hide','dark','lip','lid','belly')
    if len(j):
        leather=lookup(palette['hide'],u[j]*3.6+90,(v[j]+var[j]*5)*4+441)
        silk=(.6*leather+.28*brush[j]+.25*soft[j])
        fold=(wear[j]*.4+.22*rim[j]-.51*cavity[j]+.34*bright[j])
        c=shade(color('191b1d' if cold else '241a1a'),color('585248' if cold else '624234'),clamp(.28+fold+.12*var[j]+.15*silk))
        out[j]=c+(silk*8+rel[j]*8+3*mottled[j]+(mat[j]=='belly')*12)[:,None]
        height[j]=.16*silk-.31*cavity[j]+.24*wear[j]
        rough[j]=.64-.09*silk-.09*wear[j]
    j=where('claw','horn','minor','smallHorn','smallTooth','hook','ivory','stem','spade','finger','bite','bite2')
    if len(j):
        op=mat[j]
        ivory=np.isin(op,['smallTooth','ivory'])
        tool=np.isin(op,['spade','finger','bite','bite2'])
        h=clamp(tip[j])
        order=np.isin(op,['hook','stem','minor'])
        tone=clamp(.35*scratch[j]+.37*grain[j]+.18*marble[j]+.11*mottled[j]+.48)
        grainy=.48*scratch[j]+.34*grain[j]+.21*marble[j]+.22*flow[j]
        edge=clamp(.48*wear[j]+.22*rim[j]+.08*grainy)
        pt=clamp(.42*h+.2*tone+.21*bright[j]+.14*flow[j]-.21*ao[j])
        c=shade(color('2d2926' if cold else '35211c'),color('9c805c' if cold else 'ae6a39'),pt)
        c=shade(c,color('edd2a1'),clamp(.45*edge+.41*ramp(.68,1.,h)))
        c=np.where(order[:,None],out[j]*.91+shade(c,chalk,edge*.67)*.17,c)
        if cold:
            # A lighter flint cutting ridge and a distinct lower latch.
            c=shade(c,color('cfc09c'),(op=='hook')*clamp(.34*ramp(.45,.94,h)+.4*edge))
        if tool.any():
            shell=color('7c4930' if deep else '734930')
            gold=color('ce8542' if deep else 'b16f39')
            ochre=color('e6ac58' if deep else 'd4994d')
            plate=shade(shell,gold,clamp(.14+.42*pt+.18*tone+.09*var[j]+.3*h))
            plate=shade(plate,ochre,clamp(.44*edge+.17*tone+.15*h))
            # The protected apex of the chip only appears as the two jaws separate.
            warm=shade(color('cd7a21'),color('ffda7c'),clamp(.27+.66*h+.27*grainy))
            plate=shade(plate,warm,clamp(chip[j]*1.14))
            c=np.where(tool[:,None],plate,c)
        enamel=shade(color('846036'),color('f3db9f'),clamp(.39+.33*h+.28*tone+.15*edge))
        c=np.where(ivory[:,None],enamel,c)
        out[j]=c+((13 if deep else 9)*grainy+5*rel[j]+3*var[j]-8*cavity[j])[:,None]
        height[j]=.27*grainy+.11*marble[j]+.12*wear[j]
        rough[j]=.62-.11*edge-.058*grainy+.055*ao[j]
    for k,base,r in [('eye','201715',.25),('iris','bc7027',.36),('pupil','120f10',.245),('glint','ffe8ad',.31)]:
        j=where(k)
        if not len(j):continue
        out[j]=color(base)
        height[j]=0
        rough[j]=r
        occl[j]*=.3
        if k=='iris':
            out[j]=shade(color('7b3b14'),color('fbb754'),clamp(.48+.19*grain[j]+.12*soft[j]+.22*normal[j,2]))
    if mode in ('C','D','E','G'):
        from tempera import glaze
        glaze(mode,cold,mat,pts,(X,Y,H),normal,tip,ao,wear,rim,cavity,chip,rel,
              swatch,brush,scale,scratch,marble,mottled,soft,var,flow,out,height,rough)
    if not deep:height*=.58
    out*=np.maximum(.50,1.-.32*ao-.11*cavity)[:,None]
    return np.clip(out,4,255),height,np.column_stack([np.maximum(.21,1.-occl),np.clip(rough,.19,.96),np.zeros_like(ao)])*255

def png(dst,data):
    if data.ndim==3:data=data[:,:,::-1]
    ok,b=cv.imencode('.png',np.clip(data+.5,0,255).astype('u1'),[cv.IMWRITE_PNG_COMPRESSION,5])
    assert ok
    b.tofile(dst)

def dilate(mask):
    _,tags=cv.distanceTransformWithLabels((~mask).astype('u1'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
    source=np.zeros(int(tags.max())+1,np.int32)
    source[tags[mask]]=np.flatnonzero(mask)
    return source[tags]

def paint(work,root,n,mode,target):
    key=root.name
    dst=root/target/mode
    dst.mkdir(parents=True,exist_ok=True)
    s=read(root/'parts.json')
    parts=s['parts']
    palette=samples(work)
    with np.load(root/'cage.npz') as data:m=dict(data)
    with np.load(root/'basis.npz') as data:m.update(dict(data))
    with np.load(root/('transfer%d.npz'%n)) as data:
        low=data['low']
        hi=data['relief']
        chip=data['chip']
        if target=='no_chip':chip.fill(0.)
    palette.update(mat=np.array([p['mat'] for p in parts]),names=np.array([p['name'] for p in parts]),
                   shift=np.array([seed(p['name'])%724 for p in parts]),
                   planes=local_fields(parts,m['v']),len=np.array([p['size'][1] for p in parts]))
    ix=low[:,:,0].view('i')
    mask=ix>=0
    ext=dilate(mask)
    albedo=np.zeros((n,n,3),'f')
    orm=np.zeros_like(albedo)
    h=np.zeros((n,n),'f')
    for start in range(0,n,96):
        r=slice(start,start+96)
        ok=mask[r]
        albedo[r][ok],h[r][ok],orm[r][ok]=treatment(key,mode,palette,m,s,ix[r][ok],
            weights(low[r][ok]),chip[r][ok],hi[r][ok,3])
    print(key,mode,'RGB',np.percentile(albedo[mask],[5,50,95],axis=0).round(1).tolist(),flush=True)
    # Differentiate the paint thickness in mm. UV vertical increases towards the top.
    h=cv.GaussianBlur(h.ravel()[ext],(0,0),n/3400)
    dv,du=np.gradient(h)
    v=m['v'][m['f']]
    uv=m['uv']
    deriv=np.linalg.inv((uv[:,1:]-uv[:,:1])*n)@(v[:,1:]-v[:,:1])
    fine=np.zeros_like(albedo)
    fine[:,:,2]=1.
    for i in range(0,n,128):
        r=slice(i,i+128)
        ok=mask[r]
        b=weights(low[r][ok])
        t=ix[r][ok]
        N=unit(interp(m['n'],t,b))
        T=unit(interp(m['t'],t,b))
        B=unit(np.cross(N,T))*np.sign(interp(m['sign'],t,b))
        jacobian=deriv[t]@np.stack([T,B],axis=-1)
        rhs=np.stack([du[r][ok],-dv[r][ok]],axis=-1)
        slope=np.linalg.solve(jacobian,rhs[...,None])[...,0]
        slope=np.clip(slope,-.42,.42)
        fine[r][ok]=unit(np.column_stack([-slope,np.ones(len(b))]))
        fine_v=fine[r][ok]
        hi_v=hi[r][ok,:3]
        hi[r][ok,:3]=unit(hi_v+fine_v-[0,0,1.])
    for name,q in [('albedo',albedo),('normal',hi[:,:,:3]),('orm',orm),('micro',fine)]:
        assert np.isfinite(q).all()
        z=q.reshape(-1,3)[ext]
        dirs=name in ('normal','micro')
        if dirs:
            assert np.min(z[...,2])>0.
            z=(z+1)*127.5
        png(dst/(name+'.png'),z)
        if n>2048 and name!='micro':
            game=dst/'2k'
            game.mkdir(exist_ok=True)
            small=cv.resize(z,(2048,2048),interpolation=cv.INTER_AREA)
            if dirs:small=(unit(small-127.5)+1.)*127.5
            png(game/(name+'.png'),small)
    png(dst/'chip.png',chip*255)
    png(dst/'height.png',128+hi[:,:,3]*17.)
    png(dst/'coverage.png',mask*255.)
    print(key,mode,'maps',n,flush=True)

if __name__=='__main__':
    cv.setNumThreads(3)
    for k in sys.argv[6:]:
        for mode in sys.argv[5]:
            paint(Path(sys.argv[1]),Path(sys.argv[2])/k,int(sys.argv[3]),mode,sys.argv[4])
