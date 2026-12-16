import unreal as u, os
from pathlib import Path
p=Path(u.Paths.get_project_file_path()).resolve()
if not p.samefile(os.environ["BENCH_PROJECT"]) or not u.SystemLibrary.get_engine_version().startswith("5.9."):raise RuntimeError("wrong project")
bp=u.EditorAssetLibrary.load_asset("/Game/Bench/BP_ForestWind")
assert bp.get_path_name()=="/Game/Bench/BP_ForestWind.BP_ForestWind"
v=u.get_default_object(bp.generated_class()).get_editor_property("WindActive")
assert type(v) is bool
u.log("BENCH_OK "+os.environ["BENCH_ID"]+" WindActive="+str(v))
