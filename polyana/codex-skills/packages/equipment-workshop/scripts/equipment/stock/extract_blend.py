"""Inspect the actual named meshes / vertex groups, without the display transforms."""
import bpy,sys,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
art,dest=map(Path,sys.argv[-2:])
data={}
for path,codes in [('Gear26/arms/arms.blend',('E02','E11')),('Gear26/leather/leather.blend',('EQ34','E21'))]:
    bpy.ops.wm.open_mainfile(filepath=str(art/path),load_ui=False)
    for code in codes:
        for tag in [code,code+'_lod']:
            result=data[tag]=[]
            group=bpy.data.collections.get(tag)
            items=[o for o in group.objects if o.type=='MESH'] if group else [bpy.data.objects[tag]]
            for ob in items:
                mesh=ob.data
                assert not len(ob.modifiers)
                mesh.calc_loop_triangles()
                v=np.array([p.co[:] for p in mesh.vertices])*1000
                faces=np.array([p.vertices[:] for p in mesh.loop_triangles])
                if group:
                    labels=ob.name.split(' · ',2)
                    material,key=(labels[1],labels[2]) if len(labels)==3 else ('Hide',labels[-1])
                    if len(labels)!=3:print('TAG',ob.name)
                    result.append([material,key,v.tolist(),faces.tolist()])
                else:
                    # Named sewing groups may leave unlabelled vertices. Keep all triangles.
                    ids=np.array([p.groups[0].group if p.groups else -1 for p in mesh.vertices])
                    tags=ids[faces]
                    use=np.where(tags.min(1)==tags.max(1),tags[:,0],-1)
                    for i in np.unique(use):
                        key=ob.vertex_groups[int(i)].name if i>=0 else 'Joined'
                        ix,inv=np.unique(faces[use==i],return_inverse=True)
                        material='Brass' if 'rivet' in key.lower() or 'buckle' in key.lower() else 'Hide'
                        result.append([material,key,v[ix].tolist(),inv.reshape(-1,3).tolist()])
            assert result
with dest.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,separators=(',',':'))
print('GEAR_OK',len(data))
