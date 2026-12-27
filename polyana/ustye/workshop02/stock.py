"""Stock with explicit seams. X across, +Z up, -Y outside, in millimetres."""
from math import sin,cos,tau,pi,radians,copysign
from base02 import require
from forms import Shield,section,revolve
from equipment.primitives import loft,spin,shift,coords,circle,rect,prism,mm

PARTS={
 'watch-left@1':('E11','ShieldHook','axis and thumb flat'),
 'bent-rim@1':('frame','contour','two edge hoops'),
 'willow@1':('woven','chord','alternating warp and weft'),
 'rose@1':('overlay','centre','lobed leather and beaten iron'),
 'keel@1':('overlay','centre','kite and shield spine'),
 'lash@1':('lacing','rim','radial bindings'),
 'omut@1':('round','centre','rolled binding / dish / grip plate')
}
def outline(r,n,inset=0):
    width=r['width']/2-inset
    height=r['height']/2-inset
    # Half of a measured frontal silhouette, top to bottom. Keep the two long rails near parallel.
    from math import comb
    if r['outline']=='broad':
        w,h=340,510
        arcs=[(12,[(0,510),(263,510),(340,362),(340,0)]),
              (12,[(340,0),(340,-362),(263,-510),(0,-510)])]
    elif r['outline']=='taper':
        w,h=325,540
        arcs=[(10,[(0,540),(224,540),(325,457),(325,273)]),
              (2,[(325,273),(317,38)]),
              (8,[(317,38),(311,-185),(223,-392),(74,-518)]),
              (4,[(74,-518),(37,-540),(0,-540)])]
    else: raise ValueError('unknown outline')
    half=[]
    for count,p in arcs:
        count=count*n//48
        for j in range(count):
            u=j/count
            m=len(p)-1
            half.append(tuple(sum(comb(m,k)*(1-u)**(m-k)*u**k*a for k,a in enumerate(v)) for v in zip(*p)))
    half.append((0,-h))
    seq=[(-x,y) for x,y in half]+half[-2:0:-1]
    pts=[(round(width*x/w,4),round(height*y/h,4)) for x,y in seq]
    # Remove collinear samples on the taper without modifying the curve elsewhere.
    def turn(p):
        (a,b),(c,d),(x,y)=p
        return (c-a)*(y-b)-(d-b)*(x-a)
    while True:
        j=next((k for k in range(len(pts)) if turn([pts[k-2],pts[k-1],pts[k]])<=.01),None)
        if j is None:break
        del pts[j-1]
    require(len(pts)>=n-4,'lost too many stations')
    for i,(x,y) in enumerate(pts):
        a,b=pts[i-2];c,d=pts[i-1]
        require((c-a)*(y-b)>(d-b)*(x-a),'non-convex basket')
    return pts

def line(points):
    return '['+','.join(coords(*v) for v in points)+']'

def hoop(r,n,outer,inner,back,front):
    return 'extrude2d('+line(outline(r,n,outer))+','+mm(back)+','+mm(front)+',holes=['+line(outline(r,n,inner)[::-1])+'])'+spin(x=90)

