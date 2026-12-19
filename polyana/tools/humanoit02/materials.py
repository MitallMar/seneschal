"""Local glTF master with skeletal and morph permutations. Original plugin resources are read-only."""
mats=[p for case in cases for p in paths(case) if '/Materials/' in p]
assert len(mats)==89
dst=base+'/Shared'
master=dst+'/M_Townsfolk'
old='/InterchangeAssets/gltf/M_Default'
def chain(p):
    mat=load(p)
    route=[]
    for i in range(6):
        mat=get(mat,'parent')
        route.append(mat.get_path_name().split('.')[0])
        if mat.get_class().get_name()=='Material':break
    return route
links={p:chain(p) for p in mats}
if job=='parents':record(links)
if job=='support':
    assert all(len(r)==2 and r[0].startswith('/InterchangeAssets/gltf/MaterialInstances/') and r[-1]==old for r in links.values())
    parents={r[0]:dst+'/'+r[0].rsplit('/',1)[1] for r in links.values()}
    names=[master,*parents.values()]
    check_scope(mats+names)
    assert not any(u.EditorAssetLibrary.does_asset_exist(p) for p in names)
    for p in mats:
        rel=p[6:]+'.uasset'
        original=lab/'UE59/Content'/rel
        copied=lab/'backup-import'/rel
        assert original.read_bytes()==copied.read_bytes()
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
trim=dst+'/M_Trim'
if job in ('trim','fixtrim'):
    selected=[p for p in mats if p.endswith('/Trim')]
    assert len(selected)==10
    check_scope(selected+[trim])
    lib=u.MaterialEditingLibrary
    if job=='trim':
        assert not u.EditorAssetLibrary.does_asset_exist(trim)
        mat=exact(u.AssetToolsHelpers.get_asset_tools().create_asset('M_Trim',dst,u.Material,u.MaterialFactoryNew()),trim)
        props(mat,two_sided=True)
        vc=lib.create_material_expression(mat,u.MaterialExpressionVertexColor,-440,-220)
        assert lib.connect_material_property(vc,'',u.MaterialProperty.MP_BASE_COLOR)
        for key,row,val in [(u.MaterialProperty.MP_ROUGHNESS,80,.53),(u.MaterialProperty.MP_METALLIC,250,.18)]:
            expr=lib.create_material_expression(mat,u.MaterialExpressionConstant,-320,row)
            props(expr,r=val)
            assert lib.connect_material_property(expr,'',key)
        for usage in (u.MaterialUsage.MATUSAGE_SKELETAL_MESH,u.MaterialUsage.MATUSAGE_MORPH_TARGETS):
            lib.set_material_usage(mat,usage)
        lib.recompile_material(mat)
        assert get(mat,'used_with_skeletal_mesh') and get(mat,'used_with_morph_targets')
        save(mat,trim)
        record(dict(name=trim))
    else:
        mat=load(trim)
        assert get(mat,'used_with_skeletal_mesh') and get(mat,'used_with_morph_targets')
        for p in selected:
            assert links[p][-1]==master
            assert (lab/'backup-import'/(p[6:]+'.uasset')).exists()
        for p in selected:
            obj=load(p)
            lib.set_material_instance_parent(obj,mat)
            lib.update_material_instance(obj)
            assert chain(p)==[trim]
            save(obj,p)
        record(dict(paths=selected))
if job=='verify':
    has_trim=u.EditorAssetLibrary.does_asset_exist(trim)
    for p,v in links.items():
        if has_trim and p.endswith('/Trim'):assert v==[trim]
        else:assert len(v)==2 and v[0].startswith(dst+'/') and v[1]==master
    assert get(load(master),'used_with_morph_targets') and get(load(master),'used_with_skeletal_mesh')
    report={}
    for case in cases:
        m=mesh(case)
        slots=[get(v,'material_interface').get_path_name().split('.')[0] for v in get(m,'materials')]
        assert all(p.startswith(base+'/'+case+'/') and p in links for p in slots)
        assert len(slots)==(7 if case.startswith('R02') else 8)
        assert len(m.get_all_morph_target_names())==51
        report[case]=dict(skeleton=get(m,'skeleton').get_path_name(),slots=slots,morphs=len(m.get_all_morph_target_names()))
    assert len(set(m['skeleton'] for m in report.values()))==10
    record(report)
