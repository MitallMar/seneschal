"""Import the four local Humanoit test files into independent Blender scenes."""
from pathlib import Path
import bpy, json, sys, struct
import numpy as np
root = Path(sys.argv[sys.argv.index('--')+1]).resolve()
files = sys.argv[sys.argv.index('--')+2:] or ['Cinder.abc','CinderCards.glb','CinderGame.glb','CinderPose.glb']

def inspect(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    file = root/'exports'/file
    s = bpy.context.scene
    report = {'file': file.name, 'unit': s.unit_settings.scale_length}
    if file.suffix == '.abc':
        result = bpy.ops.wm.alembic_import(filepath=str(file),as_background_job=False)
    else:
        with file.open('rb') as f:
            magic,version,size,length,kind = struct.unpack('<4s4I',f.read(20))
            assert magic == b'glTF' and version==2 and size==file.stat().st_size
            g=json.loads(f.read(length))
            report.update(skin_joints=[len(k['joints']) for k in g.get('skins',[])],
                          animations=len(g.get('animations',[])), textures=len(g.get('images',[])),
                          embedded=all('uri' not in a or a['uri'].startswith('data:') for a in g.get('images',[])+g.get('buffers',[])))
        result = bpy.ops.import_scene.gltf(filepath=str(file))
    assert 'FINISHED' in result
    bpy.context.view_layer.update()
    report.update(meshes=[],bones={},curves=[],triangles=0,vertices=0)
    def bounds(a):
        if not len(a):return []
        assert np.isfinite(a).all()
        return np.round([a.min(axis=0),a.max(axis=0)],6).tolist()
    widgets={bone.custom_shape for obj in s.objects if obj.type=='ARMATURE' for bone in obj.pose.bones if bone.custom_shape}
    report['rig_widgets']=sorted(o.name for o in widgets)
    for o in s.objects:
        if o in widgets: continue
        if o.type=='ARMATURE':
            report['bones'][o.name]=len(o.data.bones)
            continue
        if o.type in ('CURVE','CURVES'):
            ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            d=ev.data
            if ev.type=='CURVE':
                lines=[np.array([p.co[:3] for p in sp.points]) for sp in d.splines]
                lines=[x for x in lines if len(x)]
            else:
                lines=[np.array([p.position[:] for p in sp.points]) for sp in d.curves]
            if lines:
                points=np.concatenate(lines)
                ma=np.array(ev.matrix_world)
                world=points@ma[:3,:3].T+ma[:3,3]
                report['curves'].append(dict(name=o.name,lines=len(lines),points=len(world),bounds=bounds(world)))
                np.savez(root/'blender'/(file.stem+'_curves.npz'),points=world,sizes=[len(x) for x in lines])
            continue
        if o.type!='MESH':continue
        d=o.data
        a=np.empty(3*len(d.vertices),np.float32)
        d.vertices.foreach_get('co',a)
        ma=np.array(o.matrix_world)
        world=a.reshape(-1,3)@ma[:3,:3].T+ma[:3,3]
        n=sum(len(v.vertices)-2 for v in d.polygons)
        report['triangles']+=n
        report['vertices']+=len(d.vertices)
        report['meshes'].append(dict(name=o.name,verts=len(world),tris=n,bounds=bounds(world),uv=len(d.uv_layers),materials=len(o.material_slots),
            shapes=len(d.shape_keys.key_blocks) if d.shape_keys else 0,armature=bool(o.find_armature()),groups=len(o.vertex_groups)))
    report['missing']=[i.name for i in bpy.data.images if i.source=='FILE' and not i.has_data and not i.packed_file]
    (root/'logs'/(file.name+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    if file.suffix=='.glb':
        total=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
        assert report['triangles']==total, (report['triangles'],total)
    print('HL',file.name,len(report['meshes']),report['triangles'],report['bones'],report['curves'][:1],report['missing'][:2],flush=True)
    if file.suffix=='.glb':
        out=root/'blender'/(file.stem+'.blend')
        if not out.exists():
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
for f in files:
    try: inspect(f)
    except Exception:
        import traceback
        traceback.print_exc()
        print('HL ERROR', f,flush=True)
