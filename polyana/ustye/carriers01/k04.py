"""Stvornik. Broad paired shields, closure, hold and alternating world-foot pivot."""
from motion import *

class Creature(Family):
    def pole(self,side):
        return V((1. if side=="L" else -1.,-.24,-.62))

    def origin(self,side):
        s=-1 if side=="R" else 1
        a=V((s*.342,-.635,.51))
        c=V((s*self.spec["open_x"],self.spec["open_y"],.552))
        b=hinge(a,c,.562,.508,self.pole(side))
        locked=self.closed(side)
        q=Q(Z,math.radians(s*self.spec["open_angle"]))
        def opened(pt):
            return c+q@(V(pt)-locked)
        d=opened((s*self.spec["half_gap"],-1.719,.46))
        e=opened((s*.743,-1.319,.389))
        f=opened((s*.473,-1.471,.202))
        return a,b,c,d,e,f

    def closed(self,side):
        return V((.87 if side=="L" else -.87,-1.294,.456))

    def actions(self):
        self.clip("Close",48,[("intent",6),("move",12),("lock",32),("settled",41)])
        self.clip("Hold",66,[("guard",0),("rise",33)])
        self.clip("Open",45,[("release",5),("free",37)])
        self.strides=2*round(90/self.spec["increment"])
        self.swing=self.spec["swing_frames"]
        for side in "RL":
            self.clip("Turn"+side,self.strides*self.swing,[("start",0),("half",self.strides*self.swing//2),("done",self.strides*self.swing)])

    def phase_gate(self,clip,u):
        if clip.endswith("Close"):
            return mix(u*48,10,32)
        if clip.endswith("Open"):
            return 1.-mix(u*45,5,37)
        if "_Turn" in clip or clip.endswith("Hold"):
            return 1.
        return 0.

    def spin(self,clip,u):
        if "_Turn" not in clip:
            return 0.
        sign=1. if clip.endswith("L") else -1.
        # The root eases into constant rotation over the first half-swing.
        n=self.strides
        v=u*n
        acc=.5
        speed=1./(n-acc)
        if v<acc:value=speed*v*v/(2*acc)
        elif v>n-acc:value=1.-speed*(n-v)**2/(2*acc)
        else:value=speed*(v-.5*acc)
        return sign*value*pi*.5

    def path(self,clip,u):
        if "_Turn" in clip:
            return V((0,0,0)),self.spin(clip,u)
        return super().path(clip,u)

    def foot(self,k,clip,u):
        if "_Turn" not in clip:
            return super().foot(k,clip,u)
        d=self.legs[k][3]
        offset=int(self.bias[k]>.50)
        if clip.endswith("L"):
            offset=1-offset
        now=u*self.strides
        pair=min(self.strides//2-1,int((now+1.e-10)//2))
        t=min(1.,max(0.,now-2*pair-offset))
        delta=(1 if clip.endswith("L") else -1)*math.radians(self.spec["increment"])
        angle=(pair+smooth(t))*delta-self.spin(clip,u)
        loc=Q(Z,angle)@d+Z*(.119*sin(pi*t)**2)
        return loc-d,not(1.e-7<t<1-1.e-7)

    def attitude(self,clip,u):
        if self.walk(clip) or clip.endswith("Idle"):
            return super().attitude(clip,u)
        g=self.phase_gate(clip,u)
        lift=sin(pi*g)
        x=0.
        breath=0.
        if "_Turn" in clip:
            t=u*self.strides
            breath=sin(t*pi*2.)*.62
            x=.018*sin(t*pi)
        elif clip.endswith("Hold"):
            breath=sin(u*tau)
        compress=0.
        if clip.endswith("Close"):
            compress=wave(48*u,[(0,0),(31,0),(35,1),(43,-.12),(48,0)])
        q=world_axes(2.8*g-1.8*lift+1.6*compress,26*x,0.)
        delta=V((x,-.045*g-.017*compress,-.061*g+.025*lift+.008*breath-.028*compress))
        return pose_at(self.home,self.home+delta,q),0.

    def tool(self,side,clip,u,body,swing):
        a,b,c,d,e,f=self.arms[side]
        s=1 if side=="L" else -1
        if self.walk(clip) or clip.endswith("Idle"):
            goal=body@c+V((.018*swing,0.,s*.018*swing))
            return goal,body.to_quaternion()@world_axes(0.,1.4*swing,s*1.65*swing),Q(),self.pole(side)
        g=self.phase_gate(clip,u)
        q=Q(Z,-s*g*math.radians(self.spec["open_angle"]))
        high=sin(g*pi)
        goal=c.lerp(self.closed(side),g)+V((0.,-.017*high,.072*high))
        return goal,q,Q(),self.pole(side)

    def chains(self):
        pairs=[("Idle","Idle")]
        for side in "RL":
            move,stop="Step"+side,"Brake"+side
            pairs.extend([(move,move),(move,stop),(stop,"Idle"),(stop,"Close")])
        pairs.extend([("Idle","Close"),("Open","Idle"),("Open","Close")])
        for a in ("Close","Hold","TurnR","TurnL"):
            for b in ("Hold","TurnR","TurnL","Open"):
                pairs.append((a,b))
        return [[self.id+"_"+s for s in pair] for pair in pairs]

def mantle(mesh,r):
    from sculpt import expo,tint
    mat=r.spec["palette"]
    w,l=r.spec["shell"]
    h=r.h
    rows=[]
    for j,(scale,level) in enumerate([(.77,.455),(.909,.549),(.98,.584),(1.,.634),(.972,.671),
                                       (.853,.768),(.665,.848),(.530,.890),(.361,.932),(.181,.978)]):
        row=[]
        for i in range(46):
            a=tau*i/46
            rough=1.+.021*sin(7.*a+.012*j)+.018*cos(11*a+.122*j)-.009*sin(18*a-.2*j)
            x=expo(cos(a),.84)*rough
            y=expo(sin(a),.85)*rough
            z=level+.023*sin(a*3+1.94)+.012*sin(a*8-.06*j)+.008*cos(11*a+.44*j)
            z+=.018*x-.015*abs(y)+.01*sin(i*1.1-.43*j)
            if j in (2,3,4):
                z-=.028*max(0.,-y)
            if j>=6:
                z=lerp(z,.99,.6*(j-6)/3)
            row.append(V((w*scale*x,l*scale*y,h*min(.991,z))))
        rows.append(row)
    def shade(p,j,i):
        k=["joint","inner","band","rock","dust","rock","rock","rock","rock","rock","rock"][j]
        return tint(mat[k],.95+.13*sin(i*.783+.17*j)+.12*sin(14*p.y-9*p.x))
    mesh.loft("plate.main","body",shade,(0,0,.4*h),rows,(.044*l,.077*l,h))

def tools(mesh,r):
    from sculpt import joint,segment,palette,tint,expo
    mat=r.spec["palette"]
    for s,side in [(-1,"R"),(1,"L")]:
        a,b,c,d,e,f=r.arms[side]
        u,v,w="arm."+side,"wrist."+side,"palm."+side
        joint(mesh,"base."+side,u,a,.135,mat)
        segment(mesh,u,u,a,b,.155,mat,7.3,True)
        joint(mesh,"elbow."+side,v,b,.143,mat,c-a)
        segment(mesh,v,v,b,c,.161,mat,2.1,True)
        joint(mesh,"socket."+side,w,c,.157,mat,c-b)
        hinge=r.closed(side)
        q=Q(Z,math.radians(s*r.spec["open_angle"]))
        def opened(pt):
            return c+q@(V(pt)-hinge)
        # Closed coordinate system. Both inner faces lie in different X half spaces.
        edge=r.spec["half_gap"]
        base=[(edge,-1.827),(.086,-1.864),(.260,-1.854),(.454,-1.805),
              (.677,-1.751),(.841,-1.689),(.996,-1.544),(1.032,-1.413),(.991,-1.306),
              (.814,-1.227),(.634,-1.276),(.471,-1.324),(.268,-1.379),(.093,-1.447),
              (edge+.015,-1.526),(edge,-1.646),(edge,-1.718)]
        rows=[]
        for j,(scale,level) in enumerate([(.814,.052),(.902,.103),(.972,.183),(1.,.395),(.99,.614),
                                         (.94,.779),(.903,.832),(.775,.882),(.48,.921)]):
            row=[]
            for i,(x,y) in enumerate(base):
                # Chisel the facets in depth. Keep the inner contact rim unbroken.
                hx=.503
                hy=-1.574
                p=lerp(hx,x,scale)
                depth=lerp(hy,y,scale)
                if i in (0,14,15,16):
                    p=x+(.13*(1-scale) if j not in (2,3,4) else 0.)
                else:
                    p+=.011*sin(4*i+j*.88+s)
                depth+=.017*cos(i*4.3+.66*j+1.07*s)
                if 1<=i<=6:
                    depth+=.021*cos(i*2.7+j*.41+s)
                    p+=.021*sin(j*1.91+i+s)
                z=level+min(.016,level*.12)*sin(.87*i+.34*j+s*.6)
                z+=.022*cos(i*.61)*min(level/.19,1.)
                z+=.018*sin(i*1.14+s)*min(level/.19,1.)
                if i==16 and j==3:
                    p,depth,z=edge,-1.719,.46
                row.append(opened((s*p,depth,z)))
            if s<0:row.reverse()
            rows.append(row)
        def shade(p,j,i):
            key=["band","shield","shield","shield","shield","shield","edge","edge","edge","edge"][j]
            return tint(mat[key],.91+.109*sin(i*1.7+j*.52)+.114*cos(p.z*17+i*1.32))
        mesh.loft("door."+side,w,shade,opened((s*.49,-1.602,.036)),rows,opened((s*.41,-1.58,.943)))
        # Retained internal joint at the hinge carries a darker backing plate.
        mesh.oval("heel."+side,"finger."+side,palette(mat["claw"]),opened((s*.428,-1.346,.313)),
                  (.161,.084,.162),12,8,q@world_axes(0.,-s*14.,s*18.),p=.74,smooth=False)
