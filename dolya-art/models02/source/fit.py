"""Static wardrobe studies for the illustrated character sheet."""
from pathlib import Path
src=Path(__file__).with_name("maquette.py")
exec(compile(src.read_text("utf8"),str(src),"exec"))
from mathutils.bvhtree import BVHTree
from math import sqrt
heads=Path(__file__).with_name('heads.py')
exec(compile(heads.read_text('utf8'),str(heads),'exec'))
# x/y multipliers at the hem, waist, chest, shoulder and neck; height landmarks in metres.
fits=[
 ("Human",[(0,1.0,1.),(.70,1.,1.),(1.05,1.,1.),(1.27,1.,1.),(1.4,1.,1.),(1.53,1.,1.),(1.81,1.,1.)]),
 ("Saive",[(0,.89,.92),(.796,.89,.925),(1.18,.87,.91),(1.423,.87,.91),(1.568,.85,.89),(1.71,.90,.97),(2.015,.91,.98)]),
 ("Orc",[(0,1.21,1.19),(.735,1.21,1.19),(1.11,1.21,1.25),(1.385,1.34,1.31),(1.55,1.35,1.29),(1.724,1.23,1.2),(2.04,1.17,1.16)]),
 ("Tull",[(0,.886,.89),(.411,.917,.95),(.683,.924,.974),(.861,.875,.929),(.96,.866,.93),(1.065,.872,.91),(1.315,.895,.929)])]
fits.extend([
 ("Human_f",[(0,.86,.92),(.669,.978,.966),(.972,.78,.85),(1.198,.91,1.005),(1.316,.855,.914),(1.437,.906,.90),(1.705,.92,.962)]),
 ("Saive_f",[(0,.82,.863),(.743,.879,.912),(1.099,.71,.799),(1.337,.811,.945),(1.47,.771,.85),(1.596,.814,.87),(1.876,.90,.946)]),
 ("Orc_f",[(0,1.092,1.07),(.70,1.15,1.10),(1.039,1.008,1.052),(1.313,1.18,1.22),(1.469,1.139,1.12),(1.624,1.076,1.07),(1.927,1.09,1.06)]),
 ("Tull_f",[(0,.832,.836),(.397,.902,.904),(.634,.761,.896),(.817,.839,.888),(.918,.791,.824),(1.016,.826,.824),(1.252,.877,.918)])])
source_heights=[0,.70,1.05,1.27,1.4,1.53,1.81]
def fit_vertex(p,index):
    i=next((k-1 for k,z in enumerate(source_heights) if z>p.z and k>0),5)
    t=(p.z-source_heights[i])/(source_heights[i+1]-source_heights[i])
    profile=fits[index][1]
    h,x,y=V(profile[i]).lerp(V(profile[i+1]),t)
    return V((p.x*x,p.y*y,h))
def bake(obj):
    m=obj.data
    tree=BVHTree.FromPolygons([v.co for v in m.vertices],[p.vertices[:] for p in m.polygons])
    cc=m.color_attributes['Pigment'].data
    rays=[]
    count=6 if "quick" in sys.argv else 24
    for j in range(count):
        h=(j+.37)/count
        r=sqrt(1-h)
        rays.append(V((r*cos(j*2.39996),r*sin(j*2.39996),sqrt(h))))
    samples=[(v.co.copy(),v.normal.normalized()) for v in m.vertices]
    for index,(pos,norm) in enumerate(samples):

        if norm.length<.05:continue
        origin=pos+norm*.0035
        orient=norm.to_track_quat('Z','Y')
        ao=0.
        for ray in rays:
            distance=tree.ray_cast(origin,orient@ray,.201)[3]
            if distance is not None:ao+=1.-distance/.203
        strength=max(.42,1.-.81*ao/count)
        col=cc[index]
        col.color=tuple(v*strength for v in col.color[:3])+(1.,)
def lace(p,q,rr,c,mi=0,n=7):
    a=V(p);b=V(q)
    for j in range(n):
        beam(a.lerp(b,j/n),a.lerp(b,(j+.62)/n),rr,c,mi,4)
