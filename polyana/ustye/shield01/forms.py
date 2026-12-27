"""Omut / Deep descent / Narrows. Millimetres in authoring space, +Z up, -Y outside."""
from math import cos, sin, tau, pi
from bridge import FAMILY, require
from equipment.primitives import circle, coords, loft, rect, shift, spin, box
from equipment.common import numeric

MATERIALS = ('Steel','Edge','Iron','Brass','Oak','Hide','Wrap','Bone','Lacquer','Char','Linen')

CANT={'E35':0,'E12':27,'E36':36}

def recipe(code, values=None):
    spec = FAMILY[code]
    settings = {**spec['base'], **(values or {})}
    require(settings.keys() == spec['limits'].keys(), 'unknown parameter for '+code)
    for k, v in settings.items():
        numeric(v, k, *spec['limits'][k])
    angle=CANT[code]*pi/180
    lug=[round(-97*sin(angle),4),0,round(97*cos(angle),4)]
    return dict(code=code, cant=CANT[code], slug=spec['slug'], title=spec['title'], **settings,
                limits=spec['limits'], method='Sculta 0.5.1 / Shield01.1',
                axes='mm X across, +Z board, -Y front. Grip tilted by -cant around Y. GLB m +Y up, +Z front. Seat Rx=0, Ry=cant in Blender or Rz=-cant in GLB.',
                anchors_mm={'grip':[0,0,0],'upper_lug':lug,'lower_lug':[-v for v in lug]})

def interpolate(line, x):
    if x <= line[0][0]:
        return line[0][1]
    for (a,b), (c,d) in zip(line,line[1:]):
        if x <= c:
            return b+(d-b)*(x-a)/(c-a)
    return line[-1][1]

def revolve(profile, n, ring=False):
    a = profile+[profile[0]] if ring else profile
    return 'revolve(['+','.join(coords(*v) for v in a)+f'],segs={n})'+spin(x=90)

def section(w,h,r):
    return rect(w,h,r) if r else [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]

