"""Compare the content of two Blender scenes independently of file metadata."""
from pathlib import Path
import bpy,sys,hashlib,json,numpy as np
def sha(data):return hashlib.sha256(data).hexdigest()
def compare(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'edit.blend'),load_ui=False,use_scripts=False)
    images={i.name:sha(i.packed_file.data) for i in bpy.data.images if i.packed_file}
    objects={}
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        g=o.data
        geometry=sha(np.asarray([v.co[:] for v in g.vertices],dtype='f').tobytes()+np.asarray([l.vertex_index for l in g.loops],dtype='i').tobytes())
        uv=sha(np.asarray([l.uv[:] for l in g.uv_layers.active.data],dtype='f').tobytes())
        objects[o.name]=[geometry,uv,[m.name for m in g.materials],np.asarray(o.matrix_world).tolist()]
    assert len(images)==12 and len(objects)>4
    return images,objects
a,b=[compare(Path(v)) for v in sys.argv[-2:]]
print('BLEND',len(a[1]),len(b[1]),'equal',a[1]==b[1],'maps',len(a[0]),'equal',a[0]==b[0])
assert a==b
