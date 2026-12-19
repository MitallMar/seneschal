"""Import one independent dressed GLB into its own clean folder."""
import traceback
case=job.split('_',1)[1]
assert case in cases
folder=base+'/'+case
def path_guard(names):
    import runpy
    return runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy'](lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9',folder,names)
def new_assets():
    path_guard([folder+'/'+case])
    assert not u.EditorAssetLibrary.does_directory_exist(folder)
    assert not (lab/'UE59/Content/Townsfolk'/case).exists()
    filename=lab/'finished'/(case+'.glb')
    assert filename.is_file()
    task=props(u.AssetImportTask(),automated=True,async_=False,save=False,replace_existing=False,filename=str(filename),destination_path=folder)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    objs=list(task.get_objects())
    files=sorted(set(x.get_path_name().split('.')[0] for x in objs))
    assert files and all(x.startswith(folder+'/') for x in files),files
    path_guard(files)
    for x in objs:
        p=x.get_path_name().split('.')[0]
        if x.get_class().get_name() in ['SkeletalMesh','StaticMesh','MaterialInstanceConstant','Texture2D','Skeleton','PhysicsAsset','Material','AnimSequence']:
            save(x,p)
    (out/f'{case}-objects.json').write_text(json.dumps(files,indent=2))
    return files
def audit_assets(files):
    path_guard(files)
    counts={}
    meshes={}
    for p in files:
        x=load(p)
        key=x.get_class().get_name()
        counts[key]=counts.get(key,0)+1
        if key=='SkeletalMesh':
            sc=get(x,'skeleton')
            assert sc.get_path_name().startswith(folder+'/')
            materials=[str(get(s,'material_slot_name')) for s in get(x,'materials')]
            names=[str(k) for k in x.get_all_morph_target_names()]
            meshes[p]=dict(morphs=names,skeleton=sc.get_path_name(),materials=materials)
        elif key=='StaticMesh':
            meshes[p]=dict(materials=[str(get(s,'material_slot_name')) for s in get(x,'static_materials')])
        if key in ['SkeletalMesh','StaticMesh']:
            util=u.GeometryScript_AssetUtils
            copy=util.copy_mesh_from_skeletal_mesh if key=='SkeletalMesh' else util.copy_mesh_from_static_mesh
            dm,res=copy(x,u.DynamicMesh(),u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
            meshes[p].update(tris=dm.get_triangle_count(),verts=dm.get_vertex_count(),outcome=str(res),
                              center=list(x.get_bounds().origin.to_tuple()),extent=list(x.get_bounds().box_extent.to_tuple()))
    assert counts.get('SkeletalMesh')==1 and not counts.get('StaticMesh')
    item,=meshes.values()
    assert len(item['morphs'])==51 and all(m in item['morphs'] for m in ['eyeBlinkLeft','jawOpen'])
    assert item['tris']==json.loads((lab/'finished'/(case+'-lod.json')).read_text())['newFaces']
    record(dict(classes=counts,meshes=meshes))
def once(dt):
    u.unregister_slate_post_tick_callback(callback)
    try:
        if job.startswith('import_'):files=new_assets()
        else: files=json.loads((out/f'{case}-objects.json').read_text())
        audit_assets(files)
    except Exception:
        msg=traceback.format_exc()
        (out/f'{run}_{job}.error').write_text(msg,encoding='utf8')
        u.log_error(msg)
callback=u.register_slate_post_tick_callback(once)
