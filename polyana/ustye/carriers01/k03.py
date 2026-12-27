"""Kolun. The striking end and short left brace have independent goals."""
from motion import *

class Creature(Family):
    def pole(self,side,u=0.):
        return V((-.84,-.63,-.88+1.42*u) if side=="R" else (1.,-.33,-.35))

    def origin(self,side):
        if side=="R":
            a=V((-.297,-.520,.395))
            c=V((-.922,-1.236,1.027))
            b=hinge(a,c,.655,.628,self.pole(side))
            d=c+Z*self.spec["head"]
            # The finger is the fused lower flange of a closed hammer.
            e=c+V((.15,.016,.105))
            f=e+V((.028,0.,.236))
        else:
            a=V((.283,-.517,.397))
            c=V((.482,-1.017,.257))
            b=hinge(a,c,.422,.343,self.pole(side))
            d=c+V((-.236,-.215,-.151))
            e=c+V((-.022,-.075,.062))
            f=c+V((-.229,-.207,-.038))
        return a,b,c,d,e,f

    def actions(self):
        self.clip("Cleave",72,[("wind",10),("high",22),("fall",26),("hit",33),("bounce",38),("recover",46),("rest",72)])
        self.clip("Bury",108,[("wind",10),("high",22),("fall",26),("hit",33),("buried",35),
                              ("pull",47),("fail",56),("free",71),("release",76),("recover",84),("rest",108)])

    def force(self,clip,i):
        if clip.endswith("Bury"):
            tug=wave(i,[(0,0),(39,0),(47,1),(56,0),(61,0),(70,1.22),(78,-.36),(90,0)])
            depth=wave(i,[(0,0),(33,0),(35,1),(71,1),(76,0)])
            press=wave(i,[(0,0),(26,0),(35,1),(55,.93),(71,.9),(79,0)])
            release=wave(i,[(0,0),(71,0),(80,1),(94,0)])
            land=wave(i,[(0,0),(26,0),(33,1),(71,1),(86,0)])
            brace=wave(i,[(0,0),(15,1),(77,1),(99,0)])
        else:
            tug=depth=0.
            press=wave(i,[(0,0),(26,0),(33,1),(39,.64),(48,.54),(64,0)])
            release=wave(i,[(0,0),(33,0),(39,.50),(47,.10),(60,.24),(70,0)])
            land=wave(i,[(0,0),(26,0),(33,1),(39,.84),(46,.92),(68,0)])
            brace=wave(i,[(0,0),(15,1),(45,1),(66,0)])
        high=wave(i,[(0,0),(8,-.25),(22,1),(26,1),(33,0)])
        return high,press,land,depth,tug,release,brace

    def attitude(self,clip,u):
        if self.walk(clip) or clip.endswith("Idle"):
            return super().attitude(clip,u)
        i=self.clips[clip]*u
        high,press,land,depth,tug,release,brace=self.force(clip,i)
        shift=V((.075*high-.032*press+.052*tug,
                  .036*high-.10*press+.094*tug+.048*release,
                  .036*high-.085*press+.072*tug+.039*release))
        q=world_axes(-3*high+6*press-6*tug-4*release,2.4*high-4.9*press+3.3*tug,3.8*high-4.*press+4.0*tug)
        return pose_at(self.home,self.home+shift,q),0.

    def tool(self,side,clip,u,body,swing):
        a,b,c,d,e,f=self.arms[side]
        if self.walk(clip) or clip.endswith("Idle"):
            s=-1 if side=="R" else 1
            q=body.to_quaternion()@world_axes(-2.2*swing,1.7*swing,2.4*s*swing)
            return body@c+V((.018*swing,.018*s*swing,-.012*s*swing)),q,Q(),self.pole(side)
        i=self.clips[clip]*u
        high,press,land,depth,tug,release,brace=self.force(clip,i)
        if side=="L":
            goal=V(self.spec["support"])-(d-c)
            return c.lerp(goal,brace),Q(),Q(X,-.118*brace),self.pole(side)
        hit=V(self.spec["hammer"])+Z*self.spec["head"]
        end=95 if clip.endswith("Bury") else 66
        if i<=33:
            fall=max(0,(i-26)/7)**2
            # Lift, hold weight over the right shoulder, accelerate through the arc.
            cc=c.lerp(V((-.805,-1.13,1.092)),high)
            cc=cc.lerp(hit,fall)
            cc.y-=.095*sin(pi*fall)
            angle=lerp(-8*high,180.,fall)
            roll=(1.-fall)*8*high
        elif clip.endswith("Bury") and i<=71:
            cc=hit-depth*Z*self.spec["depth"]
            angle=180.
            roll=0.
        else:
            if clip.endswith("Bury"):
                a=mix(i,71,79)
                retreat=mix(i,76,108)
                cc=hit.lerp(c,retreat)+Z*(.29*a*(1.-retreat)-depth*self.spec["depth"])
                cc.y-=.095*sin(pi*retreat)
                angle=180*(1.-retreat)-release*10.
                roll=-3*release
            else:
                retreat=mix(i,45,72)
                bounce=wave(i,[(33,0),(38,.216),(45,.08),(53,.117),(71,0)])
                cc=hit.lerp(c,retreat)+Z*bounce
                cc.y-=.12*sin(pi*retreat)
                angle=180*(1.-retreat)-28*release
                roll=0.
        return cc,world_axes(angle,roll,0),Q(),self.pole(side,land)

