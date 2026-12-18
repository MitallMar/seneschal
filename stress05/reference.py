import numpy as np,json
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
a=np.fromfile('legs.jsonl.bin',dtype='uint8').reshape((600,600))==0
y,x=np.where(a)
f=[]; t=[]; w=[]
for j,i in [(0,1),(1,0),(1,1),(1,-1)]:
    ok=a[y+j,x+i]&a[y,x+i]&a[y+j,x]
    src=y[ok]*600+x[ok]
    f.extend(src); t.extend(src+j*600+i); w.extend([np.hypot(j,i)*5/6]*len(src))
g=csr_matrix((w,(f,t)),shape=(360000,360000));g=g+g.T
rows=[]
for line in open("legs.jsonl"):
    num,_,_,cases,*_=json.loads(line)
    for k,r in enumerate(cases):
        for h,(x,y,X,Y,L,straight) in enumerate(r["legs"]):
            if straight>3 and L>2*straight:
                ref=dijkstra(g,indices=y*600+x,limit=L*1.3+3)[Y*600+X]
                assert np.isfinite(ref)
                rows.append([num,k,h,L/straight,L,float(ref),L/ref])
print(len(rows),max(rows,key=lambda a:a[3]),max(rows,key=lambda a:a[-1]),sum(r[-1]>1.1 for r in rows))
json.dump(rows,open("reference.json","w"))
