"""Decode Mesh2Motion examples, retarget Fox to the published Dog and collect world-space goals."""
from pathlib import Path
import bpy
import json
from mathutils import Matrix

OUT=Path(__file__).resolve().parents[1]/'donor'
FOLDER=OUT/'static/assets/fox'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24

def read(name):
    existing=set(bpy.data.objects)
    ok=bpy.ops.import_scene.gltf(filepath=str(FOLDER/(name+'.glb')),bone_heuristic='BLENDER')
    assert ok=={'FINISHED'}
    o,=[o for o in bpy.data.objects if o not in existing and o.type=='ARMATURE']
    assert len(o.data.bones)==53
    return o

# Yaw by pi for our +Y convention. Never mirror right and left.
flip=Matrix.Diagonal((-1.,-1.,1.,1.))
def frame(o,rest=False):
    data={}
    for b in o.pose.bones:
        m=flip @ o.matrix_world @ (b.bone.matrix_local if rest else b.matrix)
        data[b.name]=[*m.translation,*m.to_quaternion()]
    return data

dog=read('variations/dog')
ref=read('model')
out={'fps':sc.render.fps,'fox':{'rest':frame(ref,True)},'dog':{'rest':frame(dog,True)}}
assert out['fox']['rest']['front_leg_foot_l'][0]<0 and out['dog']['rest']['front_leg_foot_l'][0]<0
for clip in ['run','bite']:
    fox=read('animations/'+clip)
    action=fox.animation_data.action
    assert fox.data.bones.keys()==dog.data.bones.keys()==ref.data.bones.keys()
    for b in fox.data.bones:
        assert (b.head_local-ref.data.bones[b.name].head_local).length<.00001
    start,end=map(round,action.frame_range)
    assert start==0 and end>0
    out['dog'][clip]=[]
    out['fox'][clip]=[]
    ratio=dog.data.bones['hips'].head_local.z / fox.data.bones['hips'].head_local.z
    for i in range(start,end+1):
        sc.frame_set(i)
        out['fox'][clip].append(frame(fox))
        for b in fox.pose.bones:
            p=dog.pose.bones[b.name]
            # Pose in local bone space, shift relative to bind joints, keep Dog's lengths.
            p.matrix_basis=b.matrix_basis.copy()
            p.location*=ratio
        bpy.context.view_layer.update()
        out['dog'][clip].append(frame(dog))
    for variant in ['fox','dog']:
        print(variant,clip)
        for i,k in enumerate(out[variant][clip]):
            print(i, " ".join(f"{k[b][1]:5.2f}/{k[b][2]:4.2f}" for b in ['hips','spine_3','head','mouth_tip','front_leg_foot_l','front_leg_foot_r','back_leg_toe_l','back_leg_toe_r']))
(OUT/'samples.json').write_text(json.dumps(out,separators=(',',':')),encoding='utf8')
