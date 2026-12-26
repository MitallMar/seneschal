"""Independent of animation authoring. Skin checks in Blender world coordinates."""
import sys,json,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from anatomy import Person,SIDES
from studio import pose,start
def evaluated(o):
    mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',v)
    return v.reshape(-1,3).astype(float)*1000
class Patch:
    def __init__(self,f,valid):
        self.face=np.flatnonzero(valid)
        self.index,self.f=np.unique(f[valid].ravel(),return_inverse=True)
        self.f=self.f.reshape(-1,3)
        self.ids=self.f.tolist();self.sets=list(map(set,self.ids))
    def tree(self,p):
        return BVHTree.FromPolygons(p[self.index].tolist(),self.ids,all_triangles=True)
    def collisions(self,p):
        tree=self.tree(p)
        return [[int(self.face[i]),int(self.face[j])] for i,j in tree.overlap(tree)
                  if i<j and self.sets[i].isdisjoint(self.sets[j])]
def check(folder,out,scan):
    A=Person(folder.name)
    sc,rig=start(folder/'master.blend')
    o=bpy.data.objects['Body'];mesh=o.data
    f=np.array([p.vertices[:] for p in mesh.polygons])
    uv=np.array([k.uv[:] for k in mesh.uv_layers.active.data]).reshape(-1,3,2)
    assert np.array_equal(f.ravel(),np.array([k.vertex_index for k in mesh.loops]))
    p=np.asarray([v.co[:] for v in mesh.vertices])*1000
    q=p[f].mean(axis=1)
    zones={}
    for s,t in SIDES.items():
        sh,e,w=map(np.array,A.arm(s))
        for key,c,r in [('joint',e,.051),('hand',w,.168),('wrist',w,.035)]:
            keep=(np.linalg.norm(q-c,axis=1)<A.h*r)&(q[:,0]*s>A.h*(.165 if key=='hand' else .103))
            if key=='hand':keep&=((q-w)@(w-e)>-.02*A.h*np.linalg.norm(w-e))
            zones[key+t]=Patch(f,keep)
    def dump(fn,v):
        # Protection for the unilateral lift: other side, feet, head and torso.
        protected=(p[:,0]>=0)|(p[:,2]<.34*A.h)|(p[:,2]>.88*A.h)
        np.savez(out.parent/(fn+'.npz'),p=v,f=f,uv=uv,protected=protected)
    stats=[]
    dump('rest',p)
    for act in list(bpy.data.actions):
        k=act.name
        if not scan and k not in ('Bend','Turn','Watch'):continue
        n=round(act.frame_range[1])
        seq=sorted(set(range(0,n+1,scan))|{n}) if scan else {'Bend':[0,30,45,60],'Turn':[0,36],'Watch':[0,44,80]}[k]
        for frame in seq:
            pose(sc,rig,k,frame)
            v=evaluated(o)
            if k=='Bend' and frame in [0,30,60]:dump('bend'+str(frame),v)
            pairs={area:region.collisions(v) for area,region in zones.items()}
            row=dict(clip=k,frame=frame,counts={name:len(r) for name,r in pairs.items()},example={name:r[:6] for name,r in pairs.items() if r},bounds=[v.min(axis=0).round(2).tolist(),v.max(axis=0).round(2).tolist()])
            stats.append(row)
        print('BR_SKIN',folder.name,k,' '.join(key+'='+str(max(r['counts'][key] for r in stats if r['clip']==k)) for key in zones),flush=True)
    out.write_text(json.dumps(stats))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for key in args[3:]:
        dest=Path(args[1])/key;dest.mkdir(exist_ok=True,parents=True)
        check(Path(args[0])/key,dest/'skin.json',int(args[2]))
