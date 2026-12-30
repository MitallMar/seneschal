"""Read the Blender source without modifying or saving it. Match disconnected shells by topology."""
import bpy,numpy as np,sys,json
from pathlib import Path
ob=bpy.data.objects['M6_Surface']
m=ob.data
p=np.array([v.co[:] for v in m.vertices])
t=np.array([tri.vertices[:] for tri in m.loop_triangles])
adj=[[]for v in p]
for e in m.edges:
    a,b=e.vertices
    adj[a].append(b)
    adj[b].append(a)
groups=np.full(len(p),-1)
count=0
for v in range(len(p)):
    if groups[v]!=-1:continue
    q=[v]
    groups[v]=count
    while q:
        for i in adj[q.pop()]:
            if groups[i]==-1:
                groups[i]=count
                q.append(i)
    count+=1
a,b,c=p[t].transpose(1,0,2)
volumes=(a*np.cross(b-a,c-a)).sum(axis=1)/6
neg=[]
for k in range(count):
    mask=groups[t[:,0]]==k
    vv=float(volumes[mask].sum())
    if vv<0:
        assert mask.sum()==704
        joint=ob.vertex_groups[m.vertices[int(t[mask][0,0])].groups[0].group].name
        neg.append([joint,vv])
assert count==41 and sorted(j for j,v in neg)==['M6_Plate'+str(i)for i in range(1,6)]
out=Path(sys.argv[-1])
(out/'blender.json').write_text(json.dumps(dict(groups=count,reversed=neg),indent=2))
print('BLENDER WINDING',count,neg)
