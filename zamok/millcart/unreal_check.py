"""Only from test_ue.py, on the new, disposable content-only project."""
from pathlib import Path
import os,json,runpy
import unreal as u
root=Path(os.environ['MILL_TEST']).resolve()
expected=root/'MillProbe.uproject'
assert Path(u.Paths.get_project_file_path()).resolve().samefile(expected)
asset='/Game/Trial/SM_MillCart'
guard=runpy.run_path(os.environ['MILL_GUARD'])['require_copy']
print(guard(os.environ['MILL_SOURCE'],str(expected),'5.9','/Game/Trial',[asset]))
mode=os.environ['MILL_MODE']
lib=u.EditorAssetLibrary
if mode=='create':
    assert not lib.does_asset_exist(asset)
    task=u.AssetImportTask()
    for key,val in dict(filename=str(root/'SM_MillCart.fbx'),automated=True,save=False,
                        destination_path='/Game/Trial',replace_existing=False).items():
        task.set_editor_property(key,val)
    opt=u.FbxImportUI()
    for key,val in dict(import_mesh=True,import_materials=False,import_textures=False,import_as_skeletal=False,
                        mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():
        opt.set_editor_property(key,val)
    data=opt.get_editor_property('static_mesh_import_data')
    for key,val in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,
                        remove_degenerates=False).items():
        data.set_editor_property(key,val)
    task.set_editor_property('options',opt)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    print('IMPORTED',task.get_editor_property('imported_object_paths'))
sm=lib.load_asset(asset)
assert isinstance(sm,u.StaticMesh) and sm.get_path_name()==asset+'.SM_MillCart'
if mode=='create':assert lib.save_loaded_asset(sm,False)
bounds=sm.get_bounds();size=bounds.box_extent*2.0
dims=[size.x,size.y,size.z];print('DIMS',dims)
assert all(abs(a-c)<.1 for a,c in zip(sorted(dims),sorted([181.6,391.81493,167.69365]))),dims
def query(name):
    if not hasattr(sm,name):return None
    f=getattr(sm,name)
    try:return f(0)
    except TypeError:return f()
report=dict(version=u.SystemLibrary.get_engine_version(),asset=sm.get_path_name(),cm=dims,
            lods=sm.get_num_lods(),vertices=query('get_num_vertices'),uv=query('get_num_uv_channels'),triangles=query('get_num_triangles'),
            slots=len(sm.get_editor_property('static_materials')))
print('REPORT',report)
assert report['lods']==1 and report['slots']==21 and report['triangles']==172396
(root/(mode+'.json')).write_text(json.dumps(report))
print('MILL_GOOD',root.name,mode,report)
