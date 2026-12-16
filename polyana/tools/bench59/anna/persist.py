from dsl import *

assert py("editor()\ndirty()") in ("[]", '["/Game/BenchAnna/ABP_Gait"]')
assert (
    dsl("Read", assetPath=path)["returnValue"]["dsl"]
    == (w / "build/applied.dsl").read_text()
)
print(
    py("""editor()
a=u.load_asset(base+"/ABP_Gait")
assert a.get_path_name()==base+"/ABP_Gait.ABP_Gait"
assert u.EditorAssetLibrary.save_loaded_asset(a,False)
dirty()""")
)
