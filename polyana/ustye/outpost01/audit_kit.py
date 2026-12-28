"""Link all marked sources from an empty Blender session. No edits to user preferences."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Matrix
R,W=map(Path,sys.argv[-2:])
folder=R/'Kit'
bpy.ops.wm.read_factory_settings(use_empty=True)
records=json.loads((folder/'Blocks.json').read_text('utf8'))
with bpy.data.libraries.load(str(folder/'Browser/Quarry.blend'),link=True,assets_only=True) as (a,b):
    b.collections=list(a.collections)
catalog=(folder/'Browser/blender_assets.cats.txt').read_text('utf8')
pack=np.load(folder/'Blocks.npz')
check={}
for c in b.collections:
    assert c and c.asset_data and len(c.objects)==1
    o=c.objects[0];k=o['quarry_id'];d=records[k]
    assert str(c.asset_data.catalog_id) in catalog
    assert {t.name for t in c.asset_data.tags}>={'stone','камень',k}
    assert c.preview and c.preview.image_size[0]>=100,(k,c.preview)
    p=np.array([v.co[:] for v in o.data.vertices])
    assert np.max(np.abs(p-pack[k+'v']))<1e-6
    m=np.eye(3)
    turns=[]
    for j in range(4):
        t=p@m.T
        assert np.max(np.abs(np.ptp(t,axis=0)-[d['nominal']-.012,.448,.448]))<.00001
        view=t[t[:,1]<-.187]
        signature=hashlib.sha256(np.round(view,4).astype('f').tobytes()).hexdigest()[:10]
        turns.append(signature)
        e=bpy.data.objects.new(k,None);bpy.context.scene.collection.objects.link(e)
        e.instance_type='COLLECTION';e.instance_collection=c
        e.rotation_euler.x=j*math.pi/2
        e.location=(d['n']*1.35,0,j*.46)
        m=np.array([[1,0,0],[0,0,-1],[0,1,0]])@m
    assert len(set(turns))==4
    check[k]=turns
assert len(check)==24
bpy.context.view_layer.update()
count=sum(t.is_instance for t in bpy.context.evaluated_depsgraph_get().object_instances)
assert count==96,count
(W/'qa/kit.json').write_text(json.dumps(check))
print('KIT_LINKS_OK',len(check),count)
