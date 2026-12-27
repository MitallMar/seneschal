"""A single inventory view per actual shape, from a re-opened final GLB."""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector as V,Matrix as M
sys.path.insert(0,str(Path(__file__).parent))
from look import studio,view
home=Path(sys.argv[-2]);out=Path(sys.argv[-1])
for k in ('seat','crest'):
    folder=home/k
    s=studio('paint',folder,16)
    bpy.ops.import_scene.gltf(filepath=str(folder/'coat/steel.glb'))
    # Compute the framing before rendering; no crop or warp of the captured image.
    a,e=math.radians(17),math.radians(12)
    d=V((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    m=(-d).to_track_quat('-Z','Y').to_matrix()@M.Rotation(math.radians(-29),3,'Z')
    pts=[m.transposed()@(o.matrix_world@x.co) for o in s.objects if o.type=='MESH' for x in o.data.vertices]
    lo=V([min(x[i] for x in pts) for i in range(3)])
    hi=V([max(x[i] for x in pts) for i in range(3)])
    target=m@((lo+hi)*.5)
    (out/k).mkdir(exist_ok=True,parents=True)
    view(s,out/k/'icon.png',17,12,max(hi.x-lo.x,hi.y-lo.y)*1.13,1024,1024,-29,target)
    print('BR_ICON',k)
