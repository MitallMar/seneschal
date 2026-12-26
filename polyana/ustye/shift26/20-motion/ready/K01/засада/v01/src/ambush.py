"""Additional clip for F01 v02. Geometry, rest bones, materials and UV remain in the original file."""
from crab import *
class Ambush(Crab):
    def __init__(self):
        super().__init__('F01')
        self.clips={'K01_Ambush':57}
    def pose(self,clip,t):
        fr=57*t
        if fr>=21-1e-5:
            if fr<=33:
                q=.40
            elif fr<=42:q=.40+(fr-33)/9*.255
            elif fr<=45:q=.655+(fr-42)/3*.075
            else:q=.73+(fr-45)/12*.27
            return super().pose('F01_Sweep',q)
        s=smooth((fr-9)/12)
        body=xf((0,0,-.082+.095*s))
        poses={'root':M.Identity(4),'body':body}
        stance=[]
        for k,(a,b,c,d,pole,phase) in self.legs.items():
            sign=-1 if k.startswith('R') else 1
            j=int(k[1])-1
            p=min(1,max(0,(fr-9-12*phase)/6))
            amount=smooth(p)
            h=.043*sin(pi*p)**2
            start=V((sign*[.50,.556,.543,.472][j],[-.236,-.083,.095,.266][j],0))
            hidden=V((sign,[-.14,-.05,.05,.22][j],.765)).normalized()
            toe=start.lerp(d,amount)+V((0,0,h))
            shaft=hidden.lerp((c-d).normalized(),amount).normalized()
            dc=toe+shaft*(c-d).length
            da=body@a
            db=hinge(da,dc,(a-b).length,(c-b).length,pole)
            poses['merus.'+k]=point(a,b,da,db)
            poses['propus.'+k]=point(b,c,db,dc)
            poses['tip.'+k]=point(d,c,toe,dc)
            if h<1e-6:stance.append(k)
        for side,(a,b,c,d,e,f) in self.arms.items():
            right=side=='R'
            sign=1 if right else -1
            a1=(.16*s if right else 0)+sign*.058*(1-s)
            s2=smooth((fr-9)/11)
            pitch=(-.245*s2 if right else 0)-(.315 if right else .045)*(1-s2)
            yaw=(-.94*s2 if right else 0)+sign*(.36 if right else .43)*(1-s2)
            wrist_angle=(-.12*s2 if right else 0)+sign*.38*(1-s2)
            arm=body @ around(a,Q((0,0,1),a1))
            wrist=arm @ around(b,Q((0,0,1),yaw)@Q((1,0,0),pitch))
            palm=wrist @ around(c,Q((0,0,1),wrist_angle))
            if right:palm=palm@around(c,Q((d-c).normalized(),.49*(1-s2)))
            close=(f-e).cross(V((0,0,-1))).normalized()
            finger=palm @ around(e,Q((1,0,0),-(.27 if right else .12)*s) @ Q(close,(.235 if right else .105)*(1-s2)))
            poses.update({'arm.'+side:arm,'wrist.'+side:wrist,'palm.'+side:palm,'finger.'+side:finger})
        return poses,stance
