"""Read local historical exports only. No imports from the test projects."""
from pathlib import Path
import numpy as np
import json
from hashlib import sha256
root=Path("C:/Polyana/_work")
out=Path(__file__).parent
manifest={}
def raw(p):
 b=p.read_bytes()
 manifest[p.relative_to(root).as_posix()]=sha256(b).hexdigest()
 return b
res={}
for tag in ['control','v10']:
 d=json.loads(raw(root/'Anna_Fit01'/tag/'contacts.json'))
 assert set(d)=={'Tfront'}|{f'{clip}{i:03d}' for clip,n in [('walk',45),('run',53)] for i in range(n)}
 res[tag]={k:sum(r.get(k,[0])[0]>0 for r in d.values()) for k in ['hem_pants','hemOuter_pants','hem_book','hand_book']}
def geo(tag,i):
 b=raw(root/'Anna_Slim01/Copy/Saved/ChinQA'/f'{tag}_walk{i:03d}b.bin')
 n=int.from_bytes(b[:4],'little')
 xyz=np.frombuffer(b,dtype='<f4',count=3*n,offset=4+36*n).reshape(n,3).astype(float)
 tris=np.frombuffer(b,dtype='<u4',offset=4+48*n).reshape(-1,3)
 a,b,c=xyz[tris].transpose(1,0,2)
 return tris,np.cross(b-a,c-a)
for name in ['thin','thint8']:
 per=[]
 for i in range(45):
  idx,a=geo('old',i)
  ids,b=geo(name,i)
  assert np.array_equal(idx,ids) and np.isfinite(a).all() and np.isfinite(b).all()
  ok=np.linalg.norm(a,axis=1)>1e-5
  bad=np.flatnonzero(ok & (np.einsum('ij,ij->i',a,b)<=0))
  per.append(bad.tolist())
 counts=list(map(len,per))
 res[name]=dict(poses=len(per),peak=max(counts),frame=counts.index(max(counts)) if max(counts) else None,total=sum(counts),unique=len(set().union(*per)))
print(res)
(out/'replay.json').write_text(json.dumps({'measures':res,'inputs':manifest},indent=2))
assert res['control']['hemOuter_pants']==99 and res['v10']['hemOuter_pants']==0 and res['v10']['hem_pants']==99
assert res['thin']['peak']==225 and res['thint8']['total']==0
