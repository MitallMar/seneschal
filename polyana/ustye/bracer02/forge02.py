"""Reassemble E18 from one recipe on the measured right/left envelope."""
from pathlib import Path
import math,sys,subprocess,json,time,argparse
from math import sin,cos,pi,radians,degrees
import numpy as np
from arm import parts,save,read,sha
from leather import Hide,loft,LEAVES,steps,SC
DEFAULT=dict(edge='shaped',recess=1.,extension=0.,scale=1.,ease=0.)
class Hound(Hide):
    def shell(self,k,z0,z1,axis,ratio,crest,swing):
        """Specify the visible aspect; each station solves for angular extent on the arm."""
        raw=LEAVES['profiles'][k][1:-1]
        widest=max(q[1] for q in raw);crown=max(q[2] for q in raw)
        key='leaf'+str(k)
        width=(z1-z0)/ratio*self.style['scale']
        d=4.05
        steps_u=[-1,-.90,-.3,.05,.11,.17,.26,.4,.70,1]
        sections=[];marks=[];guide=[]
        for j,q in enumerate(raw):
            t=(raw[0][0]-q[0])/(raw[0][0]-raw[-1][0])
            z=z0+t*(z1-z0)
            center=axis+swing*(t-.5)+1.4*math.sin(5.2*t+.45*k)
            # Fixed chord in the plate's transverse plane. A constant angle
            # would double its width as the target becomes more muscular.
            chord=width*q[1]/widest
            b0=.02;b1=40.
            tangent=np.array([cos(radians(axis)),sin(radians(axis))])
            for _ in range(18):
                b=(b0+b1)*.5
                actual=(np.array(self.xy(z,center+b,d+2.6))-self.xy(z,center-b,d+2.6))@tangent
                if actual<chord:b0=b
                else:b1=b
            guide.append([z,center,b,(j+1)/(len(raw)+1)])
            if self.low and j not in sorted(set([0,2,int(.27*len(raw)),len(raw)//2,int(.66*len(raw)),len(raw)-3,len(raw)-1])):continue
            u=[0,2,4,7,9] if self.low else list(range(10))
            top=[self.xy(z,center+b*steps_u[i],d+2.6+crest*q[i+3]/crown) for i in u]
            bottom=[self.xy(z,center+b*x,d) for x in steps(1,-1,4 if self.low else 9)]
            sections.append((z,top+bottom))
        self.shells[key]=guide
        for n,j in enumerate([int(.27*len(raw)),int(.66*len(raw))]):
            z,mid,b,_=guide[j]
            a=mid-.30*b
            thick=d+2.6+crest*raw[j][5]/crown
            self.pin(key+'n'+str(n),z,a,thick-.2,2.50,'Bronze')
            marks.append((z,a,thick))
        self.slot('scute','Horn'+str(k),key,loft(sections),marks,source=k,crown=crest,axis=axis,
                    requested_ratio=ratio,span_mm=width,range_z=[z0,z1])
    def make(self):
        self.leather()
        self.belt(0,73.,17.)
        self.belt(1,159.,17.)
        ext=self.style['extension']
        self.shell(0,66.,242.+ext,1.,3.55,11.8,4.)
        self.shell(1,58.,207.+ext*.28,38.9,3.04,9.9,-4.)
        self.shell(2,62.,198.+ext*.28-27.*self.scoop,-39.+2.*self.scoop,3.28,10.,6.+2.*self.scoop)
        return self.program()
def generate(profile,design,out):
    out.mkdir(exist_ok=False,parents=True)
    t0=time.perf_counter()
    cfg={**DEFAULT,**design}
    if not 0<=cfg['recess']<=1. or cfg['edge'] not in ['shaped','short','square'] or not -.4<=cfg['ease']<=4 or not .8<=cfg['scale']<=1.17 or not -13<=cfg['extension']<=6:
        raise ValueError('Outside the research range')
    r=dict(slug='hound02',title='Гончая',tier=1,shape='hound',profile=profile,design=cfg,
           donor=LEAVES['donor'],anchors_mm=dict(wrist=[0,0,0],elbow=[0,0,profile['arm']]),checks={})
    for suffix in ('','_lod'):
        m=Hound(profile,bool(suffix),cfg)
        k='raw'+suffix
        src=out/(k+'.sculta')
        src.write_text(m.make(),encoding='utf8',newline='\n')
        dst=out/(k+'.glb')
        x=subprocess.run([SC,'eval','--strict','--scene','--no-fs','--out',dst,src],capture_output=True,encoding='utf8')
        if x.returncode:raise ValueError((x.stderr+x.stdout)[:550])
        from arm import Glb
        meta={q['name']:q['extras']['sculta'] for q in Glb(dst).nodes}
        bad=[n for n,t in meta.items() if not t['watertight'] or t['components']!=1 or t['non_manifold_edges']]
        assert not bad and set(meta)==set(m.parts),bad
        r['checks'][k]=dict(triangles=sum(t['tris'] for t in meta.values()),source=sha(src),glb=sha(dst))
        r['parts'+suffix]=m.book
        r['shells']=m.shells
    save(out/'recipe.json',r)
    print('BR_E18',out.name,[row['triangles'] for row in r['checks'].values()],round(time.perf_counter()-t0,3),'s')
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('pattern',type=Path);parser.add_argument('out',type=Path)
    for k,v in DEFAULT.items():parser.add_argument('--'+k,type=type(v),default=v)
    a=parser.parse_args()
    generate(read(a.pattern),{k:getattr(a,k) for k in DEFAULT},a.out)
if __name__=='__main__':main()
