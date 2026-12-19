"""Blender 5.2. Fit02 source with unchanged UV, texture links and hem keys."""
import bpy as b, numpy as np,sys
from pathlib import Path
w=Path(__file__).parent
dest=Path(sys.argv[-1])
assert not dest.exists() and dest.name=='FitW.blend'
base=np.load(w/'v10.npz')
scene=np.load(w/'scene.npz')
assert len(b.context.scene.objects)==11
def pos(o):
    b.context.view_layer.update()
    mesh=o.evaluated_get(b.context.evaluated_depsgraph_get()).data
    return np.array([v.co[:] for v in mesh.vertices])
def uv(o):
    return [np.array([v.uv[:] for v in layer.data]) for layer in o.data.uv_layers]
layers={}
for k in scene.files:
    o=b.data.objects["T "+k]
    p=pos(o)
    layers[k]=uv(o)
    if k in base.files:
        assert np.max(abs(p-base[k]))<.0001,k
    else:
        print('Body control change',np.max(abs(p-scene[k]),axis=0))
    if not o.data.shape_keys:o.shape_key_add(name="Basis")
    basis=np.array([v.co[:] for v in o.data.shape_keys.key_blocks[0].data])
    sk=o.shape_key_add(name="W correction",from_mix=False)
    sk.data.foreach_set("co",(basis+scene[k]-p).astype("f").ravel())
    sk.value=1.
    o.data.update()
for o in b.context.scene.objects:o.name='W '+o.name[2:]
b.data.collections['T'].name='W'
b.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
b.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
results={}
for k in scene.files:
    o=b.data.objects['W '+k]
    results[k]=pos(o)
    err=np.max(abs(results[k]-scene[k]))
    assert err<.0001,(k,err)
    maps=uv(o)
    assert len(maps)==len(layers[k]) and all(np.array_equal(a,c) for a,c in zip(maps,layers[k]))
    print(k,err,len(maps))
assert len([i for i in b.data.images if i.packed_file])==4
assert len(b.data.objects["W Trousers"].data.materials[0].node_tree.nodes["Weave strength"].outputs[0].links)==4
assert all(Path(b.path.abspath(lib.filepath)).exists() for lib in b.data.libraries)
np.save(w/'blender.npy',np.vstack([results[k] for k in base.files]))
print("FITW BLENDER OK")
