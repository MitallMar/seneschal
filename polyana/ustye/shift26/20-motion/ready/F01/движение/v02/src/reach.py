from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from crab import *
from mathutils.geometry import intersect_line_line, intersect_point_line

def dist(a,b,c,d):
    vals=[]
    for p,u,v in [(a,c,d),(b,c,d),(c,a,b),(d,a,b)]:
        q,t=intersect_point_line(p,u,v)
        vals.append((p-u.lerp(v,min(1,max(0,t)))).length)
    closest=intersect_line_line(a,b,c,d)
    if closest:
        p,q=closest
        if 0<=intersect_point_line(p,a,b)[1]<=1 and 0<=intersect_point_line(q,c,d)[1]<=1:
            vals.append((p-q).length)
    return min(vals)
def check():
    animal=Crab('F01')
    for clip,count in animal.clips.items():
        minima={}
        for i in range(count+1):
            t=i/count
            poses,_=animal.pose(clip,t)
            for s in ['R','L']:
                a,b,c,d,_,_=animal.legs[s+'1']
                a=poses['body']@a;b=poses['propus.'+s+'1']@b;c=poses['propus.'+s+'1']@c
                e,f,g,h,*_=animal.arms[s]
                f=poses['arm.'+s]@f;g=poses['wrist.'+s]@g;h=poses['palm.'+s]@h
                for l,x,y in [('upper',a,b),('lower',b,c),('toe',c,poses['tip.'+s+'1']@d)]:
                    for part,u,v in [('elbow',f,g),('claw',g,h)]:
                        k=s+l+part
                        minima[k]=min(minima.get(k,(999,)),(dist(x,y,u,v),i+1))
        print(clip,' '.join(k+'='+'%.3f@%d'%v for k,v in minima.items()))
check()
