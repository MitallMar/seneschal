"""Independent interior edge test of a reported triangle pair at each flagged time."""
from pathlib import Path
import sys,json,numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path('polyana/ustye/hound01/40-stage/source').resolve()))
from ground import read_skin
def passes(a,b):
    # Signed distances to the opposing plane, then barycentric coordinates.
    u,v=b[1]-b[0],b[2]-b[0]
    normal=np.cross(u,v)
    dist=(a-b[0])@normal
    for i in range(3):
        j=(i+1)%3
        if dist[i]*dist[j]>=0:continue
        t=dist[i]/(dist[i]-dist[j])
        p=a[i]+t*(a[j]-a[i])
        x,y=np.linalg.lstsq(np.array([u,v]).T,p-b[0],rcond=None)[0]
        if min(x,y,1-x-y)>1e-7:return True
    return False
hits=json.loads((root/'review/cross.json').read_text())
result={}
for tag in hits:
    data,m,_,_,w=read_skin(root/'50-trials'/tag)
    summary={}
    for name,paws in hits[tag].items():
        offset=data['clips'][name][0]
        good=bad=0
        for rows in paws.values():
            for frame,_,a,b in rows:
                a,b=(w[ids]@m[offset+round(frame*4)] for ids in [a,b])
                if passes(a.astype(float),b.astype(float)) or passes(b.astype(float),a.astype(float)):good+=1
                else:bad+=1
        if good+bad:summary[name]=[good,bad]
    result[tag]=summary
    print(tag,summary)
(root/'review/confirm.json').write_text(json.dumps(result,indent=2))
assert all(x[0]>0 for d in result.values() for x in d.values())
