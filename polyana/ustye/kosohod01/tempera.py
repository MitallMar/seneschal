"""Directional colour accents. C has a mineral crust, D leaves more open ochre."""
import numpy as np
from mineral import noise,shade,ramp,bell,smooth

def rgb(code):
    return np.array(tuple(bytes.fromhex(code)),dtype='f')

def lim(t):
    return np.clip(t,0.,1.)

def drybrush(u,v,x,y,seed):
    # A row of irregular knife marks. The discontinuities run along the grain.
    v=v/y
    v+=.18*noise(u/42,v/6,61)+.078*noise(u/12,v/2.5,73)
    band=np.floor(v)
    u=u/x+noise(band*2.,0.*u,seed)
    t=u+.27*(v-band)+.13*noise(u*3.4,v*2.7,30)
    cell=np.floor(t)
    h=noise(cell,band,seed+1)
    pressure=.36+.64*bell(((t-cell)-.53)/.41)
    cut=ramp(.015,.2,v-band)*ramp(1.,.75,v-band)
    return pressure*h*(.33+.67*cut)

def glaze(mode,cold,mat,xyz,local,n,tip,ao,wear,rim,cavity,chip,rel,swatch,brush,scale,
          scratch,marble,mottled,soft,var,flow,out,height,rough):
    chipped=mode in ('E','G')
    x,y,z=xyz.T
    X,Y,H=local
    u=X+.41*H+.12*Y
    v=Y+.76*H-.08*X
    dab=drybrush(u,v,22.,6.4,55)
    hatch=drybrush(u+.3*v,v,9.3,2.4,36)
    nib=.61*dab+.46*hatch+.13*soft
    cut=lim(.43+.53*dab+.36*soft+.17*brush)
    fleck=lim(.15+.65*hatch+.36*soft+.14*scratch)
    chip_edge=lim(1.05*wear*cut+.38*rim*fleck)
    ridge=np.maximum(0.,n[:,2])
    plane=lim(.36+.46*ridge-.28*n[:,0]-.21*n[:,1])
    shade_side=lim(.76*ao+.3*cavity+.25*(1.-plane))
    stroke=.46*nib+.22*swatch+.12*brush+.18*scale+.19*rel
    if chipped:
        # Flat chisel strokes. Keep some light hits on a sparse selection of edge pixels.
        nib=.76*drybrush(u+5*var,v+2*mottled,17.,4.,81)+.34*hatch
        chip_edge=lim(.88*wear*ramp(.28,.92,cut)+.28*rim*fleck)
        shade_side=lim(shade_side+.1*(1.-n[:,2]))
    def where(*labels):return np.flatnonzero(np.isin(mat,labels))
    j=where('slate')
    if len(j):
        # The slate has broad blue-grey troughs and warm, rubbed, upturned faces.
        alt=(.24*x[j]-.42*y[j])+.8*rel[j]+3*mottled[j]+1.5*dab[j]
        tone=ramp(362.,439.,z[j])
        strata=lim(.33+.38*var[j]+.19*flow[j]+.22*stroke[j])
        polish=lim(.06+.55*chip_edge[j]+.19*rim[j]+.11*fleck[j]+.07*rel[j]-.2*cavity[j])
        body=rgb('4e605d' if cold else '674a3b')
        pool=rgb('29333b' if cold else '392e34')
        exposed=rgb('cdbd88' if cold else 'd99a57')
        # Broad swings of hue keyed to the orientation of the plane.
        flank=ramp(-.04,.81,n[j,2])
        h=lim(.21+.22*flank+.31*plane[j]+.2*strata+.08*var[j]-.33*shade_side[j])
        c=shade(pool,body,h)
        c=shade(c,exposed,.54*polish)
        b=out[j]
        crease=ramp(31,83,b.mean(axis=1))
        b=b*np.array([.88,.9,.93] if not cold else [.87,.93,.91])
        c=shade(c,b,.35+.23*crease)
        c=shade(c,(rgb('253334') if cold else rgb('352827')),lim(.25*shade_side[j]+.55*(1.-crease)))
        dry=.75*dab[j]+.62*hatch[j]+.32*mottled[j]+.19*soft[j]
        # A narrow, discontinuous golden lip on the oldest cleaved edges.
        d=lim(.04+.29*cut[j]+.16*soft[j]+.15*dry+.22*rel[j])
        c=shade(c,rgb('e4d39e' if cold else 'f1b675'),lim(.67*chip_edge[j]+.29*wear[j]*d+.14*polish))
        c+=(10.5*dry+3.1*rel[j]+6*var[j]+4*tone-4)[:,None]
        if chipped:
            # Faces turn from a cool shale trough to an iron-rich ledge.
            f=lim((n[j]@np.array([-.62,-.06,.78]))*.96+.05+.07*var[j])
            f=lim(f*.85+np.floor(f*5.)*.03)
            pool=rgb('303d3e' if cold else '443737')
            honey=rgb('828872' if cold else '986845')
            raw=shade(pool,honey,f)
            raw=shade(raw,rgb('5a7171' if cold else '514853'),lim(.21-.24*n[j,1]+.17*flow[j]))
            raw=shade(raw,exposed,lim(.48*chip_edge[j]+.19*rim[j]*cut[j]))
            raw+= (8.5*nib[j]+3.6*rel[j]+3*brush[j]+3.7*var[j])[:,None]
            c=shade(c,raw,.69*crease)
            c=shade(c,rgb('f6d79e' if cold else 'f3bc75'),
                    lim(.53*chip_edge[j]+.07*fleck[j]*rim[j]+.1*wear[j]))
            c=shade(c,rgb('392d27' if not cold else '283133'),lim(.23*side_value(n[j,2])+.33*cavity[j]))
        out[j]=c
        height[j]=.53*height[j]+.135*dry+.057*hatch[j]+.11*chip_edge[j]
        rough[j]=lim(.774-.115*polish-.05*dry+.052*ao[j])
    j=where('scute','stone','plate','minor','stem','hook','smallHorn','claw','horn','smallTooth')
    if len(j):
        k=mat[j]
        dark=rgb('26302e' if cold else '38211d')
        med=rgb('606d60' if cold else '81492e')
        hi=rgb('c7b984' if cold else 'ce8247')
        wear_tint=rgb('e5d19b' if cold else 'f4b770')
        f=lim(.12+.46*plane[j]+.26*ridge[j]+.14*flow[j]+.13*mottled[j])
        high=lim(.02+.14*ridge[j]+.32*chip_edge[j]+.15*stroke[j]+.05*fleck[j])
        alpha=lim(.18+.19*rim[j]-.25*ao[j]+.17*dab[j]+.085*rel[j])
        root=lim(.49*bell(tip[j]/.22)+.39*bell((1.-tip[j])/.18))
        c=shade(dark,med,f)
        c=shade(c,hi,high)
        c=shade(c,dark,.24*shade_side[j]+root*.58)
        c=shade(c,out[j],.18+.34*alpha)
        c=shade(c,wear_tint,lim(chip_edge[j]*(.53+.25*ridge[j])+.14*fleck[j]*high))
        c+=(12*nib[j]+4*var[j]+5*stroke[j]+3.6*rel[j])[:,None]
        nail=np.isin(k,['claw','horn','smallHorn','smallTooth'])
        if nail.any():
            d=lim(.16+.46*tip[j]**1.25+.25*plane[j]+.25*chip_edge[j]+.12*flow[j])
            horn=shade(rgb('271919' if not cold else '292324'),rgb('9e6239' if not cold else '8b7150'),d)
            horn=shade(horn,wear_tint,lim(.22*ramp(.68,1.,tip[j])+.26*chip_edge[j]))
            horn+=(6*nib[j]+7*scratch[j])[:,None]
            c=np.where(nail[:,None],horn,c)
        if cold:
            c=shade(c,rgb('dfc99a'),(k=='hook')*lim(.31*chip_edge[j]+.61*ramp(.68,1.,tip[j])))
        if chipped:
            # Broad colour planes stop the fine texture from consuming the silhouette.
            beam=lim(.38+.41*n[j,2]-.26*n[j,0]-.12*n[j,1]+.06*mottled[j])
            stone=shade(rgb('283634' if cold else '412a25'),rgb('76816f' if cold else '925333'),beam)
            stone+=(10*nib[j]+3.8*rel[j]+3*flow[j])[:,None]
            stone=shade(stone,wear_tint,lim(chip_edge[j]*.64+.23*rim[j]*fleck[j]))
            weight=.55-.35*nail-.24*(k=='hook')
            c=shade(c,stone,weight)
            c*=np.clip(1.-.22*root-.1*shade_side[j],.64,1.)[:,None]
            if cold:
                c=shade(c,rgb('d8bc86'),(k=='smallHorn')*lim(.45+.28*tip[j]))
                c=shade(c,rgb('efe2bb'),(k=='hook')*lim(.33*chip_edge[j]+.25*ramp(.79,1.,tip[j])))
        out[j]=c
        height[j]=height[j]*.54+.12*nib[j]+.058*stroke[j]+.064*chip_edge[j]
        rough[j]=lim(.728-.12*chip_edge[j]-.028*flow[j]-.087*nail)
    j=where('spade','finger','bite','bite2')
    if len(j):
        # Outside = dark stone dust. The exposed enamel follows the actual overlap
        # of the cutters, no per-pose texture or timed reveal.
        k=mat[j]
        upper=np.isin(k,['finger','bite2'])
        t=tip[j]
        lip=lim((1.-upper.astype(float))*ramp(-87.,-26.,H[j])+upper*ramp(64.,18.,H[j]))
        inside=lim(lip*ramp(41.,140.,X[j]))
        tooth=np.isin(k,['bite','bite2'])
        face=lim(.23+.3*plane[j]+.23*t+.19*stroke[j]+.1*marble[j]-.15*ao[j])
        copper=rgb('b37335' if mode=='C' else 'cd8637')
        c=shade(rgb('633523'),copper,face)
        c=shade(c,rgb('e29b46'),lim(.31*inside+.06*ridge[j]+.19*tooth+.18*t))
        crust=lim(.28+.18*var[j]+.13*flow[j]+.29*(1.-inside)-.16*plane[j])
        if mode=='D':crust*=.27
        c=shade(c,rgb('654532'),crust)
        c=shade(c,rgb('f6c37c'),lim(.6*chip_edge[j]+.13*inside+.18*rim[j]*cut[j]))
        c+=(11*nib[j]+3.5*scratch[j]+6*rel[j]+4*marble[j]+3*soft[j])[:,None]
        gold=shade(rgb('ed9823'),rgb('ffe598'),lim(.15+.42*plane[j]+.3*flow[j]+.16*t+.2*fleck[j]))
        if chipped:
            outer=lim(.56+.58*(1.-inside)-.27*plane[j]-.22*chip_edge[j])
            worn=shade(rgb('6d3e28'),rgb('bd7333'),lim(.14+.62*plane[j]+.18*flow[j]))
            worn+= (11*nib[j]+4*scratch[j]+3*rel[j])[:,None]
            c=shade(c,worn,outer*(.76 if mode in ('E','G') else .45))
            c=shade(c,rgb('f4b65d'),lim(.51*chip_edge[j]+.36*inside*plane[j]+.16*tooth*t))
            c=shade(c,rgb('5a3122'),.46*ramp(.03,.94,ao[j])+.19*ramp(.14,.44,cavity[j]))
            gold=shade(rgb('ef9723'),rgb('ffeeb8'),lim(.45+.36*t+.15*nib[j]))
        out[j]=shade(c,gold,lim(chip[j]*1.2))
        height[j]=.18*nib[j]+.086*grainy_field(scratch[j],marble[j])+.07*chip_edge[j]
        rough[j]=lim(.69-.12*inside-.11*chip_edge[j]-.052*stroke[j])
    j=where('hide','lid','lip','belly','dark')
    if len(j):
        out[j]*=np.array([.69,.67,.67] if not cold else [.67,.69,.74])
        out[j]+=(4*nib[j]+2*rim[j])[:,None]
        rough[j]=.61-.04*flow[j]
    j=where('iris')
    if len(j):out[j]*=[.79,.72,.68]
    j=where('calcite','ivory')
    if len(j):
        t=ramp(.04,.55,tip[j])
        out[j]=shade(out[j],rgb('a47e50' if not cold else 'a18c63'),.21-.12*t)
        out[j]+=(12*nib[j]+4*fleck[j])[:,None]
    if chipped:
        height*=.8
        j=where('eye','pupil','iris')
        rough[j]=np.maximum(.17,rough[j]-.047)
        j=where('calcite')
        out[j]+=np.array([2.,-3.,-4.])
    if mode=='G':
        if cold:
            j=where('hook','stem','ivory','stone','scute','slate','plate','minor')
            op=mat[j]
            water=lim(.27*flow[j]+.23*var[j]+.43-.13*ridge[j])
            patina=shade(rgb('243536'),rgb('4e7265'),lim(.21+.55*plane[j]+.21*nib[j]))
            accent=lim(.19+.29*water-.27*wear[j])
            wet=lim(.28+.55*ramp(427.,171.,z[j])+.12*flow[j])
            c=shade(out[j],patina,accent*wet)
            sickle=op=='hook'
            ivory=op=='ivory'
            # Worn inside of the hook and trapped sediment at the hinge.
            line=lim(.63*chip_edge[j]+.27*rim[j]+.14*scratch[j])
            c=shade(c,rgb('dbcc96'),sickle*lim(.51*line+.39*ramp(143.,219.,X[j])))
            c=shade(c,rgb('302e28'),sickle*ramp(.28,.04,tip[j])*.42)
            pearl=shade(rgb('a68655'),rgb('ffedbc'),lim(.29+.61*tip[j]+.2*plane[j]+.16*scratch[j]))
            out[j]=np.where(ivory[:,None],pearl,c)
            rough[j]-=.15*wet
        else:
            j=where('spade','finger','bite','bite2')
            k=mat[j]
            upper=np.isin(k,['finger','bite2'])
            tooth=np.isin(k,['bite','bite2'])
            u1=H[j]+2.4*rel[j]+3.*nib[j]
            exposed=np.where(upper,ramp(52.,4.,u1),ramp(-77.,-38.,u1))
            land=exposed*ramp(69.,139.,X[j])*ramp(-82.,-3.,Y[j])
            iron=shade(rgb('493126'),rgb('a46335'),lim(.28+.58*plane[j]+.19*flow[j]))
            iron=shade(iron,rgb('d8a966'),lim(.51*chip_edge[j]+.12*rim[j]))
            iron+=(9*nib[j]+5*swatch[j]+4*var[j]+2.5*rel[j])[:,None]
            blend=lim(.16+.48*land+.22*tooth+.08*fleck[j]+.1*plane[j])
            c=shade(iron,out[j],blend)
            c=shade(c,rgb('fbbe59'),lim(.39*land+.07*tooth))
            broken=shade(rgb('ff9816'),rgb('ffeba0'),lim(.38+.27*tip[j]+.25*brush[j]+.1*fleck[j]))
            out[j]=shade(c,broken,lim(chip[j]*1.18))
            rough[j]=lim(.76-.21*land-.22*chip_edge[j])
        j=where('scute','plate','horn')
        # Local shadows underneath the overhang separate the scutes at the mouth.
        hood=ramp(-223.,-305.,y[j])*ramp(180.,125.,abs(x[j]))*ramp(292.,229.,z[j])
        out[j]*=(1.-.19*hood)[:,None]
    rough[:]=np.clip(rough,.17,.96)

def side_value(t):return 1.-ramp(-.2,.7,t)

def grainy_field(x,y):
    return .61*x+.39*y