class Basket(Shield):
    def __init__(self,r,low=False):
        super().__init__({**r,'code':'E35'},low)
        self.r=r
        self.code=r['code']

    def field(self):
        r=self.r
        n=24 if self.low else 48
        lip=r['lip']
        self.put('Oak_core',loft([(103,outline(r,n,lip-5)),(115,outline(r,n,lip-5))])+spin(x=90))
        self.put('Hide_binding',hoop(r,n,0,lip,100,132))
        self.put('Linen_bead',hoop(r,n,lip-5,lip+2,130,135))
        if not self.low:
            self.put('Linen_beadOuter',hoop(r,n,2,6,131,134))
            self.put('Wrap_under',hoop(r,n,lip-8,lip-2,98,104))
            from wicker import strips
            # Rigid ends dive underneath the facing ring. A leather backing spans the interstices.
            rails=strips(outline(r,n,5),r['pitch'],r['rib'],r['lift'])
            for axis,i,stations in rails:
                label=('Char_weft' if axis==0 else 'Edge_warp')+str(100+i)
                center=i*r['pitch']
                rows=[]
                for u,v in stations:
                    # Slightly rounded edges. A centreline is flat over each full crossing.
                    cross=section(r['rib'],5.6,1.22)
                    rows.append((u,[(a+(center if axis else -center),b-120-v) for a,b in cross]))
                self.put(label,loft(rows)+('' if axis else spin(y=90)))
        else:
            # Relief and crossings are represented on the travelling surface in pigment02.
            self.put('Char_weave',loft([(114,outline(r,n,lip-4)),(123,outline(r,n,lip-4))])+spin(x=90))

    def bindings(self):
        r=self.r
        n=24
        out=outline(r,n,-1.7)
        inside=outline(r,n,r['lip']+4)
        for i in range(0,n,3):
            x,y=out[i]
            u,v=inside[i]
            dx,dy=out[(i+1)%n][0]-out[i-1][0],out[(i+1)%n][1]-out[i-1][1]
            norm=(dx*dx+dy*dy)**.5
            dx,dy=dx*11/norm,dy*11/norm
            p=[(x-dx,y-dy),(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy)]
            self.put('Wrap_loop'+str(i),prism(p,-116,40,0 if self.low else .12))
            if not self.low:
                self.stud('Brass_loop'+str(i),(x+u)/2,136,(y+v)/2,4.6)
                self.stud('Iron_tail'+str(i),(x+u)/2,96,(y+v)/2,4,True)

    def rose(self):
        R=self.r['brace']
        petals=[]
        for i in range(32):
            a=tau*i/32
            r=R*[.86,.995,1,.995][i%4]
            petals.append((cos(a)*r,sin(a)*r))
        self.put('Lacquer_flower',prism(petals,-129,14,.04 if not self.low else 0))
        n=16 if self.low else 32
        self.put('Brass_ferrule',revolve([(R*.63,133),(R*.66,139),(R*.55,143)],n))
        self.put('Iron_hub',revolve([(R*.54,140),(R*.51,151),(R*.34,166),(R*.13,171)],n))
        if not self.low:
            for i in range(8):
                t=(i+.5)*tau/8
                self.stud('Brass_rosette'+str(i),R*.8*cos(t),136,R*.8*sin(t),6.2)


    def keel(self):
        r=self.r
        R=r['brace']
        h=r['height']*.5
        p=[(-.36*R,-.76*h),(.36*R,-.76*h),(.57*R,-.37*h),(.88*R,.34*h),
           (.59*R,.68*h),(0,.80*h),(-.59*R,.68*h),(-.88*R,.34*h),(-.57*R,-.37*h)]
        self.put('Lacquer_leaf',prism(p,-129,15,.04 if not self.low else 0))
        for j,s in enumerate((-1,1)):
            self.bar('Hide_bridge'+str(j),r['width']*(.61 if s<0 else .78),10,25,0,129,h*s*.43,3)
            for sign in (-1,1):
                x=r['width']*(.26 if s<0 else .34)*sign
                self.stud('Brass_bridge'+str(3*j+sign+1),x,134,h*s*.43,6)
        levels=[(-.68*h,15,12),(-.46*h,30,19),(.12*h,R*.99,34),(.57*h,42,21),(.68*h,17,14)]
        self.put('Steel_crest',loft([(z,[(-w/2,-132),(-w/2,-140),(0,-140-depth),(w/2,-140),(w/2,-132)])
                                    for z,w,depth in levels]))
        self.put('Brass_spine',loft([(z,[(x,y-139.5-depth) for x,y in section(8,7,0 if self.low else 1.5)])
                                    for z,w,depth in levels]))
        if not self.low:
            for j in range(3):
                for sign in [-1,1]:
                    self.stud('Brass_heart'+str(j*3+sign+1),sign*R*(.38+j*.115),136,h*(-.48+j*.46),4.8)

    def program(self):
        r=self.r
        self.bow=lambda x:103
        require(r['stock']['field']=='willow@1' and r['stock']['laces']=='lash@1' and
                r['stock']['rim']=='bent-rim@1','unknown stock')
        self.field()
        self.bindings()
        {'rose@1':self.rose,'keel@1':self.keel}[r['stock']['heart']]()
        drop=-r['drop']*r['height']
        self.parts={name:f+shift(z=drop) for name,f in self.parts.items()}
        self.handle()
        return 'units("m")\n'+'\n'.join(k+' = '+f for k,f in self.parts.items())+'\n'
