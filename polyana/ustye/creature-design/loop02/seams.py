"""On the evaluated mesh, check buried socket faces and the base of each horn."""
import bpy,sys,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
obj=bpy.data.objects['Petlya'];rig=bpy.data.objects['PetlyaRig']
parts=json.loads(obj['sections'])
tri={}
obj.data.calc_loop_triangles()
for k,(a,b,n) in parts.items():
    if k.startswith(('jaw','socket')):
        tri[k]=[tuple(i-a for i in t.vertices) for t in obj.data.loop_triangles if a<=t.vertices[0]<b]
counts={}
def signed(mesh,pts):
    result=[]
    for p in pts:
        x,n,_,d=mesh.find_nearest(p)
        result.append(d if n.dot(p-x)>0 else -d)
    return max(result)
for name,length in [('M5_Cinch',301),('M5_Wait',169)]:
    rig.animation_data.action=bpy.data.actions[name]
    dg=bpy.context.evaluated_depsgraph_get()
    for i in range(length):
        bpy.context.scene.frame_set(i+1)
        p=obj.evaluated_get(dg).data.vertices
        for side in ['A','B']:
            j='jaw_'+side;s='socket_'+side
            js,je,n=parts[j];ss,se,m=parts[s]
            # Read only the nearby submesh. Keep both mating surfaces independent.
            jaw=[v.co.copy() for v in p[js:je]]
            lip=[v.co.copy() for v in p[ss:se]]
            jtree=BVHTree.FromPolygons(jaw,tri[j],all_triangles=True)
            stree=BVHTree.FromPolygons(lip,tri[s],all_triangles=True)
            for tag,v in [('root',signed(stree,jaw[:n])),('lip',signed(jtree,lip[-m:]))]:
                key=name+'_'+side+'_'+tag
                if key not in counts or v>counts[key][0]:counts[key]=[v,i+1]
out=Path(sys.argv[-1]);out.write_text(json.dumps(counts,indent=2))
print('SEAMS',counts)
