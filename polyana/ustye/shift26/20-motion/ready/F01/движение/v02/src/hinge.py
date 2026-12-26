from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from crab import *
def verify(animal):
    for clip,count in animal.clips.items():
        worst={'ground':1,'contacts':8,'joint_gap':0,'skate':0,'claw_y':-1}
        prev={}
        for i in range(count*4*(1 if clip.endswith('Brake') else 3)+1):
            t=i/(count*4) if clip.endswith('Brake') else (i%(count*4))/(count*4)
            x=animal.translation(clip,i/(count*4)).x
            poses,stance=animal.pose(clip,t)
            worst['contacts']=min(worst['contacts'],len(stance))
            now={}
            for k,(a,b,c,d,pole,phase) in animal.legs.items():
                m,n,o=(poses[part+'.'+k] for part in ('merus','propus','tip'))
                worst['joint_gap']=max(worst['joint_gap'],(m@b-n@b).length,(n@c-o@c).length)
                foot=o@d
                worst['ground']=min(worst['ground'],foot.z)
                if k in stance:
                    now[k]=foot+V((x,0,0))
                    if k in prev:worst['skate']=max(worst['skate'],(now[k]-prev[k]).length)
            prev=now
            a,b,c,d,e,f=animal.arms['R']
            worst['claw_y']=max(worst['claw_y'],(poses['palm.R']@d).y)
        print(clip,worst,flush=True)
        assert worst['contacts']>=4 and worst['joint_gap']<2e-6 and worst['skate']<2e-6 and worst['ground']>=0
if __name__=='__main__':verify(Crab('F01'))
