import runpy
assets=json.loads((out/'CinderPlay-objects.json').read_text())
mats=[p for p in assets if '/Materials/' in p]
assert len(mats)==14 and all(p.startswith('/Game/Humanoit/CinderPlay/') for p in mats)
def chain(p):
    mat=load(p)
    route=[]
    for i in range(6):
        mat=get(mat,'parent')
        route.append(mat.get_path_name().split('.')[0])
        if mat.get_class().get_name()=='Material':break
    return route
if job=='parents':record({p.rsplit('/',1)[1]:chain(p) for p in mats})
if job=='support':
    # Change only the 14 copied MIs from our own import. Never write into plugin content.
    dst='/Game/Humanoit/CinderPlay/LocalMaterial'
    master=dst+'/M_Cinder'
    old='/InterchangeAssets/gltf/M_Default'
    links={p:chain(p) for p in mats}
    assert all(len(r)==2 and r[0].startswith('/InterchangeAssets/gltf/MaterialInstances/') and r[-1]==old for r in links.values())
    parents={r[0]:dst+'/'+r[0].rsplit('/',1)[1] for r in links.values()}
    names=[master,*parents.values()]
    check=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
    check(lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9','/Game/Humanoit/CinderPlay',mats+names)
    assert not any(u.EditorAssetLibrary.does_asset_exist(p) for p in names)
    lib=u.MaterialEditingLibrary
    def dup(src,dest):
        return exact(u.EditorAssetLibrary.duplicate_asset(src,dest),dest)
    def connect(child,parent):
        obj=load(child)
        lib.set_material_instance_parent(obj,parent)
        lib.update_material_instance(obj)
        assert get(obj,'parent')==parent
        save(obj,child)
    mat=dup(old,master)
    for usage in (u.MaterialUsage.MATUSAGE_SKELETAL_MESH,u.MaterialUsage.MATUSAGE_MORPH_TARGETS):
        lib.set_material_usage(mat,usage)
    lib.recompile_material(mat)
    assert get(mat,'used_with_skeletal_mesh') and get(mat,'used_with_morph_targets')
    save(mat,master)
    for src,d in parents.items():
        dup(src,d)
        connect(d,mat)
    for p,r in links.items():connect(p,load(parents[r[0]]))
    assert all(chain(p)[-1]==master for p in mats)
    record(dict(paths=names,slots=len(mats),flags=[get(mat,'used_with_skeletal_mesh'),get(mat,'used_with_morph_targets')]))
if job=='linkage':
    import hashlib
    dst='/Game/Humanoit/CinderPlay/LocalMaterial'
    master=dst+'/M_Cinder'
    assert get(load(master),'used_with_morph_targets')
    check=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
    matched={}
    for case,num in [('CinderFull',14),('CinderStreet',9)]:
        names=[p for p in json.loads((out/(case+'-objects.json')).read_text()) if '/Materials/' in p]
        assert len(names)==num and all(p.startswith(base+'/'+case+'/') for p in names)
        check(lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9',base+'/'+case,names)
        for p in names:
            path=lab/'UE59/Content'/(p[6:]+'.uasset')
            copy=lab/'backup-import'/case/path.name
            assert copy.read_bytes()==path.read_bytes()
            parent,plugin=chain(p)
            assert plugin=='/InterchangeAssets/gltf/M_Default'
            replacement=dst+'/'+parent.rsplit('/',1)[1]
            assert chain(replacement)==[master]
            matched[p]=replacement
    for p,r in matched.items():
        obj=load(p)
        u.MaterialEditingLibrary.set_material_instance_parent(obj,load(r))
        u.MaterialEditingLibrary.update_material_instance(obj)
        assert chain(p)==[r,master]
        save(obj,p)
    record(dict(materials=matched))
