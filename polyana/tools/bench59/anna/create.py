from remote import *

p, k = clients()
ins, call = control.forest.connect()
print([x[:120] for x in call("list_toolsets").splitlines() if "anim" in x.lower()][:16])
path = "/Game/BenchAnna/ABP_Gait"
assert py(
    "editor()\nnot dirty() and not u.EditorAssetLibrary.does_asset_exist(base+'/ABP_Gait')"
) in ["True", "true"]
pin(
    p,
    "animation.authoring.create_anim_blueprint",
    path="/Game/BenchAnna",
    name="ABP_Gait",
    skeletonPath="/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel",
)
print(k.call("read_blueprint", blueprint=path, mode="overview")[:600])
pin(
    p,
    "blueprint.add_variable",
    path=path,
    variableName="GaitSpeed",
    variableType="float",
    isPublic=True,
)
pin(p, "blueprint.compile", path=path)
