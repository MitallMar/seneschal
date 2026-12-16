from dsl import *

p, k = clients()
print(
    py("""editor()
guard(["ABP_Epic"])
lib=u.EditorAssetLibrary
assert not dirty() and not lib.does_asset_exist(base+"/ABP_Epic")
bp=lib.duplicate_asset(base+"/ABP_Gait",base+"/ABP_Epic")
assert bp and lib.save_loaded_asset(bp,False)
dirty()""")
)
for asset in (path, "/Game/BenchAnna/ABP_Epic"):
    assert (
        dsl("Read", assetPath=asset)["returnValue"]["dsl"]
        == (w / "stride/stable.dsl").read_text()
    )
