"""On the delivered, packed Blender sources, audit the half-keys after export."""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import *
def verify(out,tag):
    r=bpy.data.objects['Spitter'];s=bpy.context.scene
    o={obj.name:obj for obj in s.objects if obj.type=='MESH'}
    faces={k:[tuple(p.vertices)for p in obj.data.polygons]for k,obj in o.items()}
    active=['Body','Bellows.L','Bellows.R','Horn']
    pairs=[(a,b)for a,b in itertools.combinations(o,2) if not joined(a,b)]
    checks={}
    for name,length in LENGTHS.items():
        activate(r,name)
        bad=[]
        for i in range(length):
            s.frame_set(i+1,subframe=.5)
            dg=bpy.context.evaluated_depsgraph_get()
            mesh={k:evaluated(obj,dg) for k,obj in o.items()}
            t={k:tree(pts,faces[k])for k,pts in mesh.items()}
            for a,b in pairs:
                if t[a].overlap(t[b]):bad.append([i+.5,a,b])
            for k in active:
                if hits(t[k],faces[k]):bad.append([i+.5,k,'self'])
        print(name,length,len(bad),flush=True)
        checks[name]=dict(count=length,alerts=bad)
    (out/(tag+'.json')).write_text(json.dumps(checks))
    assert not any(v['alerts']for v in checks.values())
if __name__=='__main__':verify(Path(sys.argv[-2]),sys.argv[-1])
