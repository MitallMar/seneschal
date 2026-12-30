"""Isolate the two membrane scallops on a copy of the Trident07 study."""
from pathlib import Path
import numpy as np
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'trident07'))
import audit as A
import vanes as V
from body import vertex_normals
from weights import skin_subset
from rig import Rig
from forge.gltf import GLB

def extend(fan,fraction):
    uv=fan.uv[:fan.n].copy()
    col=fan.keep//65
    end=np.array([max(uv[col==i,0]) for i in range(97)])
    target=np.interp(col,[16,48,80],end[[16,48,80]])
    add=fraction*np.maximum(0,target-end[col])
    add[(col<=16)|(col>=80)]=0
    # Keep roots, vein endpoints and external margins. Use the same texture coordinates.
    uv[:,0]+=add*V.fade(uv[:,0]/end[col],.52,1.)
    ids,w=V.weights(uv)
    raw=V.settle(fan.controls.reshape(-1,7,65,3)[:,:,V.KNOT])
    bind=raw[V.ZERO].reshape(-1,3)
    mid=(bind[ids]*w[:,:,None]).sum(1)
    x=np.vstack([mid+[0,1,0]*fan.h[:,None],mid-[0,1,0]*fan.h[:,None]])
    cap=np.array([4,8,5,7,5,6,4])
    ids=np.minimum(ids,ids//9*9+cap[ids//9])
    j=np.searchsorted(fan.station,ids)
    for k in range(3):
        for l in range(k+1,4):
            take=j[:,k]==j[:,l]
            w[take,k]+=w[take,l];w[take,l]=0
    j[w==0]=0
    assert np.allclose(w.sum(1),1)
    unchanged=np.tile(add==0,2)
    assert np.max(abs(x[unchanged]-fan.x[unchanged]))<1.e-7
    return x,np.tile(j,(2,1)),np.tile(w,(2,1)),unchanged

def surface(p,t):
    a,b,c=p[t].transpose(1,0,2)
    return float(np.linalg.norm(np.cross(b-a,c-a),axis=1).sum()*.005)

def main(root,base,out):
    glb=base/'Trident07.glb'
    assert A.sha(glb)=='9e985e792e8aaa387f036bb2a0fd66b1c25cdf20fd220e054a4de3f5f07f7047'
    g=GLB(glb)
    r=Rig(root/'source');s=r.fan
    assert g.names==r.names
    frames=[0,37,52,60,72,82,91,108,116,132,147,152,158,168,174,181,190,216]
    poses=A.frames(g,'Unfurl',np.array(frames)/60)
    t=s.f[(s.f<s.n).all(1)]
    report={'frames':frames,'sha':A.sha(glb),'variants':[]}
    for v,fraction in enumerate((0,.50,.80)):
        x,j,w,unchanged=extend(s,fraction)
        nn=vertex_normals(x,s.f)
        item=dict(fraction=fraction,area={},fixedRangeMM=0.,foldChecks={})
        for side in ['.L','.R']:
            node=next(q for q in g.nodes if 'mesh' in q and q['name']=='Membrane'+side)
            a=g.doc['meshes'][node['mesh']]['primitives'][0]['attributes']
            p0=g.array(a['POSITION']).astype(float)*1000
            j0=g.array(a['JOINTS_0']);w0=g.array(a['WEIGHTS_0'])
            ids=np.array([r.map[k+side] for k in s.labels])[j]
            ids[w==0]=0
            point=x if side=='.L' else x@V.MIRROR
            norm=nn if side=='.L' else nn@V.MIRROR
            point=(point*.001).astype('f').astype(float)*1000
            if v:
                with (out/('form'+str(v)+side+'.bin')).open('xb') as fp:
                    for part,dt in ((point*.001,'<f4'),(norm,'<f4'),(ids,'<u2'),(w,'<f4')):
                        fp.write(np.ascontiguousarray(part,dtype=dt).tobytes())
            areas=[];faults=[]
            for frame,m in zip(frames,poses):
                ref=skin_subset(p0,j0,w0,m)
                pts=skin_subset(point,ids,w.astype('f'),m)
                error=float(np.max(np.linalg.norm(pts[unchanged]-ref[unchanged],axis=1)))
                item['fixedRangeMM']=max(error,item['fixedRangeMM'])
                assert error<.0001
                mid=(pts[:s.n]+pts[s.n:])*.5
                areas.append(surface(mid,t))
                if frame in [0,60,82,116,152,181]:
                    hits=V.case.intersections(pts,s.f)
                    if len(hits):faults.append([frame,len(hits)])
            item['area'][side]=areas;item['foldChecks'][side]=faults
        item['visibleSize']=round(item['area']['.L'][frames.index(116)],2)
        print(fraction,item['visibleSize'],item['fixedRangeMM'],item['foldChecks'],flush=True)
        report['variants'].append(item)
    A.dump(out/'areas.json',report)
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))
