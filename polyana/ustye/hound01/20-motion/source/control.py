"""Add four manipulable paw IK targets to a copy of the baked Blender model.

Export the baked file separately. This copy is for artists editing poses.
"""
import bpy
import sys
import json
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector

out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
rig=bpy.data.objects['Skeleton']
sc=bpy.context.scene
active=rig.animation_data
legs=('FL','FR','HL','HR')
def end(l):return ('Carpus' if l[0]=='F' else 'Tarsus')+l[1]
def chain(l):return ('Radius' if l[0]=='F' else 'Shin')+l[1]
def use(a):
    active.action=a
    active.action_slot=a.slots[0]
def keys(a):return range(round(a.frame_range[1])+1)
def put(bag,key,rows):
    a=np.array(rows,dtype='f')
    xs=np.arange(len(a),dtype='f')
    for j in range(a.shape[1]):
        fc=bag.fcurves.new(data_path=key,index=j)
        fc.keyframe_points.add(len(a))
        fc.keyframe_points.foreach_set('co',np.stack([xs,a[:,j]],axis=1).ravel())
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        fc.update()
names=rig.pose.bones.keys()
assert len(names)==32
original={}
for action in bpy.data.actions:
    use(action)
    frames=[]
    for i in keys(action):
        sc.frame_set(i)
        frames.append({k:rig.pose.bones[k].matrix.copy() for k in names})
    original[action.name]=frames
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
edit=rig.data.edit_bones
for l in legs:
    for label,matched,parent in [('Foot'+l,'Paw'+l,None),('Heel'+l,end(l),'Foot'+l)]:
        src=edit[matched]
        b=edit.new(label)
        b.head=src.head
        b.tail=src.tail
        b.roll=src.roll
        b.use_deform=False
        if parent:b.parent=edit[parent]
bpy.ops.object.mode_set(mode='OBJECT')
fk=rig.data.collections.new('Animated skeleton')
goals=rig.data.collections.new('Paw targets')
for key in names:
    fk.assign(rig.data.bones[key])
for l in legs:
    for name in ['Foot'+l,'Heel'+l]:
        goals.assign(rig.data.bones[name])
        rig.data.bones[name].color.palette='THEME03' if name.startswith('Foot') else 'THEME04'
for name in ['Head','Jaw','Chest','Pelvis','Neck']:
    rig.data.bones[name].color.palette='THEME09'

for action in bpy.data.actions:
    bag=action.layers[0].strips[0].channelbag(action.slots[0])
    frames=original[action.name]
    for l in legs:
        for label,matched,parent in [('Foot'+l,'Paw'+l,None),('Heel'+l,end(l),'Paw'+l)]:
            rest=rig.data.bones[matched].matrix_local.inverted()
            loc=[]
            rot=[]
            for frame in frames:
                basis=rest.copy()
                if parent:basis=basis@rig.data.bones[parent].matrix_local@frame[parent].inverted()
                basis=basis@frame[matched]
                loc.append(tuple(basis.translation))
                q=basis.to_quaternion().normalized()
                if rot and np.dot(rot[-1],q[:])<0:q.negate()
                rot.append(tuple(q))
            p=rig.pose.bones[label].path_from_id()
            put(bag,p+'.location',loc)
            put(bag,p+'.rotation_quaternion',rot)

for l in legs:
    for name in (end(l),'Paw'+l):rig.data.bones[name].hide=True
    c=rig.pose.bones[chain(l)].constraints.new('IK')
    c.name='Two segments '+l
    c.target=rig
    c.subtarget='Heel'+l
    c.chain_count=2
    c.use_stretch=False
    c.iterations=100
    for target,source in [(end(l),'Heel'+l),('Paw'+l,'Foot'+l)]:
        c=rig.pose.bones[target].constraints.new('COPY_TRANSFORMS')
        c.name='Pin '+l
        c.target=rig
        c.subtarget=source
        c.target_space='POSE'
        c.owner_space='POSE'
rig.data.display_type='OCTAHEDRAL'
rig.show_in_front=True
rig['purpose']='Edit poses here. Use the separate baked asset for GLB export.'
rig['targets']='FootFL FootFR FootHL FootHR. Heel controls follow the feet and set carpus / hock rotation.'
rig['rule']='Keep heel length and bend direction. Do not edit the exported GLB in place.'
info={}
for a in bpy.data.actions:
    use(a)
    err=0
    rot=0
    for i,frame in enumerate(original[a.name]):
        sc.frame_set(i)
        for k,m in frame.items():
            n=rig.pose.bones[k].matrix
            err=max(err,(n.translation-m.translation).length)
            rot=max(rot,max(abs(x-y) for v,w in zip(n,m) for x,y in zip(v,w)))
    info[a.name]=dict(position_mm=err*1000,matrix_element=rot)
    print(a.name,info[a.name],flush=True)
(out.parent/(out.stem+'-poses.json')).write_text(json.dumps(info,indent=2))
assert max(e['position_mm'] for e in info.values())<.2
use(bpy.data.actions['run'])
sc.frame_set(0)
sc.frame_end=34
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print('M2_CONTROLS_SAVED',len(info))
