"""Independent check of both delivered assets in a fresh Blender with auto-exec disabled."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils.kdtree import KDTree

def vertices(obj,deps):
    source=obj.evaluated_get(deps)
    val=np.empty((len(source.data.vertices),3),np.float32)
    source.data.vertices.foreach_get("co",val.ravel())
    mx=np.array(source.matrix_world)
    return val@mx[:3,:3].T+mx[:3,3]

def compare(a,b):
    # A glTF import can split the seam and the face corners. Check both directions.
    def diff(a,b):
        tree=KDTree(len(b))
        for i,x in enumerate(b):
            tree.insert(x,i)
        tree.balance()
        return max(tree.find(x)[2] for x in a)
    return max(diff(a,b),diff(b,a))*1000

def check(folder,live,key,fmt):
    spec=json.loads((folder/"motion.json").read_text())
    shape=dict(np.load(folder/"shape.npz"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    file=live/(key+"."+fmt)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    else:
        bpy.context.scene.render.fps=30
        bpy.ops.import_scene.gltf(filepath=str(file),merge_vertices=True,bone_heuristic="BLENDER",guess_original_bind_pose=True)
    scene=bpy.context.scene
    rig,=[o for o in scene.objects if o.type=="ARMATURE"]
    mesh,=[o for o in scene.objects if o.type=="MESH" and o.find_armature()==rig]
    helpers=[o for o in scene.objects if o.type=="MESH" and o!=mesh]
    assert all(o in [p.custom_shape for p in rig.pose.bones] for o in helpers)
    assert mesh.find_armature()==rig
    assert len(rig.data.bones)==34 and set(rig.data.bones.keys())==set(spec["names"])
    assert scene.render.fps/scene.render.fps_base==30
    clips=list(bpy.data.actions)
    print("ACTIONS",fmt,[(a.name,list(a.frame_range)) for a in clips],flush=True)
    assert len(clips)==len(spec["clips"])
    if rig.animation_data:
        for track in list(rig.animation_data.nla_tracks):
            track.mute=True
    images=[i for i in bpy.data.images if i.type=="IMAGE" and i.source=="FILE"]
    assert len(images)==3 and all(i.packed_file for i in images)
    report={}
    for name,item in spec["clips"].items():
        action,=[c for c in clips if c.name==name or c.name.startswith(name+"_") or c.name.startswith(name+".")]
        rig.animation_data.action=action
        if not rig.animation_data.action_slot:
            rig.animation_data.action_slot=action.slots[0]
        lo,hi=action.frame_range
        assert abs(hi-lo+1-item["keys"])<.0001
        matrices=np.load(folder/(name+".npz"))["mat"]
        tests=sorted({0,item["keys"]//2,item["keys"]-1,*item["events"].values()})
        samples=[]
        for i in tests:
            scene.frame_set(int(round(lo))+i)
            shown=vertices(mesh,bpy.context.evaluated_depsgraph_get())
            q=matrices[i,shape["owner"]]
            ref=(q[:,:3,:3]@shape["verts"][:,:,None])[:,:,0]+q[:,:3,3]
            err=compare(shown,ref) if fmt=="glb" else np.linalg.norm(shown-ref,axis=1).max()*1000
            samples.append([i,float(err)])
        report[name]=samples
        assert max(v for i,v in samples)<.05,(name,samples)
    return dict(packed=len(images),sample=report,max_mm=max(v for rows in report.values() for _,v in rows))

if __name__=="__main__":
    root,key,tag,path=sys.argv[-4:]
    folder=Path(root)/key/tag
    live=folder if path=="trial" else Path(path)
    record={}
    for fmt in ("blend","glb"):
        record[fmt]=check(folder,live,key,fmt)
        print("REOPEN",key,fmt,record[fmt]["max_mm"],flush=True)
    (folder/("reopen-"+("trial" if path=="trial" else "final")+".json")).write_text(json.dumps(record,indent=2))
    print("REOPEN_OK",key)
