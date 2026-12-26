"""Independent Blender reopen. Hash each evaluated vertex array every half frame."""
import bpy,sys,numpy as np,hashlib,time,json
from pathlib import Path
src,dst=map(Path,sys.argv[-2:])
def read(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=30
    bpy.ops.import_scene.gltf(filepath=str(file))
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    ob,=[o for o in s.objects if o.type=='MESH' and o.name=='F02_Surface']
    assert len(rig.data.bones)==25 and len(bpy.data.actions)==4
    if file==dst:
        imgs=[i for i in bpy.data.images if i.packed_file]
        assert len(imgs)==3 and all(tuple(i.size)==(2048,2048) for i in imgs)
    output={}
    for a in bpy.data.actions:
        rig.animation_data.action=a
        data=[]
        for k in range(int(a.frame_range[1]*2)+1):
            s.frame_set(k//2,subframe=(k%2)/2)
            ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            points=np.empty(len(ev.data.vertices)*3,np.float32)
            ev.data.vertices.foreach_get('co',points)
            assert np.isfinite(points).all()
            data.append(hashlib.sha256(points.tobytes()).hexdigest())
        output[a.name]=data
    return output
start=time.monotonic()
a=read(src);b=read(dst)
assert a==b
result=dict(blender=bpy.app.version_string,seconds=time.monotonic()-start,count=sum(map(len,a.values())),positions=a)
with (dst.parent/'posecheck.json').open('x') as out:json.dump(result,out,indent=2)
print('Verified',result['count'],{k:len(v) for k,v in a.items()},result['seconds'])