def tools(mesh,r):
    from sculpt import joint,segment,palette,tint,expo
    mat=r.spec["palette"]
    for s in "RL":
        a,b,c,d,e,f=r.arms[s]
        main=s=="R"
        u,v,w="arm."+s,"wrist."+s,"palm."+s
        joint(mesh,"base."+s,u,a,.136 if main else .110,mat)
        segment(mesh,u,u,a,b,.155 if main else .107,mat,7.3,True)
        joint(mesh,"elbow."+s,v,b,.143 if main else .102,mat,c-a)
        segment(mesh,v,v,b,c,.162 if main else .094,mat,3.,True)
        joint(mesh,"socket."+s,w,c,.157 if main else .102,mat,c-b)
        if main:
            def color(p,j,i):
                kind=["joint","claw","band","rock","rock","rock","rock","rock","dust","light","dust"][j]
                return tint(mat[kind],.96+.106*cos(1.7*i+.42*j)+.12*sin(.92*i))
            shape=[(.019,.150,.154),(.066,.207,.19),(.113,.24,.212),(.173,.252,.237),
                   (.242,.275,.246),(.294,.269,.242),(.371,.276,.218),(.445,.245,.21),
                   (.493,.206,.187),(.509,.181,.159)]
            rings=[]
            for j,(z,x,y) in enumerate(shape):
                row=[]
                for i in range(14):
                    theta=(i+.085*j)*tau/14
                    fract=1+.088*sin(i*3.13+j*.36)+.047*cos(i*1.65+j*.71)
                    dx=1.27*x*expo(cos(theta),.69)*fract-.047*(z/.51)
                    dy=1.19*y*expo(sin(theta),.76)*fract-.025*(z/.51)
                    dz=z+(.023*sin(theta*2.35+j*.21)+.012*sin(6*theta))*min(1,(.51-z)/.08)
                    row.append(c+V((dx,dy,dz)))
                rings.append(row)
            mesh.loft("maul",w,color,c-.043*Z,rings,d)
            mesh.oval("heel","finger.R",palette(mat["band"]),c+V((.268,.038,.176)),
                      (.082,.145,.147),11,7,world_axes(-26,13,17),p=.645,smooth=False)
        else:
            def tooth(p,j,i):
                return tint(mat["claw" if j<4 else "dust"],.94+.14*sin(i*.88))
            mesh.tube("spur",w,tooth,c,d,[(.10,.084,.093),(.31,.09,.078,0,-.010),(.54,.075,.057,0,-.012),
                       (.74,.055,.036,0,-.006),(.90,.024,.014,0,-.001),(.984,.006,.002)],11,p=.78)
            mesh.tube("prong","finger.L",palette(mat["rock"]),e,f,[(.08,.063,.049),(.25,.061,.055,0,.022),
                       (.45,.049,.043,0,.032),(.71,.027,.026,0,.033),(.91,.009,.011,0,.015)],10,p=.8)
