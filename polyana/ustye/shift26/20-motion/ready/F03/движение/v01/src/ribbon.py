"""F03 skin vs a 36 x 8 x 200 mm strap. Time-varying approach and release use the same local palm frame."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree as BVH
sys.path.insert(0,str(Path(__file__).parent))
from grip import animal,arm,row,rig,ob,scene,folder,gl,D,N,Z,c
from crab import smooth
def xf(pose):
    def bv(a):return V((a[0],-a[2],a[1]))
    a,b,d=[bv(pose[j]) for j in ('across','normal','along')]
    m=M((a,b,d)).transposed().to_4x4()
    m.translation=bv(pose['origin'])
    return m
def unit_box(m,half):
    return [m@V((x*half[0],y*half[1],z*half[2])) for z in (-1,1) for y in (-1,1) for x in (-1,1)]
cube=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def test():
    rig.animation_data.action=bpy.data.actions['F03_Snatch']
    grip=json.loads((folder/'grip.json').read_text())
    summary={}
    # A strip edge at fixed world positions initially and after release.
    for i,pose in enumerate(grip['poses']):
        scene.frame_set(1+i//2,subframe=(i%2)*.5)
        vv=[v.co.copy() for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
        names=['palm.R','finger.R','wrist.R','carpus.R','pivot.R','shield','shield_top']
        faces=[ob.data.polygons[f].vertices[:] for name in names for f in range(row[name]['face'],row[name]['face_end'])]
        claw=BVH.FromPolygons(vv,faces)
        fixed=xf(grip['poses'][max(42,min(70,i))])
        moving=fixed.copy()
        if i<42:
            moving.translation=moving@V((0,-.001*(1-smooth((i-35)/7)),0))
        for mode,mat in (('static',fixed),('moving',moving)):
            # Exclude exact surface contact. Probe 0.05 mm under the two faces.
            box=BVH.FromPolygons(unit_box(mat,(.018,.00395,.1)),cube)
            hits=claw.overlap(box)
            if hits and i==42 and mode=='moving':
                for idx in sorted(set(h[0] for h in hits)):
                    print('hit',idx,[tuple(round(v,5) for v in mat.inverted()@vv[k]) for k in faces[idx]])
            if hits:summary.setdefault(mode,[]).append((pose['frame'],len(hits)))
        pose['strip']=dict(origin=gl(moving.translation),across=gl(moving.col[0].xyz),normal=gl(moving.col[1].xyz),along=gl(moving.col[2].xyz))
    print('HITS',summary)
    grip['strip_test_collisions']=summary
    (folder/'grip.json').write_text(json.dumps(grip,indent=2))
if __name__=='__main__':test()
