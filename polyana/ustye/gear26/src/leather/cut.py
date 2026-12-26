"""Patterns for the folding emergency pouch and the travel pack. All dimensions in mm."""
from math import sin, cos, sqrt
import numpy as np
from pattern import g, clamp, lin, metric_curve
from atlas import bell, sat


def press(a,b,r):
    """Round the shoulder of a crease approaching an outer envelope."""
    return min(a,b) - .25*r*max(0,1-abs(a-b)/r)**2


def bound(edge, chamfer, scale=1, with_thread=True):
    def paint(p):
        x, y = p.dx, p.h-p.y
        on_diag = (x < chamfer) & (y < chamfer)
        d = np.where(on_diag,(x+y-chamfer)*.7071,np.minimum(x,y))
        along = np.where(on_diag,(x-y)*.7071, np.where(x < y, -y, x))
        a = sat(.5+(scale-d)/p.mm)
        if edge:
            p.color(edge, a*(.93+p.noise(1.2)*.064))
            p.r = p.r*(1-a) + a*.48
        p.tint(1-.42*bell((d-scale)/.78)+.13*bell((d-1.1)/.84))
        p.raise_mm += .51*a + .28*bell((d-1)/.81)-.21*bell((d-scale)/.62)
        if with_thread:
            p.thread(d-scale-1.38, along, pitch=4.04 if scale<6 else 5.57, diameter=.88 if scale<6 else 1.21)
        p.tint(.86+.14*bell((p.u-.49)/.5))
    return paint


def clipped(mm):
    def f(q, x, s, length):
        return x, -max(0.,abs(q)-f.threshold)*f.half * clamp(1-(length-s)/(mm*1.52))
    def create(w):
        f.half=w*.5
        f.threshold=1.-mm/(w*.5)
        return f
    return create


def trim(width, holes=(), thread=True, tip=0, edge=2., mark=None):
    def paint(p):
        d = p.dx
        along = p.y
        if tip:
            q = p.h-p.y
            dd = (q-np.abs(p.x-width/2)*tip)*.8
            along = np.where(dd<d, (p.x-width/2)*1.21, p.y)
            d = np.minimum(d, dd)
        p.tint(1-.28*bell(d/.62) + .21*bell((d-.93)/.66)-.19*bell((d-edge)/.62))
        p.raise_mm += -.15*bell((d-edge)/.67)+.1*bell((d-.95)/.57)
        if thread:
            p.thread(d-edge,along,pitch=4.2 if width<28 else 5.0, diameter=.91 if width<26 else 1.15)
        for s in holes:
            p.hole(width*.5,s,width*.084)
        if mark is not None:
            p.tint(1-.34*bell((p.y-mark)/(.73*width)))
    return paint


def end(q, dx, distance, length):
    return dx, -.72*abs(dx)*clamp(1-(length-distance)/(abs(dx)*.8+9))


