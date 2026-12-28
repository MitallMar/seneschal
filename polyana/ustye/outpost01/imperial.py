"""One architecture language across the threshold, the broken lintel and the keystone.
Three recessed bars under the arc of a crown. No text or luminous symbols."""
from stone import *
def badge(x,y,z,scale,rx=0,ry=0,rz=0):
    org=np.array((x,y,z))
    mat=rot(rx,ry,rz)
    def stamp(k,expr,local=(0,0,0),t=1):
        site.part(k,expr,org+mat@(np.array(local)*scale),(rx,ry,rz),t)
    def disc(k,radius,depth,at,t):
        stamp(k,f'cyl({radius*scale:.6f},{depth*scale:.6f},segs=24,z0=0) | rot(90,0,0)',at,t)
    def solid(k,pts,depth,at,t=1):
        # Build in XY, tip up into XZ, then lay the whole badge on the stone.
        pts=np.array(pts)*scale
        stamp(k,loft([(0,pts),(.012*scale,pts*.999),(depth*scale,pts*.97)])+' | rot(90,0,0)',at,t)
    def rule(k,w,h,d,at,t=1):
        stamp(k,'box'+v(scale*w,scale*d,scale*h)+' | bevel(all,'+f'{min(.009,d*.21)*scale:.6f},1)',at,t)
    def arc(k,a,b,r1,r2,at,d):
        points=[(r*cos(t),r*sin(t)) for r,t in ((r1,a),(r2,a),(r2,b),(r1,b))]
        solid(k,points,d,at,u(.69,1.08))
    # Stone and aged copper inlays, with losses on the lower left.
    crest=[(-.384,-.24),(-.301,-.427),(.282,-.427),(.397,-.24),(.48,.432),(-.48,.432)]
    solid('trim',crest,.122,(0,.082,0))
    solid('dark',np.array(crest)*.87,.044,(0,-.016,0))
    solid('seal',np.array(crest)*.8,.038,(0,-.042,0))
    for j in range(13):
        if j==11:continue
        arc('bronze',pi*j/13+.012,pi*(j+1)/13-.012,.258,.316,(0,-.077,.018),.043)
    disc('dark',.108,.033,(0,-.065,.124),.62)
    disc('bronze',.071,.052,(0,-.082,.124),1.11)
    for i in [-1,0,1]:
        a=abs(i)
        left=i*.134
        hh=.315-.09*a
        rule('dark',.106,hh+.056,.027,(left,-.084,-hh/2+.011))
        rule('bronze',.063,hh,.049,(left,-.095,-hh/2+.012))
    for s in [-1,1]:
        for e in [-1,1]:
            disc('bronze',.016,.031,(s*(.312+.033*e),-.073,e*.255+.012),u(.55,1.1))
