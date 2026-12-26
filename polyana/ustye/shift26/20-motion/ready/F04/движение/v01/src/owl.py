"""F04. Raptor wing kinematics. Rest pose perched, 3 structural bones per wing and 12+10 flight feathers."""
from surface import *
from crab import wave,around,xf,smooth,point,M
from math import atan2
P=V((0,0,.165)); C=V((0,-.023,.442))

def oriented(a,b,normal):
    u,v,d=coordinates(b-a,normal)
    return M.Translation(a)@M((u,v,d)).transposed().to_4x4()
def axis_frame(a,b,normal):
    w=(b-a).normalized()
    x=normal.cross(w).normalized()
    y=w.cross(x).normalized()
    return M.Translation(a)@M((x,y,w)).transposed().to_4x4()

class Owl:
    def __init__(self,id):
        self.id=id
        self.clips={id+'_Perch':48,id+'_Open':36,id+'_Launch':24}
        self.bones={'root':(V((0,0,0)),V((0,.058,0)),None),'body':(P,C,'root'),
                    'head':(C,V((0,-.07,.614)),'body'),'tail':(V((0,.088,.241)),V((0,.295,.098)),'body')}
        self.feet={};self.feathers={};self.states={}
        for s,side in [(-1,'R'),(1,'L')]:
            foot=V((s*.075,0,.031));thigh=V((s*.075,.023,.174))
            self.feet[side]=(foot,thigh)
            self.bones['leg.'+side]=(thigh,foot,'body')
            self.bones['foot.'+side]=(foot,foot-V((0,.06,0)),'leg.'+side)
            for i,(lateral,fore) in enumerate([(-1,True),(1,True),(-1,False),(1,False)]):
                v=V((.022*lateral,(-.082 if fore else .071)+.006*lateral,0))
                # Individual tip heights measured on G04, origin (0,-1.66,1.422). Leave a 0.20 mm safety margin.
                surface=([-.0059296,-.0046317,-.004906,-.0030231] if s<0 else [-.0035445,-.0022467,.0018509,.0020893])[i]
                toe=V((s*.075,0,surface+.00020))+v
                self.bones['talon.'+side+str(i+1)]=(foot,toe,'foot.'+side)
            closed=self.wing(s,0)
            for j,(a,b) in enumerate(zip(closed,closed[1:])):
                self.bones['wing'+str(j)+'.'+side]=(a,b,'body' if j==0 else 'wing'+str(j-1)+'.'+side)
            self.register_fan(s,side)
    def wing(self,s,f):
        # Measured lengths remain constant. Humerus rotates first, then forearm, then hand.
        v=V((s*.105,0,.415))
        result=[v]
        rows=[
           ((.046,.151,-.089),(.176,.042,0),0,.72,.082),
           ((.014,-.221,.084),(.204,-.123,0),.09,.89,.043),
           ((.004,.095,-.084),(.127,.013,0),.22,1.,.026)]
        for folded,spread,lo,hi,h in rows:
            a,b=V(folded),V(spread)
            g=smooth((f-lo)/(hi-lo))
            v=a.lerp(b,g)+V((.085*sin(pi*g),0,h*sin(pi*g)))
            v.x*=s
            result.append(result[-1]+v.normalized()*b.length)
        return result
    def register_fan(self,s,side):
        # Millimetre coordinates for the dorsal drawing, from the shoulder.
        px=[470,532,595,660,718,773,808,819,799,760]
        py=[265,259,248,227,195,152,91,36,-27,-79]
        for j in range(22):
            p=j-12
            if p<0:
                x,y=68+21*j,12-6*j
                x2,y2=20+j*34,212+56*sin(.157*j)
                radius=.035
                a=V((s*(.134+.002*j),.089-.011*j,.309+.007*j))
                end=V((s*(.114+.003*j),.212-.008*j,.140-.003*j))
                label='secondary_'+str(j+1).zfill(2)+'.'+side
                parent='wing1.'+side
            else:
                x,y=311+15*p,-38-8*p
                x2,y2=px[p],py[p]
                radius=.04
                a=V((s*(.156+.0015*p),-.047-.0018*p,.397+.003*p))
                end=V((s*(.148+.0016*p),.115+.022*p,.121+.0007*p))
                label='primary_'+str(p+1).zfill(2)+'.'+side
                parent='wing2.'+side
            oa=V((s*(.105+x*.001),y*.001,.418+j*.00092))
            ob=V((s*(.105+x2*.001),y2*.001,.394+j*.00092))
            # The tips converge in the folded wing. Shafts keep their lengths.
            b=a+(end-a).normalized()*(ob-oa).length
            self.bones[label]=(a,b,parent)
            self.feathers[label]=(s,j,a,b,oa,ob,radius)
    def fan_frame(self,f,name):
        s,j,a,b,oa,ob,radius=self.feathers[name]
        g=smooth((f-(.02+.18*j/22))/(.86+.10*j/22-.02-.18*j/22))
        base=a.lerp(oa,g)+V((s*.103*sin(pi*g),-.013*sin(pi*g),.074*sin(pi*g)))
        q=smooth((f-(.08+.17*j/22))/(.9-.17*j/22))
        shaft=(b-a).lerp(ob-oa,q)
        shaft+=V((s*.143*sin(pi*q),.026*sin(pi*q),.036*sin(pi*q)))
        tangent=shaft.normalized()*(b-a).length
        normal=V((s*cos(pi*q/2),0,sin(pi*q/2)))
        return axis_frame(base,base+tangent,normal)
    def markers(self,local):
        return {name:dict(local=local(name,b),bind_blender=list(b)) for name,(a,b,p) in self.bones.items() if name.startswith('talon.')}
    def translation(self,clip,t):
        if not clip.endswith('Launch'):return V((0,0,0))
        q=max(0,(t-.25)/.75)
        return V((0,-1.45*q*q,-.36*q*q))
    def pose(self,clip,t):
        perch=clip.endswith('Perch');take=clip.endswith('Launch')
        opening=1 if take else 0 if perch else t
        bow=wave(t,[(0,0),(.16,.18),(.39,.66),(.75,1.08),(1,1.13)]) if take else 0
        thrust=smooth((t-.25)/.36) if take else 0
        lift=wave(t,[(0,0),(.18,-.034),(.36,.055),(.57,.091),(1,.075)]) if take else 0
        settle=.004*sin(t*tau) if perch else 0
        body=xf((0,-.096*thrust,lift+settle))@around(P,Q(X,bow))
        gaze=wave(t,[(0,0),(.19,.62),(.36,.62),(.66,-.32),(.84,-.32),(1,0)]) if perch else 0
        head=xf((0,-.055*thrust,.016*thrust))@body@around(C,Q(Z,gaze)@Q(X,-.82*bow+.036*sin(t*tau*2) if perch else -.82*bow))
        tail=body@around(self.bones['tail'][0],Q(X,.19*thrust+.045*sin(t*tau) if perch else .19*thrust))
        pose={'root':M.Identity(4),'body':body,'head':head,'tail':tail}
        stance=[]
        for s,side in [(-1,'R'),(1,'L')]:
            foot,thigh=self.feet[side]
            fd=V((s*.006*thrust,.102*thrust,.166*thrust))
            ft=xf(fd)@around(foot,Q(X,.82*thrust))
            legbase=ft@foot+((body@thigh)-(ft@foot)).normalized()*(thigh-foot).length
            pose['leg.'+side]=point(thigh,foot,legbase,ft@foot)
            pose['foot.'+side]=ft
            for i in range(4):
                k=side+str(i+1)
                pose['talon.'+k]=ft@around(foot,Q(X,(.42 if i<2 else -.42)*thrust))
                if thrust<1e-5:stance.append(k)
            bank=wave(t,[(0,0),(.18,.16),(.38,-.16),(.6,-.26),(.86,.06),(1,.08)]) if take else 0
            origin=self.bones['wing0.'+side][0]
            carrier=body@around(origin,Q(X,-bow*.93)@Q(Y,-s*bank)@Q(Z,s*.26*thrust))
            p=self.wing(s,opening)
            for j in range(3):
                k='wing'+str(j)+'.'+side
                a,b,parent=self.bones[k]
                pose[k]=carrier @ point(a,b,p[j],p[j+1])
            for name,(sign,j,a,b,oa,ob,radius) in self.feathers.items():
                if s!=sign:continue
                pose[name]=carrier @ self.fan_frame(opening,name) @ self.fan_frame(0,name).inverted()
        return pose,stance


