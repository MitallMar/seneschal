import bpy,bmesh,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'codex-skills/packages/equipment-workshop/scripts'))
from equipment.audit import ts,gaps
root=Path(sys.argv[-1])
for route in ['B','S']:
    work=root/route
    if not (work/'Sword.glb').exists():continue
    for ext in ['blend','glb']:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext=='blend':
            bpy.ops.wm.open_mainfile(filepath=str(work/'Sword.blend'),load_ui=False)
            assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.name!='Render Result')
        else:bpy.ops.import_scene.gltf(filepath=str(work/'Sword.glb'))
        obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
        parts={};bad={};tris=0
        for o in obs:
            m=o.data
            assert m.uv_layers.active
            bm=bmesh.new();bm.from_mesh(m)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
            n=sum(not e.is_manifold for e in bm.edges)
            zero=sum(f.calc_area()<1e-13 for f in bm.faces)
            if n or zero:bad[o.name]=[n,zero]
            bm.free()
            parts[o.name]=ts(o)
            tris+=len(parts[o.name][2])
        xyz=np.concatenate([v[1] for v in parts.values()])
        groups=gaps(parts)
        report=dict(count=len(obs),tris=tris,size_mm=(np.ptp(xyz,axis=0)*1000).round(2).tolist(),errors=bad,groups=len(groups),separate=groups[1:])
        print('CHECK',route,ext,json.dumps(report))
        (work/(ext+'.json')).write_text(json.dumps(report))
        assert np.isfinite(xyz).all() and abs(report['size_mm'][2]-2200)<4
