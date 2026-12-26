"""Verify independent manipulation of each target after reopening. Do not save."""
import bpy
from mathutils import Vector
sc=bpy.context.scene
rig=bpy.data.objects['Skeleton']
assert len(rig.data.bones)==40 and len(bpy.data.actions)==25
goals=rig.pose.bones
stats={}
for leg in ('FL','FR','HL','HR'):
    sc.frame_set(9)
    target=goals['Foot'+leg]
    joint=goals['Paw'+leg]
    lever=goals[('Radius' if leg[0]=='F' else 'Shin')+leg[1]]
    initial=joint.head.copy()
    elbow=lever.head.copy()
    opposite=goals['Paw'+leg[0]+('L' if leg[1]=='R' else 'R')]
    other=opposite.head.copy()
    move=Vector((.008,0,.022))
    matrix=target.matrix.copy()
    matrix.translation+=move
    target.matrix=matrix
    bpy.context.view_layer.update()
    offset=(joint.head-initial-move).length
    unaffected=(opposite.head-other).length
    follow=(lever.head-elbow).length
    assert offset<.00003 and unaffected<.00003 and follow>.001,(leg,offset,unaffected,follow)
    sc.frame_set(8)
    sc.frame_set(9)
    reset=(joint.head-initial).length
    assert reset<.00003
    stats[leg]=dict(target_error_mm=offset*1000,other_mm=unaffected*1000,elbow_mm=follow*1000,reset_mm=reset*1000)
print('M2_CONTROLS_CHECKED',stats)