def wrap(k):
    # Radial panels. All eight sizes retain the same seams and stitch indices.
    col=['872f25','555c33','3a416e'][k]
    trim=['aa6438','9e874f','967344'][k]
    width=[1.04,.968,.965][k]
    N=64
    def point(t,r,flare=0):
        c,s=cos(t),sin(t)
        ztop=1.509+.018*cos(t*3+.4)-.036*max(0,s)**3+.035*max(0,-s)
        hem=1.138+.037*k+.065*s+.051*cos(t+.43)+.028*sin(3*t)+.014*sin(9*t)
        flex=sin(min(1.,r*1.29)**.62*1.575)
        width_r=.128+.265*flex+.016*r
        depth=.128+.133*sin(min(1,r*1.32)**.76*1.57)+.021*r
        a=t+.16*sin(2*t+r*2)
        f=1.+(.016+.052*r)*cos(a*9.+r*1.7)+.023*sin(t*5-r*3)+.011*cos(t*13-1.6*r)
        # A collected fold on the right, and the short sweeping edge at the throat.
        z=ztop+(hem-ztop)*r+.051*(1-r)**3*(1 if on_form else .32)+.027*abs(c)**4*sin(pi*r)-.014*sin(pi*r)*cos(a*6.)-.022*max(0,s)*cos(3.*t)*sin(pi*r)
        return V((c*(width_r*width*f+flare),.054-.045*r+s*(depth*f+flare),z))
    rows=[]
    def ring(r,p=0):return [point(tau*n/N,r,p) for n in range(N)]
    # Open neckline. Fold the profile back under the cloth for believable thickness.
    steps=[1.,.945,.84,.68,.53,.42,.29,.215,.145,.096,.053,.025,0.]
    rows=[ring(r) for r in steps]
    part.add(rows,col,0,True,[.72,.92,.98,.89,1.,.84,.99,.90,1.,.88,.84,.73,.60],caps=False)
    part.add([ring(1.,-.009),ring(1.)],trim,0,True,caps=False)
    part.add([ring(r,-.009) for r in reversed(steps)],'3e2d27',0,True,caps=False)
    part.add([ring(0.),ring(0.,-.009)],trim,0,True,caps=False)
    def at(m,r,f=.004):return point(tau*m/N,r,f)
    cable([at(i,.982) for i in range(N+1)],.006,trim,n=5)
    for i in range(N):
        if i%7:beam(at(i,.934),at(i+.61,.934),.0025,'c39562',0,4)
        if i%4!=3:beam(at(i,.24,.009),at(i+.47,.24,.009),.0028,'d0a570',0,4)
    for j in range(2):
        path=[at(i,.038+.104*j+.035*cos(i*tau/N*2+j*1.36),.01)+Z*(.01+.009*sin(tau*i/N*3+j)) for i in range(N+1)]
        path[-1]=path[0].copy()
        cable(path,[.024,.018][j],col,n=9)
    for t in (12,21,35,53):
        seam=[at(t+.35*sin(r*4.4),r,.003) for r in steps[:-4]]
        cable(seam,.003,trim,n=4)
    # A two-notch team tab, dyed rather than raised metal.
    for i in range(2):
        a,b=at(11.25+i,.75,.007),at(10.55+i,.56,.007)
        cable([a,at(10.9+i,.66,.01),b],.0065,'dfc496',n=5)
    return at(16.,.48,.008)
def clasp(spot,scale):
    p=V(spot)
    beam(p-Y*.027,p+Y*.006,.046*scale,'a27944',2,14,bevel=True)
    loop(p+Y*.004,X,Z,(.038*scale,.038*scale),.004,'dfbd7d',2,14,5)
    rivet(p+Y*.01,'bf9550',.016*scale)
    for j in (-1,1):
        a=p+Y*.019+X*(.008*j)
        beam(a-X*.009-Z*.011,a+X*.009+Z*.011,.003,'ded2ab',2,5)
def details(k):
    # Travelling kit, laced boot wraps and a separate weathered field satchel.
    for sign in (-1,1):
        x=sign*.115
        for n in range(3):
            p=(x,.155,1.072+n*.036)
            beam(p,(x*.91,.165,1.088+n*.036),.0035,'8f6634',1,5)
    p=V((.183,-.174,.92))
    cable([(.12,-.104,1.039),(.161,-.209,1.014),(.217,-.207,.995)],.011,leather,1)
    box(p,(.14,.097,.154),leather,1,(2,6,-17),.47)
    box(p+V((-.01,-.051,.042)),(.152,.028,.074),tan,1,(-9,6,-17),.45)
    rivet(p+V((-.011,-.069,.037)),'b58146',.012)
def tailors_dummy(i):
    # Timber forms without facial features. Head and neck indicate figure scale.
    c='88644b'
    loft([(1.455,.08,.08),(1.58,.075,.075),(1.59,.102,.107),(1.698,.108,.122),(1.756,.082,.09),(1.782,.028,.042)],c,1,18,(0,.059,0),shape=.8)
    beam((0,.059,1.773),(0,.059,1.809),.026,brass,2,12,bevel=True)
    if i%4==1:
        for s in (-1,1):
            beam((.09*s,.057,1.62),(.184*s,.004,1.707),.031,c,1,6,.007)
