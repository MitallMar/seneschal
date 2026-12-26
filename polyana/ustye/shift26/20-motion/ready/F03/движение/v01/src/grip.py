"""F03 measured grip. Collision proxy is a flat strip, 36 x 8 x 200 mm."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector as V,Matrix as M
sys.path.insert(0,str(Path(__file__).parent))
from crab import Crab
from check import ibm,local_marker,ob,rig,scene,patches,folder
animal=Crab('F03')
arm=rig.pose.bones['palm.R']
row={p['label']:p for p in patches}
D,N,Z=animal.reach,animal.axis,animal.up
c=animal.tag
def gl(v):return [v.x,v.z,-v.y]
def direction(v):
    return list(ibm['palm.R'].to_3x3()@V(gl(v)))
def basis(p):
    return dict(origin=gl(p@c),across=gl(p.to_3x3()@D),normal=gl(p.to_3x3()@Z),along=gl(p.to_3x3()@N))
def byname(name,vs):return vs[row[name]['point']:row[name]['point_end']]
def measure():
    rig.animation_data.action=bpy.data.actions['F03_Snatch']
    grip=dict(bone='palm.R',units='metres',space='Godot',
              bone_local=dict(origin=local_marker('palm.R',c),across=direction(D),normal=direction(Z),along=direction(N)),
              size=[.036,.008,.20],hold_frames_blender=[22,36],hold_seconds=[21/30,35/30],poses=[])
    for i in range(97):
        scene.frame_set(1+i//2,subframe=(i%2)*.5)
        m=arm.matrix@arm.bone.matrix_local.inverted()
        vs=[v.co.copy() for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
        x=m.to_3x3()@D;y=m.to_3x3()@Z;z=m.to_3x3()@N;o=m@c
        def cheek(name):
            r=[p-o for p in byname(name,vs)]
            return [(v.dot(x),v.dot(y),v.dot(z)) for v in r if abs(v.dot(x))<.018 and abs(v.dot(z))<.1]
        top=min(v[1] for v in cheek('palm.R'))
        bottom=max(v[1] for v in cheek('finger.R'))
        vertex=byname('finger.R',vs)[-1]-o
        pose=dict(frame=1+i*.5,seconds=i/60,**basis(m),upper=top,lower=bottom,
                  tip_across=vertex.dot(x),gap=top-bottom,hold=42<=i<=70)
        grip['poses'].append(pose)
    hold=[p for p in grip['poses'] if p['hold']]
    print('hold',min(p['gap'] for p in hold),max(p['gap'] for p in hold),'tip across',max(abs(p['tip_across']) for p in hold))
    print('edge distances',min(p['upper'] for p in hold),max(p['lower'] for p in hold))
    print('travel', (V(hold[0]['origin'])-V(hold[-1]['origin'])).length)
    for i in [0,32,42,55,70,78,96]:
        print(grip['poses'][i])
    (folder/'grip.json').write_text(json.dumps(grip,indent=2))
if __name__=='__main__':measure()
