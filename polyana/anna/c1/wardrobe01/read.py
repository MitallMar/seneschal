from pathlib import Path
import bpy as b, numpy as np
from collections import Counter

w = Path(__file__).parent
b.ops.wm.read_factory_settings(use_empty=True)
sc = b.context.scene
sc.unit_settings.scale_length = 0.01


def read(n):
    b.ops.import_scene.fbx(filepath=str(w / (n + ".fbx")), use_anim=False)
    for o in b.context.selected_objects:
        print(o.name, o.type, o.scale[:])
        if o.type == "ARMATURE":
            r = o
            for x in r.data.bones:
                if (
                    x.name
                    in "pelvis spine_01 spine_02 spine_03 spine_04 spine_05 neck_01 neck_02 head clavicle_l upperarm_l lowerarm_l hand_l thigh_l calf_l foot_l ball_l FACIAL_L_Eye".split()
                ):
                    print(x.name, np.round(o.matrix_world @ x.head_local, 2))
        if o.type == "MESH":
            m = o
            p = np.array([o.matrix_world @ v.co for v in o.data.vertices])
            print(
                len(p),
                p.min(0),
                p.max(0),
                Counter(f.material_index for f in o.data.polygons),
            )
    return m, r


body, rig = read("Body")
face, head = read("Traits")
print([k.name for k in face.data.shape_keys.key_blocks if "Anna" in k.name])
print(
    "roots",
    [(k.name, k.head_local[:]) for k in rig.data.bones if not k.parent],
    rig.matrix_world,
    body.matrix_world,
)