def pouch(s):
    lod = s.lod
    s.start('Olive canvas')
    def warp(u,v,w,x,y,z):
        ac = abs(u)
        front = clamp((v-.12)/.74)
        # Deep gusset at each end, a gathered bottom, two broad oblique pressure creases.
        fold = -9*g((w+.51-.33*u)/.134)*g((u+.24)/.54)
        fold += 4.7*g((w+.7-.23*u)/.146)*g((u+.29)/.58)
        fold -= 6.4*g((w+.40+.38*(u-.8))/.115)*g((u-.92)/.25)
        fold += 3.4*sin(11*w+1.6*u)*g((u+.89)/.18)
        fold += 2.8*sin(10*u+3.1*w)*sin(2.4*w)
        y += front*(fold*(1-.82*g((ac-.516)/.12)) - 2*g((ac-.516)/.147))
        x += u*ac**4*(1.9*sin(7*w+3*v)-11.8*g((v+w*.26)/.37)-1.4*cos(11*w+u))
        z += 1.2*sin(7*u+v)+2*g((ac-.52)/.13)*(-w)
        y = press(y,73.75+4*clamp((-z-3)/10)-2.5*g((abs(x)-52)/10),5.4)
        edge = clamp((abs(abs(x)-52)-10)/15)
        y = press(y,70.2+edge*15-7.9*clamp((-z-33)/16),6)
        z = -press(-z,49.7+edge*6.5,4.2)
        z -= (2.1+.0068*(y-45)**2+1.6*g((abs(x)-52)/10))*max(0,w)**2
        return x,y,z
    def face(p):
        u, v = 2*p.u-1, 2*p.v-1
        f = abs(u)
        p.tint(1 - .31*bell((v+.01)/.19) - .42*bell((f-.52)/.128)- .20*bell((f-.94)/.19))
        for a,b,w,c in [(-.51,.33,.13,-.24),(-.39,-.45,.096,.93),(-.53,-.68,.083,-.9),(-.52,.98,.14,.12)]:
            d = v-a-b*(u-c)
            gate = bell((u-c)/(.43 if abs(c)<.5 else .22))
            p.tint(1 + (.127*bell((d+.14)/w)-.23*bell(d/w))*gate)
            p.raise_mm += .61*(bell((d+.14)/w)-bell(d/w))*gate
    def side(p):
        dx = 2*p.u-1+(.5-p.v)*.49
        p.tint(1-.41*bell(dx/.28))
        p.raise_mm -= bell(dx/.32)
    def back(p):
        p.thread(p.dy-9,p.x,pitch=4.2,diameter=.9)
        p.thread(p.dx-11,p.y,pitch=4.2,diameter=.9)
        p.tint(1-.29*bell((abs(p.x-p.w/2)-52)/14) - .22*bell((p.y-p.h+23)/11))
    s.pillow((0,46,-6),(201,56,94),14,(8,4,5) if lod else (23,10,15),'moss',warp,
             {(1,1):face,(0,1):side,(0,-1):side,(1,-1):back})
    s.start('Bound cover')
    path = [(16.9,22),(19,38),(33,46),(55,46),(72,40),(79,24),(79,1)] if lod else [
        (16.9,16),(16.9,30),(19,37),(25,42),(35,45),(45,46),(55,46),(65,44),(72,40),
        (76,34),(78,28),(79,22),(79,16),(79,10),(79,5),(79,1)]
    width = 199
    def bend(q,dx,dist,y,z):
        return (-2.35*g((abs(dx)-52)/10.)+.83*sin(.09*dx+dist*.13)
                +1.37*sin(dx*.041-dist*.065)-.76*cos(.128*dx-dist*.095))*clamp((y-28)/34)
    def paint_flap(p):
        bound((101,53,35),14,4.4)(p)
        x = p.x-p.w/2
        z = p.h-p.y
        p.tint(1-.40*bell((abs(x)-52)/11.) + .085*np.sin(x*.09+p.y*.13) -.048*np.cos(.128*x-p.y*.095))
        p.tint(1-.24*bell((z-21-x*.37)/6)*bell((x+15)/34)+.14*bell((z-28-x*.37)/7)*bell((x+16)/36))
    across = [-1,-.86,-.52,0,.52,.86,1] if lod else sorted(lin(-1,1,16)+[-.86,.86])
    s.ribbon(0,path,width,3.8,'oat',across,bend=bend,taper=clipped(14)(width),ink=paint_flap, density=1.27)
    for k in (-1,1):
        x = k*52
        s.start('Belt keeper '+str(k))
        path = ([(1.8,8),(1.8,60),(9,63),(17,60),(17,8)] if lod else
                [(1.8,8),(1.8,59),(3,62.3),(6,64),(9.5,64.4),(13.5,64),(16,62),(17,59),
                 (17,10),(16,7),(13,5),(8,4.8),(4,5)])
        s.ribbon(k*59,path,27,3.5,'harness',closed=True,ink=trim(27,thread=False,edge=1.2))
        s.start('Harness '+str(k))
        strap_path = ([(18,-29),(18,33),(28,47),(57,49),(78,40),(82,17),
                       (81,-7),(74,-42),(60,-55),(32,-55),(20,-45)] if lod else [
            (18.7,-28),(18.7,30),(19,38),(24,43),(30,46),(39,48),(49,48.5),
            (58,48),(68,45),(76,39),(79,33),(81,26),(82,16),(82,6),(81,3),
            (81,-.5),(82,-4),(82,-8),(80.5,-11),(76,-15),(74,-22),(74,-31),
            (73,-40),(70,-47),(65,-51),(56,-53),(44,-54),(32,-53),(25,-51),
            (20,-46),(18.7,-40)])
        if lod:
            strap_path[1] = (18.7,33)
        dist = metric_curve(strap_path)
        mark = dist[6 if lod else 17]
        s.ribbon(x,strap_path,16,3.25,'harness',1 if lod else 3,closed=True,
                 ink=trim(16,(mark-18,mark+16),thread=False,edge=1.48,mark=mark),density=1.09)
        s.start('Buckle '+str(k))
        s.buckle(x,83,-5,22,22,3.4)


