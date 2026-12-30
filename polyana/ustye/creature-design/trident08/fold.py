"""Test the live comparison mesh on the unmodified left Unfurl trajectory."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import A,GLB,Rig,V
from rig import axis,homogeneous,inverse

def lifted(m,r,side,frame):
    # Apply small local FK rotations only in the packing phase.
    result=m.copy()
    scale=1.-V.fade(frame,53.,72.)+V.fade(frame,142.,171.)
    for line,angle in [('PleatA',6.),('PleatB',4.)]:
        ends=[r.map[line+'.0'+str(k)+side] for k in (4,5)]
        for idx,j in enumerate(ends):
            joint=result[j]@r.frame[j]
            delta=joint@homogeneous(axis(scale*angle),np.zeros(3))@inverse(joint)
            result[ends[idx:]]=delta@result[ends[idx:]]
    return result

def run(root,base,out,adjust=False,side='.L'):
    g=GLB(base/'Trident07.glb')
    poses=A.frames(g,'Unfurl',np.arange(433)/120)
    tags=['Body','Cover'+side,'Membrane'+side]
    def fetch(name):
        node=next(q for q in g.nodes if 'mesh' in q and q['name']==name)
        ob=g.doc['meshes'][node['mesh']]['primitives'][0]
        a=ob['attributes']
        attr=lambda k:g.array(a[k])
        p=attr('POSITION').astype(float)*1000
        return p,g.array(ob['indices']).reshape(-1,3).astype(int),attr('JOINTS_0'),attr('WEIGHTS_0').astype(float)
    def patch(name):
        p,t,j,w=fetch(name)
        tags=[name]
        if name.startswith('Cover'):tags+=['CoverInside'+side]
        elif name=='Body':tags+=['BodyInside']
        if len(tags)>1:
            a,b,c,d=fetch(tags[1])
            t=np.vstack([t,b+len(p)]);p=np.vstack([p,a]);j=np.vstack([j,c]);w=np.vstack([w,d])
        if name=='Body':
            sign=1 if side=='.L' else -1
            t=t[((sign*p[t][:,:,0]).max(1)>20)&(p[t][:,:,1].max(1)>-24.)&(p[t][:,:,2].min(1)<180)]
        ids,inv=np.unique(t,return_inverse=True)
        return p[ids],inv.reshape(-1,3),j[ids],w[ids]
    baseData={n:patch(n) for n in tags}
    results={}
    if adjust:
        r=Rig(root/'source')
        poses=[lifted(m,r,side,i/2) for i,m in enumerate(poses)]
    for v in ([1] if adjust else [1,2]):
        key='Membrane'+side
        raw=(out/('form%d%s.bin'%(v,side))).read_bytes()
        n=len(baseData[key][0])
        xx=np.frombuffer(raw,'<f4',n*3).reshape(-1,3).astype(float)*1000
        js=np.frombuffer(raw,'<u2',n*4,n*24).reshape(-1,4)
        wt=np.frombuffer(raw,'<f4',n*4,n*32).reshape(-1,4).astype(float)
        data=dict(baseData)
        data[key]=(xx,baseData[key][1],js,wt)
        test=A.Check(root,data)
        result={}
        def sample(m):
            return {k:A.locate(obj,m) for k,obj in data.items()}
        for i,m in enumerate(poses):
            for name,val in test.contacts(sample(m)).items():
                if key in name:result.setdefault(name,[]).append([i/2,*val])
        fault=sample(poses[164])
        fault['Cover'+side]=A.locate(data['Cover'+side],poses[0])
        hit=test.contacts(fault)
        pair='Cover'+side+'/'+key
        assert hit.get(pair)
        test.tree.close()
        results[str(v)]=dict(samples=len(poses),fault=hit[pair],results=result)
        print(v,[(k,len(a),a[0],max(a,key=lambda e:e[1]),a[-1]) for k,a in result.items()],flush=True)
    A.dump(out/(('lift' if adjust else 'test')+('R' if side=='.R' else '')+'.json'),results)
if __name__=='__main__':run(*map(Path,sys.argv[1:4]),adjust='lift' in sys.argv[4:],side='.R' if 'right' in sys.argv[4:] else '.L')
