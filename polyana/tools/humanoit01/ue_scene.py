"""UE 5.9, use only through ue_probe.py with its project, map and PID checks."""
import unreal as u
import json, struct
from pathlib import Path
out=lab/'logs'
base='/Game/Humanoit'
mp='/Game/MetaHumans/MHC_Anna_C1_Full/Face/SKM_MHC_Anna_C1_Full_FaceMesh'
def get(obj,key):return obj.get_editor_property(key)
def props(obj,**kv):
    for k,v in kv.items(): obj.set_editor_property(k,v)
    return obj
def exact(o,name):
    assert o and o.get_path_name()==name+'.'+name.rsplit('/',1)[1],str(o)
    return o
def load(name):return exact(u.load_asset(name),name)
def save(o,name):
    exact(o,name)
    assert name.startswith(base+'/') and u.EditorAssetLibrary.save_loaded_asset(o,False)
def record(obj):
    s=json.dumps(obj,indent=2,ensure_ascii=False)
    (out/f'{run}_{job}.json').write_text(s,encoding='utf8')
    print('HUMANOIT',s[:350])
def inspect_groom(g):
    return [[get(x,k) for k in ('num_curves','num_guides')] for x in get(g,'hair_groups_info')]
def import_groom(name):
    assert name in ['Cinder','CinderFit','CinderV2','CinderV3']
    dest=base+'/'+name
    if u.EditorAssetLibrary.does_asset_exist(dest):return load(dest)
    conv=props(u.GroomConversionSettings(),rotation=u.Vector(0,0,0),scale=u.Vector(1,1,1))
    opts=props(u.GroomImportOptions(),conversion_settings=conv)
    task=props(u.AssetImportTask(),automated=True,save=False,filename=str(lab/'exports'/(name+'.abc')),destination_path=base,destination_name=name,options=opts,factory=u.HairStrandsFactory())
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    g,=task.get_objects()
    exact(g,dest)
    assert inspect_groom(g)
    save(g,dest)
    return g
if job=='mesh':
    dm,ok=u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(load(mp),u.DynamicMesh(),u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    assert ok==u.GeometryScriptOutcomePins.SUCCESS
    n,m=dm.get_vertex_count(),dm.get_triangle_count()
    with (out/'FaceW.bin').open('wb') as f:
        f.write(struct.pack('<II',n,m))
        for i in range(n):
            v,ok=dm.get_vertex_position(i)
            assert ok,i
            f.write(struct.pack('<fff',v.x,v.y,v.z))
        for i in range(m):
            v,ok=dm.get_triangle_indices(i)
            assert ok,i
            f.write(struct.pack('<III',v.x,v.y,v.z))
    record(dict(vertices=n,triangles=m))
if job=='check': record({'mesh':str(load(mp))})
if job=='import_raw':
    record({'raw':inspect_groom(import_groom('Cinder'))})
def bindinfo(b):
    return [[get(x,k) for k in ('ren_root_count','sim_root_count','ren_lod_count','sim_lod_count')] for x in get(b,'group_infos')]
style='CinderV'+job[-1] if job.endswith(('_v2','_v3')) else 'CinderFit'
def pair():
    g=load(base+'/'+style); b=load(base+'/Bind'+style)
    assert get(b,'groom')==g and get(b,'target_skeletal_mesh')==load(mp)
    assert inspect_groom(g)==[[12000,480]]
    assert bindinfo(b)==[[12000,480,8,8]],bindinfo(b)
    return g,b
if job in ('import_fit','import_v2','import_v3'):
    g=import_groom(style)
    assert inspect_groom(g)==[[12000,480]]
    old=load('/Game/Anna/HairE/Anna12D')
    name=base+'/Bind'+style
    if not u.EditorAssetLibrary.does_asset_exist(name):
        for k in ['hair_groups_materials','hair_groups_rendering']:
            g.set_editor_property(k,[get(old,k)[0]])
        save(g,base+'/'+style)
        b=u.GroomLibrary.create_new_groom_binding_asset_with_path(name,g,load(mp))
        save(b,name)
    # Binding compilation can finish after this MCP call. Run verify separately.
    record({'imported':style,'binding':name,'requires_verification':True})
if job in ('verify','verify_v2','verify_v3'):
    bg=load(base+'/Bind'+style)
    remaining=iter(range(1200))
    def wait_binding(dt):
        if not bindinfo(bg) and next(remaining,None) is not None:return
        u.unregister_slate_post_tick_callback(bh)
        g,b=pair()
        record({'fitted':inspect_groom(g),'bind':bindinfo(b),'mat':get(g,'hair_groups_materials')[0].export_text()})
    bh=u.register_slate_post_tick_callback(wait_binding)
if job=='release':
    u.SystemLibrary.quit_editor()
if job in ('render','render_v2','render_v3'):
    fp=Path(__file__).with_name('play.py')
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
if job.split('_')[-1] in ('far','town','bound','merged','townue','game','play','full','street'):
    fp=Path(__file__).with_name('ue_glb.py')
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
if job in ['capture','cast','streetcast']:
    fp=Path(__file__).with_name('cast_ue.py')
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
if job in ['parents','support','linkage']:
    fp=Path(__file__).with_name('materials.py')
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
if job in ('group','pilot'):
    fp=Path(__file__).with_name('group_ue.py')
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
