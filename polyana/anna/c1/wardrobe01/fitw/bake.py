"""Run once in the staged editor, after the CutW2 trial."""
import json
prefix='/Game/Wardrobe/'
dest=prefix+'OutfitW'
guard(Path("C:/Polyana/00/03_Codex/Anna_C1/UE59_FigureW/AnnaC1.uproject"),w/"Copy/AnnaC1.uproject","5.9","/Game/Wardrobe",[dest,prefix+'M_Sleeves',prefix+'M_TravelWeave'])
assert not u.EditorAssetLibrary.does_asset_exist(dest)
source=u.load_asset(prefix+'OutfitC')
mesh=u.AssetToolsHelpers.get_asset_tools().duplicate_asset('OutfitW','/Game/Wardrobe',source)
assert mesh.get_path_name()==dest+'.OutfitW'
sub=u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
sub.remove_morph_targets(mesh,list(map(str,mesh.get_all_morph_target_names())))
assert not mesh.get_all_morph_target_names()
core=(w/'install.py').read_text(encoding='utf-8-sig').split('for part,')[0]
exec(core)
lib=u.GeometryScript_AssetUtils
def readmesh():
    dm,ok=lib.copy_mesh_from_skeletal_mesh(mesh,u.DynamicMesh(),u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    assert ok==u.GeometryScriptOutcomePins.SUCCESS
    return dm
dm=readmesh()
data=[json.loads((w/(n+'.json')).read_text()) for n in ['Coat_t8','Coat_a4T','v10','CutW2']]
points={}
for i in range(dm.get_num_vertex_i_ds()):
    p,valid=dm.get_vertex_position(i)
    if not valid:continue
    q=p+delta(p,"AnnaBustE")
    for d in data:
        old,shift=d[str(i)]
        assert (p-u.Vector(*old)).length()<.001
        v=u.Vector(*shift)
        if v.length()>.001:q=q+v
    _,ok=dm.set_vertex_position(i,q,True)
    assert ok
    points[str(i)]=list(q.to_tuple())
dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
opt=u.GeometryScriptCopyMeshToAssetOptions()
opt.use_original_vertex_order=True
opt.enable_recompute_tangents=True
_,ok=lib.copy_mesh_to_skeletal_mesh(dm,mesh,opt,u.GeometryScriptMeshWriteLOD())
assert ok==u.GeometryScriptOutcomePins.SUCCESS and mesh.skeleton==body.get_skinned_asset().skeleton
test=readmesh()
print("BAKED",len(points),test.get_num_vertex_i_ds())
check=max((test.get_vertex_position(int(k))[0]-u.Vector(*p)).length() for k,p in points.items())
print("BAKE ERROR",check)
assert check<.001
for side in 'LR':
    table=json.loads((w/('v10'+side+'.json')).read_text())
    lookup={k:[p,table[k][1]] for k,p in points.items()}
    morph(mesh,"Fitv10"+side)
suit,=[a for a in tools.get_all_level_actors() if a.get_actor_label()=='Travel']
part=suit.get_component_by_class(u.SkeletalMeshComponent)
mats=mesh.get_editor_property('materials')
assert len(mats)==1
slot=mats[0].copy()
slot.set_editor_property('material_interface',part.get_material(0))
mats[0]=slot
mesh.set_editor_property('materials',mats)
part.set_skeletal_mesh_asset(mesh)
part.set_leader_pose_component(body,True,False)
print("OUTFIT READY",mesh,mesh.get_all_morph_target_names())