def sculpt(mesh,animal):
    oval,tube=mesh.oval,mesh.tube
    dark='37241f';bronze='835138';russet='af6434';sand='d5b883'
    gold='d98a27';cream='f2d9a8';umber='583429';coal='221b19'
    def speck(c,l=.14):
        return lambda p,j,i:tint(c,1+l*(sin(180*p.x-77*p.y+125*p.z)+.6*cos(311*p.y+258*p.z-91*p.x)))
    def dapple(base,amount=.2):
        def tinting(p,j,i):
            strands=.52*sin(165*p.x+81*p.y-143*p.z)+.48*cos(211*p.y+112*p.z)+.7*cos(311*p.x+81*p.y+136*p.z)
            return tint(base,max(.25,1+strands*amount))
        return tinting
    def bodycolor(p,j,i):
        n=smooth((p.y+.069)/.15)
        return dapple(blend("dfbc88",bronze,n),.26)(p,j,i)
    oval('breast','body',bodycolor,(0,.012,.305),(.148,.151,.184),24,17,Q(X,.11),.91)
    oval('ruff','body',speck(sand),(0,-.013,.435),(.141,.122,.056),18,8,p=.83)
    oval('crown','head',dapple('643c2b',.5),(0,-.032,.551),(.157,.136,.128),32,21,p=.94)
    # Large distinctive brow and paired facial discs.
    for s,side in [(-1,'R'),(1,'L')]:
        rot=Q(Z,s*.26)@Q(Y,-s*.43)
        eye=V((s*.057,-.163,.554))
        oval('facial_ring.'+side,'head',speck(dark),(s*.058,-.134,.526),(.083,.039,.095),16,10,rot)
        oval('disc.'+side,'head',dapple('e4c698',.25),(s*.059,-.145,.528),(.077,.037,.088),18,12,rot)
        oval('eye_cup.'+side,'head',speck(umber),eye,(.039,.028,.038),14,9,rot)
        oval('iris.'+side,'head',gold,eye+V((s*.002,-.021,0)),(.024,.014,.023),14,8,rot)
        oval('pupil.'+side,'head','150f0e',eye+V((s*.001,-.03,.001)),(.015,.01,.016),12,8)
        oval('catchlight.'+side,'head','fff8dd',eye+V((s*.001-.007,-.039,.009)),(.0035,.002,.0035),8,4)
        tube('brow.'+side,'head',speck(coal),(-s*.004,-.188,.545),(s*.153,-.088,.61),
             [(.06,.018,.018),(.25,.031,.024,0,.014),(.51,.037,.029,0,.012),(.76,.032,.021,0,.007),(.92,.018,.014)],10,p=.71,smooth=True)
        tube('brow_rim.'+side,'head',speck(cream),(-s*.004,-.186,.574),(s*.15,-.095,.61),
             [(.14,.013,.012,0,.009),(.33,.023,.014,0,.025),(.54,.035,.015,0,.032),(.8,.03,.011,0,.022),(.95,.017,.007)],9,p=.78,smooth=True)
        for i in range(2):
            x=s*(.038+.037*i)
            tube('streak.'+side+str(i),'body',speck(umber if i==0 else russet),
                (x,-.112+.018*i,.416),(x*.84,-.141+.018*i,.315+.028*i),
                [(.19,.012,.013),(.45,.009,.011),(.72,.007,.01)],7)
        for i in range(5):
            x=s*(.017+.023*i)
            y=-.128+.0017*i*i
            tube('breast_plume.'+side+str(i),'body',speck(sand,.14),(x,y,.325-.019*(i%2)),
                (x*.91,y+.006,.244-.014*(i%2)),[(.2,.015,.009),(.49,.019,.01),(.72,.014,.011)],6,smooth=True)
    tube('beak','head',speck('302923'),(0,-.156,.552),(0,-.198,.476),[
        (.17,.021,.022,0,.012),(.38,.022,.021,0,.022),(.67,.015,.015,0,.017),(.83,.009,.009,0,.01)],10,up=-Y,p=.85,smooth=True)
    # Staggered mantle flecks on the crown.
    for j in range(26):
        t=tau*j/26
        phi=.33+.24*(j%3)
        normal=V((cos(t)*cos(phi),sin(t)*cos(phi),sin(phi)))
        mid=V((.157*normal.x,-.032+.136*normal.y,.551+.128*normal.z))
        direction=V((cos(t)*sin(phi),sin(t)*sin(phi),-cos(phi)))
        tube('mottle.'+str(j),'head',speck('985c37' if j%3 else '472b21'),mid-direction*.024,mid+direction*.039,
             [(.21,.006,.003),(.5,.014,.006),(.76,.008,.004)],5,up=normal,smooth=True)
    # Tail vanes and breast shadow marks.
    for j in range(7):
        dx=(j-3)*.018
        tube('tail.'+str(j),'tail',lambda p,j,i:speck([umber,dark,bronze,dark,sand,dark,sand,umber][j])(p,j,i),
             (dx*.51,.054,.21),(dx,.301-.004*abs(j-3),.084+.008*abs(j-3)),
             [(.14,.013,.009),(.32,.021,.009),(.53,.02,.008),(.65,.02,.008),(.75,.018,.007),(.85,.017,.006),(.96,.014,.005)],7,p=.77,smooth=True)
    for side,(foot,thigh) in animal.feet.items():
        leg='leg.'+side
        def shin(p):
            k=smooth((p.z-.078)/.116)
            return {'body':k,leg:1-k}
        tube(leg,shin,speck(sand),thigh+Z*.044,foot-Z*.003,[(.12,.032,.035),(.34,.04,.044),(.62,.031,.033),(.84,.018,.018),(.97,.014,.018)],10,smooth=True)
        oval('pad.'+side,'foot.'+side,speck('b78957'),foot,(.022,.028,.016),10,6)
        for i in range(4):
            k='talon.'+side+str(i+1)
            a,b,_=animal.bones[k]
            sign=-1 if i<2 else 1
            base=b+V((0,-sign*.011,.024))
            tube('toe.'+side+str(i+1),k,speck('b98b56'),a,base+V((0,sign*.009,0)),[
                (.12,.013,.013),(.34,.011,.01,0,-.002),(.57,.011,.01,0,.001),(.76,.011,.012,0,.005),(.93,.008,.01)],8,smooth=True)
            tube(k,k,speck(coal),base+Z*.008,b,[
                (.17,.008,.008,0,.001),(.38,.008,.007,0,.005),(.63,.006,.005,0,.006),(.83,.003,.003,0,.004)],7,up=Y*sign,smooth=True)
        for j in range(3):
            name='wing'+str(j)+'.'+side
            a,b,_=animal.bones[name]
            tube(name,name,speck(umber,.22),a-.055*(b-a),b+.055*(b-a),[
                (.12,.028,.029),(.31,.036,.036),(.66,.039,.037),(.89,.034,.032)],10,p=.87,smooth=True)
    # Flight feathers with an ochre second bar, pale ventral webs and dark rachides.
    for name,(s,j,a,b,oa,ob,radius) in animal.feathers.items():
        D=(b-a).normalized()
        up=V((s,0,0))
        v=up-D*D.dot(up);v.normalize()
        def fcolor(p,l,i):
            if i>=3:
                base=[sand,sand,cream,dark,sand,umber,sand,'b99c76','aa8561'][l]
            else:
                base=[umber,bronze,bronze,cream,dark,russet,dark,'4b3029',umber][l]
            return speck(base,.23)(p,l,i)
        profile=[(.07,radius*.61,.004),(.22,radius*.87,.006),(.37,radius,.006),(.45,radius,.006),
                 (.59,radius*.98,.005),(.70,radius*.97,.005),(.89,radius*.86,.004),(.965,radius*.56,.0027)]
        tube(name,name,fcolor,a,b,profile,6,up=up,p=.72,smooth=True)
        # Greater coverts sit on the back of the corresponding vane.
        if j%2==0:
            start=a-(b-a).normalized()*(.094 if j<12 else .059)+v*.006
            end=a+(b-a)*.37+v*.008
            tube('covert.'+name,name,dapple('81462a' if j%4 else '643c2c',.48),start,end,
                 [(.1,.037,.014),(.38,.052,.022),(.67,.049,.018),(.90,.028,.008)],7,up=up,smooth=True)
