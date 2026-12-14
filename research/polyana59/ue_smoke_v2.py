"""Read-only Unreal commandlet. Run via run_checks.py in the local audit folder."""
import unreal as ue
import os,json,sys,importlib.util
from pathlib import Path
project=Path(os.environ['POLYANA_EXPECTED'])
actual=Path(ue.Paths.get_project_file_path()).resolve()
if not actual.samefile(project) or not ue.SystemLibrary.get_engine_version().startswith('5.9.'):
    raise RuntimeError('Unexpected project or editor')
out=Path(os.environ['POLYANA_REPORT'])
report=dict(project=str(actual),engine=ue.SystemLibrary.get_engine_version(),assets={},maps={})
def record():
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
record()
reg=ue.AssetRegistryHelpers.get_asset_registry()
reg.search_all_assets(True)
reg.wait_for_completion()
all_assets=reg.get_assets_by_path('/Game',recursive=True)
packages={str(x.package_name) for x in all_assets}
report['packages']=len(packages)
opts=ue.AssetRegistryDependencyOptions()
for name in ['include_soft_package_references','include_hard_management_references','include_soft_management_references','include_searchable_names']:
    opts.set_editor_property(name,False)
opts.set_editor_property('include_hard_package_references',True)
missing={}
for package in sorted(packages):
    for dep in reg.get_dependencies(package,opts) or []:
        dep=str(dep)
        if dep.startswith('/Game/') and dep not in packages and not reg.get_assets_by_package_name(dep):
            base=project.parent/'Content'/dep[6:]
            if not any(base.with_suffix(ext).is_file() for ext in ('.uasset','.umap')):
                missing.setdefault(dep,[]).append(package)
report['missing_hard']=missing
record()
if project.name=='Polyana.uproject':
    maps=sorted('/Game/'+p.relative_to(project.parent/'Content').with_suffix('').as_posix()
                for p in (project.parent/'Content').rglob('*.umap'))
    if len(maps)!=7 or not set(maps).issubset(packages):
        raise RuntimeError('Unexpected map list')
    assets=['/Game/Polyana/Maps/L_TerrainTest_HLOD0_Instancing','/Game/Polyana/Props/Standard/CA_Std_Banner','/Game/Polyana/Props/Tent/CA_Tent','/Game/Polyana/Props/Tent2/CA_Tent2','/Game/Polyana/Cinematics/Bucket01/LS_WaterOnly','/Game/Polyana/Cinematics/Bucket01/GC_BucketImpact']
    for name in ['gf_tick','gf_sw_bucket']:
        spec=importlib.util.find_spec(name)
        report[name]=spec.origin if spec else None
    report['hook_import']= 'gf_tick' in sys.modules
else:
    maps=['/Game/Tests/L_Anna_C1']
    assets={'UE59_Lips05':['/Game/Anna/Lips/Gaze_Anim'],'UE59_HairPhysics':['/Game/Anna/HairE/AnnaE']}.get(project.parent.name,[])
for asset in assets:
    obj=ue.load_asset(asset)
    report['assets'][asset]=obj.get_class().get_name() if obj else None
    record()
for m in maps:
    world=ue.EditorLoadingAndSavingUtils.load_map(m)
    report['maps'][m]=world.get_path_name() if world else None
    record()
if not all(report['assets'].values()) or not all(v and v.startswith(k+'.') for k,v in report['maps'].items()):
    raise RuntimeError('Could not load asset or world')
if project.name=='Polyana.uproject':
    if not report['hook_import'] or not Path(report['gf_tick']).samefile(project.parent.parent/'Polyana/Saved/scripts/gf_tick.py') or not Path(report['gf_sw_bucket']).samefile(project.parent/'Content/Python/gf_sw_bucket.py'):
        raise RuntimeError('Incorrect script resolution')
report['complete']=True
record()
ue.log('POLYANA_CHECK_COMPLETE')
