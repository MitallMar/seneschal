"""Second check: exported joint samples, finite fold curvature and surface distances."""
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as A
import igl
from wing import k
from itertools import combinations


def solid(x,f):
    return A.check(A.mf.Manifold(A.mf.Mesh64(np.ascontiguousarray(x,dtype=float),np.ascontiguousarray(f,dtype=np.uint64))))


def mirror(path):
    p,t,*_=A.geometry(path)
    p=p.astype(float)
    assert not any(A.topology(p,t))
    d=igl.point_mesh_squared_distance(p*[-1.,1.,1.],p,t)[0]**.5
    assert np.max(d)<1.e-7
    return dict(count=len(p),triangles=len(t),maxMM=float(np.max(d))*1000,sha=A.sha(path))


def side(path):
    p,t,*_=A.geometry(path)
    p=p.astype(float)*550/np.ptp(p[:,2])
    x,y,z=p.T
    normal=k.unit(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]))
    adj=igl.triangle_triangle_adjacency(t)[0]
    rows={}
    for s in [1,-1]:
        a=(x*s>15)&(x*s<140)&(z<80)&(z>-230)&(y>72)
        i=np.flatnonzero(a[t].all(1))
        deg=np.degrees(np.arccos(np.clip(np.einsum('ij,ikj->ik',normal[i],normal[adj[i]]),-1,1)))
        rows[str(s)]=dict(n=len(i),p95=float(np.percentile(deg,95)),peak=float(deg.max()),sharp=int(np.sum(deg>90)))
    return rows


def gaps(folder):
    g,book,parts=A.get_parts(folder)
    solids={n:solid(x,f) for n,(x,f,j) in parts.items() if n not in ['Long','Mid']}
    blades=['Long','Mid','Short']
    pairs=[('Deck','Lid')]+[(b,c) for b in blades for c in ['Deck','Lid']]+list(combinations(blades,2))
    minvalues={}
    worstStretch={}
    foldChecks={}
    for name,length in A.w.LENGTHS.items():
        t=np.arange(length+1)/A.w.RATE
        poses=A.world(g,name,t)
        for i,m in enumerate(poses):
            inputs={}
            for n in ['Deck','Lid']+blades:
                x,f,j=parts[n]
                if n in solids:
                    assert j.min()==j.max()
                    inputs[n]=solids[n].transform(m[j[0],:3])
                else:
                    v=A.points(parts[n],m)
                    inputs[n]=solid(v,f)
                    # Compare neighbouring ring centres in the material bend.
                    def chords(P):
                        rings=P[:-2].reshape(-1,40,3)[44:55].mean(axis=1)
                        return k.norm(np.diff(rings,axis=0))
                    err=np.abs(chords(v)-chords(x)).max()
                    if err>worstStretch.get(n,[0])[0]:worstStretch[n]=[float(err),name,i]
                    if i in (0,length//2,length) or abs(i/length-.43)<.025 or abs(i/length-.57)<.025:
                        bad=A.remesh_self_intersections(v,f,detect_only=True,cutoff=500)[2]
                        assert not len(bad),(name,i,n,len(bad))
                        foldChecks[n]=foldChecks.get(n,0)+1
            for n,q in pairs:
                d=inputs[n].min_gap(inputs[q],20.)
                key=n+'/'+q
                if d<minvalues.get(key,[21])[0]:
                    minvalues[key]=[round(float(d),5),name,i]
                assert d>.1,(name,i,key,d)
        print(name,'checked',flush=True)
    return dict(pairs=minvalues,checks=foldChecks,segmentErrorMM=worstStretch)


if __name__=='__main__':
    folder=Path(sys.argv[1])
    out=dict(side=side(folder.parent/'source/Trident.glb'),mirror=mirror(folder/'Mirror.glb'),gaps=gaps(folder))
    A.dump(folder/'gaps.json',out)
    print(out)
