"""Compare every evaluated vertex of the embedded GLB with two fresh .blend loads."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as A
from weights import skin_subset
START={'Unfurl':0,'Guard':240,'Left':420,'Right':660}

def times(g,frames,starts=START,lengths=A.rig.CLIPS):
    m=[]
    for f in frames:
        clip=max((k for k in starts if starts[k]<=f),key=starts.get)
        t=min(f-starts[clip],lengths[clip])/60.
        m.append(A.frames(g,clip,[t])[0])
    return m

def run(folder,trace):
    book=json.loads((folder/'model.json').read_text('utf8'))
    stem=book.get('stem','Trident07')
    assert stem in ('Trident07','Trident09','Trident10','Trident11')
    file=folder/(stem+'.glb')
    g=A.GLB(file)
    data=np.load(trace/'samples.npz')
    frame=data['frames']
    motions=times(g,frame,{'Takeoff':0,'Hover':84,'Dive':228} if stem in ('Trident10','Trident11') else START,book['clips'])
    rows={}
    for node in g.nodes:
        if 'mesh' not in node:continue
        tag=node['name']
        a=g.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
        p=g.array(a['POSITION']).astype(float)*1000.
        j=g.array(a['JOINTS_0']).astype(int)
        w=g.array(a['WEIGHTS_0']).astype(float)
        v=data[tag].astype(float)*1000.
        p0=skin_subset(p,j,w,motions[0])
        b0=v[0]
        direct=len(p0)==len(b0) and np.max(np.abs(p0-b0))<.01
        if not direct:
            correspondence=cKDTree(p0).query(b0)[1]
            inverse=cKDTree(b0).query(p0)[1]
        errors=[]
        for m,b in zip(motions,v):
            x=skin_subset(p,j,w,m)
            if direct:
                d=np.linalg.norm(x-b,axis=1).max()
            else:
                d=max(np.linalg.norm(x[correspondence]-b,axis=1).max(),np.linalg.norm(b[inverse]-x,axis=1).max())
            errors.append(float(d))
        rows[tag]=[max(errors),float(frame[np.argmax(errors)]),len(p),len(v[0]),bool(direct)]
    report=dict(count=len(frame),vertexPairs=int(sum(x[2] for x in rows.values())*len(frame)),
        peakMM=max(a[0] for a in rows.values()),parts=rows,sha=A.sha(file))
    print(trace.name,report['count'],report['vertexPairs'],'peak mm',report['peakMM'],sorted(rows.items(),key=lambda i:-i[1][0])[:3],flush=True)
    A.dump(trace/'deviation.json',report)
    assert len(rows)==14 and report['peakMM']<.1
if __name__=='__main__':
    folder=Path(sys.argv[1])
    for name in ['hand','read']:run(folder,folder/name)
