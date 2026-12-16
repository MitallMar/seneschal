from dsl import *

p, k = clients()
assert py("editor()\ndirty()") == "[]"
old = dsl("Read", assetPath=path)["returnValue"]["dsl"]
stable = (r / "stable.json").is_file()
assert old == (w / ("stride/walk.dsl" if stable else "build/applied.dsl")).read_text()
doc = old.replace(
    "MF_Unarmed_Walk_Fwd.MF_Unarmed_Walk_Fwd",
    "Walk120.Walk120 :`PlayRate` (/ (`self.GaitSpeed`) 180.0)",
)
if stable:
    doc = old.replace("Walk120.Walk120", "WalkStable.WalkStable")
assert doc != old
res = dsl("Write", assetPath=path, dsl=doc)
print(str(res)[:1050])
applied = dsl("Read", assetPath=path)["returnValue"]["dsl"]
assert ("WalkStable" if stable else "Walk120") in applied and "PlayRate" in applied
(r / ("stable.dsl" if stable else "walk.dsl")).write_text(applied)
c = pin(p, "blueprint.compile", path=path)
assert c.get("compiled") and not c["errors"]
print(
    py("""editor()
a=u.load_asset(base+"/ABP_Gait")
assert a.get_path_name()==base+"/ABP_Gait.ABP_Gait"
assert u.EditorAssetLibrary.save_loaded_asset(a,False)
dirty()""")
)