def pack_body(s):
    lod = s.lod
    s.start('Chestnut body')
    def warp(u,v,w,x,y,z):
        a=abs(u)
        front=clamp((v-.12)/.85)
        # Soft leather, age creases pressed into the body below the buckle, gathered sides.
        x += u*(-8.*clamp(w+.2) + a**3*(4.4*sin(12*w+v*2)-15*g((v+.14*sin(9*w))/.34)*g((w-.59)/.35)))
        y += front*(5*sin(u*6+w*4)*cos(w*7.2)-3.4*sin(w*9-u*5)-2*g(u/.22))
        y += front*(-9*g((w+.58+.3*u)/.079)*g((u-.57)/.41)
                -7*g((w+.51-.46*u)/.06)*g((u+.64)/.36)
                -7*g((w-.07-.31*u)/.09)*g((u+.42)/.53))
        z += 1.9*sin(u*6.4+v*2)+1.4*cos(8*u-1.8*v)
        y = press(y, 154.6+10.2*clamp((abs(x)-(46 if lod else 24))/27) - 5.2*clamp((z-13)/30), 8)
        z -= (8.+.0043*(y-80)**2 + abs(u)**4*4)*max(0,w)**2
        return x,y,z
    def faced(p):
        x,y = p.x-p.w/2, p.y
        u,v = p.u*2-1,p.v*2-1
        p.tint(1-.36*bell((v-.1)/.13)-.42*bell(x/25)*sat((v+1)*7)-.27*bell(y/37)
                +.106*bell((p.dx-19)/8)-.22*bell(p.dx/12))
        p.thread(p.dx-14,y,pitch=5.56,diameter=1.23)
        for offset,slope,center,ww in [(-.58,-.3,.57,.41),(-.51,.46,-.64,.36),(.07,.31,-.42,.53)]:
            d = (v-offset-u*slope)/.075
            h = (.14*bell(d+1.37)-.21*bell(d))*bell((u-center)/ww)
            p.tint(1+h)
            p.raise_mm += 3*h
    def rear(p):
        p.thread(p.dx-14,p.y,pitch=5.56,diameter=1.23)
        p.tint(1-.27*bell((abs(p.x-p.w/2)-90)/34)-.19*bell(p.dy/42))
    def side(p):
        p.tint(1-.32*bell((p.u-.5)/.14)-.30*bell((p.v-.34)/.34))
        p.thread(p.dx-8,p.y,pitch=5.65,diameter=1.16)
    s.pillow((0,81,-2),(302,154,336),24,(6,4,5) if lod else (17,9,19),'chestnut',
             warp,{(1,1):faced,(1,-1):rear,(0,1):side,(0,-1):side})
    s.start('Chamfered lid')
    path = ([(6.4,116),(10,145),(37,166),(118,166),(154,152),(168,115),(168,80),(167,26)] if lod else [
        (6.4,116),(6,139),(12,151),(23,157),(42,165),(64,167),(90,168),(117,167),(139,162),(153,156),
        (161,146),(165,133),(167,115),(168,97),(168,83),(168,72),(168,56),(168,42),(167,26)])
    def bend(q,dx,dist,y,z):
        t=clamp((y-38)/61)
        return t*(-2*g(dx/26)+3.62*sin(dx*.056+dist*.041)+1.83*cos(.077*dx-dist*.09)
                  -7*abs(q)**5-1.1*g((abs(dx)-113)/17))
    def paint_lid(p):
        bound((228,176,112),41,10.1)(p)
        x = p.x-p.w/2
        p.tint(1-.40*bell(x/26)-.24*bell((p.y-76)/74)+.065*np.sin(x*.056+p.y*.041))
    across = [-1,-.73,-.37,0,.37,.73,1] if lod else sorted(lin(-1,1,18)+[-.73,.73])
    s.ribbon(0,path,308,7.2,'chestnut',across,bend=bend,taper=clipped(41)(308),ink=paint_lid,
             edge='edge',density=1.22)
    for k in (-1,1):
        for x,z,w,h in [(84,122,45,56),(116,-112,38,61)]:
            s.start('Shoulder tab '+str(k*x), lambda q:(q[0],-q[1],q[2]))
            def back_ink(p):
                p.thread(p.dx-3,p.y,pitch=5.16,diameter=1.15)
                p.thread((p.y-6)-p.x*(p.h-12)/p.w,p.x,pitch=4.33,diameter=1.48)
                p.thread((p.h-p.y-6)-p.x*(p.h-12)/p.w,p.x,pitch=4.33,diameter=1.48)
            s.pillow((k*x,-4.5,z),(w,7.9,h),2.6,(1,1,1) if lod else (4,2,5),
                     'harness',ink={(1,1):back_ink})
            if not lod:
                s.start('Tab rivet '+str(k*x),lambda q:(q[0],-q[1],q[2]))
                s.stud(k*x,-1.6,z,4.25)
    s.start('Centre tab')
    path = ([(10,132),(33,170),(94,174),(138,170),(164,152),(173,101),
             (173,24),(169,-12),(161,-54),(160,-101),(160,-141)] if lod else
            [(10,126),(13,146),(22,160),(37,170),(53,172),(78,173),(100,174),
             (123,172),(141,169),(154,163),(164,152),(169,140),(171,126),
             (172,110),(172,86),(173,67),(174,42),(174,29),(173,23),(170,14),
             (169,10),(172,2),(173,-8),(171,-18),(166,-28),(162,-36),
             (159,-44),(158,-61),(158,-81),(158,-102),(158,-117),(157,-129),(155,-141)])
    mark = metric_curve(path)[7 if lod else 22]
    s.ribbon(0,path,41,5.1,'harness',2 if lod else 6,taper=end,
             ink=trim(41,(mark+60, mark+89),tip=.72,edge=3.15,mark=mark),density=1.35)
    s.start('Central brass')
    s.buckle(0,175,-9,59,64,7.05)


