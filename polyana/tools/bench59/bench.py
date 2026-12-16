from client import *
import sys
mode,op=sys.argv[1:3]
if mode not in ("pcg","Base","PinWright","KismetAI"):raise ValueError(mode)
if mode=="pcg" and op not in ("pcg","quit"):raise ValueError(op)
base=Client(mode,8000)
def py(s):
    print(base.py("import unreal as u\n"+s))
if op=="fixture":
    py("""import os
from pathlib import Path
assert Path(u.Paths.get_project_file_path()).samefile(os.environ["BENCH_PROJECT"])
assert u.SystemLibrary.get_engine_version().startswith("5.9.")
path="/Game/Bench/BP_ForestWind"
assert not u.EditorAssetLibrary.does_asset_exist(path)
f=u.BlueprintFactory()
f.set_editor_property("parent_class",u.Actor)
bp=u.AssetToolsHelpers.get_asset_tools().create_asset("BP_ForestWind","/Game/Bench",u.Blueprint,f)
assert bp.get_path_name()==path+".BP_ForestWind"
assert u.EditorAssetLibrary.save_loaded_asset(bp)
print(bp.get_path_name(),[x for x in dir(u.BlueprintToolset) if "variable" in x or "compile" in x])""")
elif op=="check":
    py("""bp=u.EditorAssetLibrary.load_asset("/Game/Bench/BP_ForestWind")
print(bp.get_path_name(),u.BlueprintToolset.compile_blueprint(bp))
c=u.get_default_object(bp.generated_class())
print("WindActive",c.get_editor_property("WindActive"))
print("game",u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world())""")
elif op=="quit":
    py("""import os
from pathlib import Path
assert Path(u.Paths.get_project_file_path()).samefile(os.environ["BENCH_PROJECT"])
assert os.environ["BENCH_ID"]=="""+repr(sys.argv[3])+"""
u.SystemLibrary.quit_editor()""")
elif op=="pcg":
    py("import runpy\nctx_bench=runpy.run_path("+repr(str(d/"pcg.py"))+")")
elif op=="call":
    c=connect(mode)
    t=time.perf_counter()
    resp=c.call(sys.argv[3],**json.loads(sys.argv[4]))
    print(round(time.perf_counter()-t,3),resp[:1800])