def gatework():
    rand.seed(1586)
    layer('19 Sunken seal')
    # Extend the keystone through the fractured pediment and give it a bed.
    for j in range(3):
        w=[1.29,1.54,1.18][j]
        brick('voussoir',1.02,32.66,7.79+j*.344,w,1.38,.35,.006,1.31)
    brick('trim',1.02,31.89,7.997,1.49,.49,.93,0,.68)
    box('band',1.02,31.83,8.514,1.59,.66,.17,.028)
    box('ash',1.02,31.96,8.687,1.88,.94,.18,.027)
    badge(1.02,31.593,7.93,1.39)
    # Jamb armour, drip course, hinge sockets.
    for sign in (-1,1):
        x=1.02+sign*2.39
        for j in range(3):
            brick('trim',x,31.85,2.77+j*.727,.487,.216,.714,0,.86)
            for s in [-1,1]:
                box('ash',x+s*.161,31.738,2.77+j*.727,.071,.087,.665,.013,t=.77)
        for z in [3.23,4.52]:
            box('metal',x,31.685,z,.69,.083,.162,.014)
            for b in [-.24,0,.24]:
                site.part('bronze','cyl(0.034,0.041,segs=9,z0=0) | rot(90,0,0)',(x+b,31.657,z),t=u(.7,1.1))
        for z,w in [(4.76,.88),(4.86,1.03),(5.088,1.43),(5.202,1.21)]:
            box('trim',x,31.822,z,w,.524,.096,.018)
        for j in range(2):
            box('band',x,31.812,2.585+j*.15,1.09-.13*j,.595-.12*j,.133,.02)
        # Recessed paired lower hinge surviving on the stone; door long removed.
        for z in [3.08,4.49]:
            X=x-sign*.493
            box('metal',X,32.06,z,.13,.51,.319,.018)
            site.part('bronze','cyl(0.092,0.34,segs=11,z0=-0.17)',(X-sign*.085,31.841,z))
    # Noticeably broken architrave ledges.
    for x,z,w in [(-4.55,4.53,3.98),(4.64,4.53,1.42),(-2.87,7.36,1.21),(-5.09,3.46,2.54)]:
        for i in [-1,1]:
            brick('trim',x+w*.237*i,31.89,z,w*.486,.427,.126,.012,1.13)
    # The shoulders of the buried causeway preserve one matching mark each.
    for sign in [-1,1]:
        x=sign*2.64
        box('trim',x,7.656,.795,.956,.126,.323,.013)
        for s in [-1,1]:
            box('metal',x+s*.44,7.563,.787,.068,.084,.359,.009)
        for n in range(10):
            a=n*pi/5
            site.part('bronze','cyl(0.027,0.039,segs=9,z0=0)',(x+.336*cos(a),8.35+.336*sin(a),.966))
        for j in range(24):
            ring('bronze',x,8.35,.965,.291,.368,j*tau/24+.009,(j+1)*tau/24-.009,.061,u(.58,1.07),.01)
        for i in range(-1,2):
            box('bronze',x+i*.135,7.579,.816,.061,.05,.209-.06*abs(i),.01)
    # The fallen stone is the same width as the missing cap over the first door.
    a=.52
    anchor=np.array([4.51,4.5,-.182])+rot(2,-9,degrees(a))@np.array([.78,0,.378])
    mm=Rotation.from_euler('xyz',[2,-9,degrees(a)],degrees=True).as_matrix()@rot(-90,0,0)
    badge(*anchor,.835,*Rotation.from_matrix(mm).as_euler('xyz',degrees=True))
    # Cut limestone surrounds a slit on the surviving southern shoulder of the gate.
    for x in [-3.61,-3.04]:
        for j in range(4):box('trim',x,31.901,5.811+j*.371,.117,.161,.368,.013,t=u(.87,1.08))
    for z in [5.558,7.151]:box('trim',-3.31,31.785,z,.89,.356,.155,.018)
    # Residue of a string course beneath the upper landing.
    for x in [9.47,11.48]:
        brick('trim',x,24.78,5.67,.37,1.44,.326)
    for j in range(3):
        brick('ash',6.51,23.1,4.523+.42*j,.42,.866,.411,.08,1.31)
    # Under-arc welts, and sockets where the floor of the rotunda used to be.
    x,y=-9.2,21.4
    for j in range(14):
        a=math.radians(53+j*11)
        ring('trim',x,y,5.938,2.545,2.75,a,a+.189,.119,.903,.012)
    for a in [76,113,139,175]:
        phi=math.radians(a)
        for s in [0,1]:
            box('metal',x+(2.634-.034*s)*cos(phi),y+(2.634-.034*s)*sin(phi),4.4+.12*s,.13,.18,.21,.017,(0,0,a))


def border():
    # A thin remaining side walk carries the west approach past the break.
    rand.seed(9217)
    layer('08 Buried gallery')
    for j in range(12):
        y=14.85+j*.704
        r=u(-.118,.115)
        for i in [0,1]:
            x=-5.66+.947*i+.055*sin(.93*j)
            ht=1.79+.121*cos(.46*j)+u(-.028,.028)
            brick('pave',x,y,ht-.192,.96+r*(1 if i else -1),.719,.414,u(-.066,.055),1.69,lean=(u(-3.3,3.8),u(-3.62,3.21)))
    for i in (0,1):
        for j in range(3):
            y=15.4+j*2.444
            for b in range(3):
                brick('ash',-5.64+i*.56,y+.68*b,1.321,.624,.716,.36,.025,1.12)
    for y in [16.0,18.3,20.72]:
        for i in range(5):
            brick('ash',-5.76+.145*i,y,.226+.249*i,.64+.24*i,.55,.237,0,.94)
    # Surviving tread linking the inner pavement to the buried stair.
    brick('step',4.46,14.634,1.481,2.214,.563,.321,.005,.84)
    brick('pave',4.45,13.55,1.302,1.92,.516,.311,.025,1.07)