def undercoat():
    # A vertical run of toggle clasps, an overlapping front and bias-bound seams.
    for s in (-1,1):
        cable([(.016*s,.165,1.05),(.026*s,.182,1.126),(.031*s,.216,1.227),(.049*s,.235,1.34)],.008,'392424',1)
        cable([(.016*s,.274,.734),(.026*s,.243,.806),(.029*s,.193,.935),(.033*s,.164,1.016)],.007,'94734c',1)
    for j in range(3):
        z=1.094+.062*j;y=.176+.021*j
        beam((-.037,y,z),(.041,y,z+.004),.008,'a77c51',1,7)
        rivet((.036,y,z+.002),'c89a5f',.009)
def dummy(i):
    global part,on_form
    on_form=True
    part=Part()
    coat,_=body(0)
    for s in (-1,1):
        arm((s*.216,.051,1.344),(s*.277,.037,1.048),(s*.347,.166,.837),coat,leather)
    undercoat()
    start_vertex=len(part.v)
    first=len(part.f)
    anchor=wrap(0)
    end_vertex=len(part.v)
    last=len(part.f)
    details(0)
    tailors_dummy(i)
    part.v=[fit_vertex(p,i) for p in part.v]
    # Test the outer garment shell against the coat, belt, seam tape and arms.
    a=BVHTree.FromPolygons(part.v,part.f[:first]+part.f[last:])
    b=BVHTree.FromPolygons(part.v,part.f[first:first+64*12])
    contacts=a.overlap(b)
    lining=BVHTree.FromPolygons(part.v,part.f[first+64*12:last])
    print('LINING',fits[i][0],len(a.overlap(lining)))
    print("SHELL",fits[i][0],len(contacts),[(x,y,tuple(round(z,3) for z in part.v[part.f[first+y][0]])) for x,y in contacts[:1]])
    if 'probe' in sys.argv:
        if i==0:print("SHELL areas",sorted(set((x//100,y//64,y%64) for x,y in contacts)))
        return
    assert not contacts and not a.overlap(lining), 'coat contact'
    clasp_start=len(part.v)
    clasp(fit_vertex(anchor,i),1.)
    o=part.mesh(fits[i][0],((i%4-1.5)*1.59,3.+2.5*(i//4),0))
    for name,start,end in [('Cape',start_vertex,end_vertex),('Brooch',clasp_start,len(part.v))]:
        o.vertex_groups.new(name=name).add(list(range(start,end)),1.,'REPLACE')
    bake(o)
    save_model(o,'people')
    return o
def hero(k):
    global part
    # Redraw the local study with the same three proportions, new shoulder layers and relief.
    make_person(k)
    # Bias cut linen between the coat and the open neckline.
    loft([(1.413,.156,.141),(1.472,.139,.135),(1.485,.121,.113),(1.52,.109,.106),(1.541,.093,.092)],'746047',0,30,(0,.07,0),fold=.077,drape=.021)
    for j in range(3):
        cable([(.111*cos(tau*i/36),.068+.118*sin(tau*i/36),1.473+j*.019+.021*cos(tau*i/36+j)-.016*sin(tau*i/36)) for i in range(37)],.014,['4d4034','84694f','685642'][j],0,8)
    anchor=wrap(k)
    details(k)
    clasp(anchor,1.)
    if k==0:box((-.188,-.417,1.151),(.066,.026,.095),'6a402b',1,(0,-12,6))
    # Make the coat sleeves and pack conform to a narrower torso in the maquette.
    for p in part.v:
        s=max(0.,min(1.,(1.586-p.z)/.158))
        if k==2 and p.x<-.388:continue
        p.x*=1.-s*[.085,.146,.11][k]
        p.y*=1.-s*.06
    obj=part.mesh(['Guard','Scout','Mage'][k],((k-1)*1.8,0,0))
    bake(obj)
    save_model(obj,'people')
    return obj
if 'probe' not in sys.argv:
    for k in range(3):hero(k)
if 'quick' not in sys.argv:
    for i in range(8):dummy(i)
bpy.ops.object.select_all(action='DESELECT')
if 'quick' not in sys.argv and 'probe' not in sys.argv:bpy.ops.wm.save_as_mainfile(filepath=str(root/'Blender'/'Fitting.blend'),compress=True)