def pack_pockets(s):
    lod = s.lod
    for k in (-1,1):
        def place(pt):
            x,y,z=pt
            return (k*(136+y*.9871)+x*.16, 84-k*x*.9871+y*.16, z-42)
        s.start('Pocket '+str(k),place)
        def fold(u,v,w,x,y,z):
            x += u*(1.9*sin(w*6+v*1.42)+1.-3*g((w-.72)/.31))
            y += clamp(v)*(-2*g((u+.4*w)/.39)+1.15*cos(9*u+3*w)+1.65*sin(6*w-u))
            return x,y,z+1.2*sin(u*4.3+v)
        def stitching(p):
            d=np.minimum(p.dx,p.y)
            p.tint(1-.3*bell((p.v-.6)/.13)-.24*bell((p.u-.5)/.135)+.12*bell((d-8)/4))
            p.thread(d-7,np.where(p.dx<p.y,p.y,p.x),pitch=5.4,diameter=1.18)
        s.pillow((0,34,0),(110,60,151),14,(4,2,4) if lod else (8,5,10),'chestnut',fold,
                 {(1,1):stitching},density=.94)
        s.start('Pocket lid '+str(k),place)
        path = ([(11,65),(28,82),(52,81),(64,68),(70,44),(70,21)] if lod else
                [(10,63),(18,76),(29,81),(43,82),(54,80),(62,73),(67,63),
                 (69,53),(70,45),(70,35),(70,27),(70,21)])
        def rumple(q,x,dist,y,z):
            return -3.1*q*q+1.7*sin(x*.064-dist*.093)*clamp(y/61)
        s.ribbon(0,path,113,5.5,'chestnut',[-1,-.81,0,.81,1] if lod else lin(-1,1,8),
                 taper=clipped(11)(113),ink=bound(None,11,2.1),bend=rumple,density=1.09)
        s.start('Pocket latch '+str(k),place)
        path = [(74,46),(75,21),(71,-4),(67,-39),(67,-58)] if lod else [
            (74,49),(75,35),(75,23),(73,19),(72,14),(74,8),(74,0),(70,-10),
            (66,-16),(66,-34),(67,-49),(66,-60)]
        s.ribbon(0,path,22,4,'harness',2 if lod else 4,taper=end,
                 ink=trim(22,tip=.72,edge=2.14),density=1.28)
        s.start('Pocket clasp '+str(k),place)
        s.buckle(0,76,3,33,36,4.4)