class Shield:
    def __init__(self, r, low=False):
        self.r = r
        self.low = low
        self.parts = {}
        self.coarse = 8 if low else 16
        self.code = r['code']
        self.base = dict(E35=103,E12=108,E36=112)[self.code]

    def put(self, name, formula):
        require(name.split('_')[0] in MATERIALS and name not in self.parts, name)
        self.parts[name] = formula+' | flat()'

    def stud(self,name,x,d,z,r=6,back=False):
        sections = [(-3.2,r),(3.8,r*.8)] if self.low else [(-4,r),(1.6,r),(3.7,r*.78),(4.5,r*.41)]
        form = loft([(h,circle(k,k,6 if self.low else 9)) for h,k in sections])
        self.put(name,form+spin(x=-90 if back else 90)+shift(x,-d,z))

    def bar(self,name,w,t,h,x,d,z,chamfer=1.5):
        self.put(name,box((w,t,h),(x,-d,z),0 if self.low else chamfer))

    def handle(self):
        # Shared axis and clear grip length of E11. Recheck the exported contacts on each figure.
        n = 12 if self.low else 20
        angle=self.r['cant']
        orient=spin(y=-angle) if angle else ''
        # Shallow thumb flat. The approach is tighter on the positive-X face than at full closure.
        grip=[(x-.30,y) for x,y in circle(16.37,15.02,n)]
        self.put('Wrap_palm',loft([(z,grip) for z in (-79,79)])+orient)
        for s,tag in [(-1,'base'),(1,'cap')]:
            x=-97*s*sin(angle*pi/180)
            z=97*s*cos(angle*pi/180)
            depth=self.bow(x)
            self.plank('Iron_seat_'+tag,[x-36,x,x+36],lambda u:z-21.5,lambda u:z+21.5,
                       lambda u:self.bow(u)+2,lambda u:self.bow(u)-6,2.4)
            # Forged hooks, with two shoulders tangent to the pin and a broad root against the board.
            rows = [(0,20,13,79),(2,21,15,84),(10,22,17,93),(21,24,16,97),
                    (depth-12,27,17,97),(depth-2,31,20,97)]
            if self.low:
                rows = [rows[i] for i in [0,2,3,5]]
            self.put('Iron_hook_'+tag,loft([(d,[(x,s*t+v) for x,v in section(w,h,0 if self.low else 2)])
                    for d,w,h,t in rows])+spin(x=90)+orient)
            if not self.low:
                self.put('Brass_stop_'+tag,loft([(s*76+t,circle(a,b,16)) for t,a,b in
                         [(-5,15.9,14.9),(-3,16.9,15.6),(3,16.9,15.6),(5,15.5,14.5)]])+orient)
                for i in [-1,1]:
                    self.stud('Brass_foot_'+tag+str(i+1),x+26*i,self.bow(x+26*i)-6,z,5,True)

    def sling(self,tag,span,zc,sag,raise_mm,width):
        # A hide band spans the back. Its thickness and arc are independent of the front rim.
        n=6 if self.low else 14
        rows=[]
        for i in range(n+1):
            t=2*i/n-1
            x=span*t
            z=zc-sag*(1-t*t)
            d=self.bow(x)+1.2-raise_mm*(1-t*t)**1.4
            rows.append((x,[(-z+u,-d+v) for u,v in section(width,5.4,0 if self.low else 1.15)]))
        self.put('Hide_sling'+tag,loft(rows)+spin(y=90))
        for i in [-1,1]:
            x=span*i
            idx=tag+str(i+1)
            d=self.bow(x)
            self.bar('Wrap_tab'+idx,26,8,width+12,x,d-1,zc,1.8)
            if not self.low:
                self.stud('Brass_sling'+idx,x,d-5,zc,6,True)

    def eddy(self):
        r=self.r
        R=r['diameter']/2
        B=r['boss']
        W=r['lip']
        n=24 if self.low else 56
        # Core, leather face, turned edge and a raised bead. Closed annular profiles leave a real opening.
        self.put('Oak_core',revolve([(R-7,103),(R-7,116)],n))
        self.put('Lacquer_drum',revolve([(R-10,115),(R-10,119),(R*.60,124),(B*.65,126)],n))
        lip=[(R-W,99),(R-3,99),(R,103),(R,119),(R-5,124),(R-W,124),(R-W-2,121)]
        self.put('Bone_binding',revolve(lip if not self.low else [lip[i] for i in (0,2,3,5)],n,True))
        if not self.low:
            self.put('Hide_welt',revolve([(R-W-8,117),(R-W-2,117),(R-W-1,121),
                                          (R-W-4,124),(R-W-7,123)],n,True))
        # Forged centre with a separate turned brass bezel and secondary dark reveal.
        self.put('Iron_flange',revolve([(B+18,121),(B+18,127),(B+14,131)],n))
        self.put('Brass_bezel',revolve([(B-3,128),(B+4,128),(B+4,135),(B-2,137)],n,True))
        dome=[(B,129),(B-3,138),(.85*B,143+.18*B),(.64*B,144+.38*B),
              (.37*B,145+.50*B),(.13*B,145+.55*B)]
        self.put('Steel_boss',revolve(dome if not self.low else [dome[i] for i in [0,2,3,5]],n))
        if not self.low:
            for i in range(10):
                a=tau*i/10
                self.stud('Brass_flange'+str(i),(B+11)*cos(a),131,(B+11)*sin(a),4.4)
            for i in range(8):
                a=tau*(i+.5)/8
                # Leather wraps cross the rim at the joins.
                cap=[(R-W-5,97),(R+2,97),(R+3,122),(R-3,126),(R-W-5,126)]
                arc=[(t,[(-u,-v) for u,v in cap]) for t in [-9,9]]
                self.put('Hide_bind'+str(i),loft(arc)+spin(y=90)+spin(y=360*(i+.5)/8))
                self.stud('Brass_bind'+str(i),(R-W*.5)*cos(a),126,(R-W*.5)*sin(a),4.8)
            for s in (-1,1):
                self.bar('Hide_cross'+str(s+1),228,8,24,0,102,s*98,2)
                for k in (-1,1):
                    self.stud('Iron_cross'+str(s+1)+str(k+1),k*101,98,s*98,5.3,True)

    def plank(self,name,xs,bottom,top,face,back,bev=2.2):
        """Loft in +X. Each section is in local (-Z, -depth) coordinates."""
        rows=[]
        for x in sorted(set(xs)):
            z1,z2=bottom(x),top(x)
            a,b=back(x),face(x)
            require(b>a and z2>z1, f'inverted station {name} {x} {z1} {z2}')
            c=0 if self.low else min(bev,(z2-z1)*.36,(b-a)*.36)
            sec=section(z2-z1,b-a,c)
            rows.append((x,[(u-(z2+z1)/2,v-(b+a)/2) for u,v in sec]))
        self.put(name,loft(rows)+spin(y=90))

    def curve(self, name, x0, x1, bottom, top, front, rear, bevel=2.2, mid=()):
        xs=sorted({x0,x1,*[x for x in self.stations+list(mid) if x0+.05<x<x1-.05]})
        self.plank(name,xs,bottom,top,lambda x:self.bow(x)+front,lambda x:self.bow(x)+rear,bevel)

    def rail(self,name,lo,hi,top,front,rear,thick,bevel=2.0):
        edge=self.top if top else self.bottom
        self.curve(name,lo,hi,lambda x:edge(x)-(thick if top else 0),
                   lambda x:edge(x)+(0 if top else thick),front,rear,bevel)

    def setup(self):
        r=self.r
        if self.code=='E35':
            self.bow=lambda x: self.base
            return
        w=self.w=r['width']/2
        h=self.h=r['height']
        # Leave room for the arch of Svod when the smaller fighter brings both hands together.
        self.a=round(257+.12*(h-754),3) if self.code=='E12' else round(.275*h,3)
        self.b=self.a-h
        if self.code=='E12':
            notch=r['notch']
            upper=[(0,self.a-notch),(.20,self.a-notch*.83),(.58,self.a-5),(.69,self.a),(.82,self.a-20),
                   (1,self.a-87)]
            lower=[(0,self.b),(.075,self.b+5),(.36,self.b+.095*h),(.64,self.b+.195*h),
                   (.82,self.b+.292*h),(1,self.b+.455*h)]
            self.bow=lambda x:self.base-r['bow']*(x/w)**2
        else:
            upper=[(0,self.a),(.36,self.a),(.53,self.a-39),(.84,self.a-39),(1,self.a-84)]
            lower=[(0,self.b+12),(.42,self.b),(.82,self.b),(1,self.b+56)]
            self.bow=lambda x:self.base-r['rise']*abs(x/w)
        self.top=lambda x:interpolate(upper,abs(x/w))
        self.bottom=lambda x:interpolate(lower,abs(x/w))
        self.stations=sorted({k*w*i for k,_ in upper+lower for i in [-1,1]})

    def deep(self):
        w,h=self.w,self.h
        t,b=self.top,self.bottom
        # Seven oak staves follow the cylindrical bow. Keep the two shoulders and their valley at both resolutions.
        for i in range(7):
            left=-w+6+(2*w-12)*i/7
            right=-w+6+(2*w-12)*(i+1)/7
            self.curve('Oak_leaf'+str(i),left+.7,right-.7,lambda x:b(x)+10,lambda x:t(x)-9,19,0,2.8)
        # A continuous layer of tarred hide between the faces closes the plank seams.
        self.curve('Wrap_interleaf',-w+13,w-13,lambda x:b(x)+20,lambda x:t(x)-20,12,6,0)
        self.rail('Steel_crown',-w,w,True,27,-4,36,3.8)
        self.rail('Steel_foot',-w,w,False,26,-4,37,3.8)
        for s in [-1,1]:
            tag=str(s+1)
            x0,x1=sorted([s*(w-22),s*w])
            self.curve('Steel_jamb'+tag,x0,x1,lambda x:b(x)+13,lambda x:t(x)-15,27.8,-5,3.6)
            # Corner caps bridge the joint from crown to side.
            xlo,xhi=sorted([s*w*.755,s*(w+2)])
            self.curve('Brass_cheek'+tag,xlo,xhi,
                lambda x:t(x)-40-max(0,abs(x/w)-.88)*342,lambda x:t(x)+2,31.5,-7,2.5)
            if not self.low:
                xlo,xhi=sorted([s*.09*w,s*.755*w])
                self.rail('Brass_piping'+tag,xlo,xhi,True,29,25,7,1.1)
                for j,u in enumerate([.81,.94]):
                    x=s*w*u
                    self.stud('Iron_bolt'+tag+str(j),x,self.bow(x)+31,t(x)-22,6.8)
                for j,u in enumerate([.24,.57,.79]):
                    x=s*w*u
                    self.stud('Brass_toe'+tag+str(j),x,self.bow(x)+26,b(x)+18,5.8)
                for j,z in enumerate([3,91,-78]):
                    x=s*(w-11)
                    self.stud('Brass_side'+tag+str(j),x,self.bow(x)+27,z,5.6)
        self.rail('Brass_toecap',-w*.19,w*.19,False,31,-6,38,2.2)
        # A thin raised ridge points at the foot. The central lozenge is a true stepped, faceted forging.
        self.plank('Steel_keel',[-16,0,16],lambda x:b(0)+26+abs(x)*1.5,lambda x:-81,
                   lambda x:self.base+34-abs(x)*.68,lambda x:self.base+17,1)
        for name,base,span,scale in [('Iron_pedestal',12,13,1.15),('Brass_collar',23,10,1.06),
                                      ('Edge_lozenge',30,63,1.0)]:
            p=[(-94,0),(0,-132),(94,0),(0,132)]
            if name.startswith('Edge'):
                levels=[(0,1),(8,.97),(span,.19)]
            else: levels=[(0,1),(span,.96)]
            self.put(name,loft([(self.base+base+y,[(u*q*scale,v*q*scale) for u,v in p])
                                for y,q in levels])+spin(x=90))
        if not self.low:
            for s in [-1,1]:
                x=107*s
                self.stud('Brass_diamond'+str(s+1),x,self.base+23,0,5.2)
        self.sling('Upper',w*.61,136,18,32,28)
        self.sling('Lower',w*.60,-162,41,38,31)

    def gate(self):
        w,h,t,b=self.w,self.h,self.top,self.bottom
        a=self.r['backbone']/2
        # Two bent leaves, five overlapping slats on either side of the centre seam.
        ys=[self.b+h*z for z in (.17,.355,.54,.725)]
        for s in [-1,1]:
            tag=str(s+1)
            x0,x1=sorted([s*4,s*(w-9)])
            self.curve('Oak_back'+tag,x0,x1,lambda x:b(x)+12,lambda x:t(x)-15,14,0)
            for i in range(5):
                xlo,xhi=sorted([s*(a*.57),s*(w-12)])
                self.curve('Lacquer_scale'+tag+str(i),xlo,xhi,
                           (lambda x:ys[i-1]+1.6) if i else (lambda x:b(x)+17),
                           (lambda x:ys[i]-1.6) if i<4 else (lambda x:t(x)-16),
                           23+(i%2)*1.1,13,3.5)
                if i and not self.low:
                    self.curve('Iron_lap'+tag+str(i),xlo,xhi,lambda x:ys[i-1]-3,
                               lambda x:ys[i-1]+3,24.6,13,1.1)
                if not self.low:
                    for j,u in enumerate((a+17,w-40)):
                        x=s*u
                        z=ys[i-1]+21 if i else self.b+88
                        self.stud('Brass_tack'+tag+str(i)+str(j),x,self.bow(x)+24,z,6.2)
            xlo,xhi=sorted([s*(w-25),s*w])
            self.curve('Iron_edge'+tag,xlo,xhi,lambda x:b(x)+18,lambda x:t(x)-15,30,-5,2.5)
            if not self.low:
                xlo,xhi=sorted([s*(w-22),s*(w-15)])
                self.curve('Edge_strip'+tag,xlo,xhi,lambda x:b(x)+52,lambda x:t(x)-36,32,28,1.5)
        self.rail('Iron_brow',-w,w,True,32,-6,46,3)
        self.rail('Iron_shoe',-w,w,False,33,-7,63,3)
        self.bar('Oak_centre',45,14,h-48,0,self.base+5,(self.a+self.b)*.5,2)
        # The spine flares into a riveted shoe and closes the two halves.
        rows=[(self.b+9,a*1.56,22),(self.b+63,a*1.56,30),(self.b+102,a,36),
              (-57,a,47),(0,a*1.32,54),(57,a,47),(self.a-87,a,36),
              (self.a-47,a*1.62,28),(self.a-3,a*1.62,23)]
        rows[0]=(self.b+14,*rows[0][1:])
        def crest(w,k):
            return [(x,-self.base-d) for x,d in
                    [(-w,9),(-w,26),(-w*.26,31+k),(w*.26,31+k),(w,26),(w,9)]]
        self.put('Steel_spine',loft([(z,crest(c,k)) for z,c,k in rows]))
        self.put('Brass_ridge',loft([(z,[(x,-self.base-31.6-k+y) for x,y in section(12,6,0 if self.low else 1.7)])
                                    for z,c,k in rows[1:-1]]))
        for j,z in enumerate((self.a-26,self.b+36)):
            for idx,s in enumerate((-1,1)):
                x=w*.265*s
                self.stud('Brass_spine'+str(j)+str(idx),x,self.bow(x)+34,z,8)
        # One band near the grip, one near the centre of mass for carrying.
        self.sling('Upper',w*.71,142,-6,26,28)
        self.sling('Lower',w*.68,-295,8,43,36)
        for j,z in enumerate([191,-157,-529]):
            self.curve('Hide_tie'+str(j),-.88*w,.88*w,lambda x:z-16,lambda x:z+16,4,-8,2)
            if not self.low:
                for s in [-1,1]:
                    x=s*.775*w
                    self.stud('Iron_tie'+str(j)+str(s+1),x,self.bow(x)-8,z,7,True)

    def program(self):
        self.setup()
        getattr(self,self.r['slug'])()
        self.handle()
        return 'units("m")\n'+'\n'.join(k+' = '+f for k,f in self.parts.items())+'\n'
