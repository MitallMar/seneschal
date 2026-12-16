from dsl import *

print(py("editor()\ndirty()"))
assert (
    dsl("Read", assetPath=path)["returnValue"]["dsl"]
    == (w / "build/applied.dsl").read_text()
)
print("DSL identical after restart", py("editor()\ndirty()"))
p, k = clients()
for what, toolname, kw in [
    ("overview", "read_blueprint", dict(blueprint=path, mode="overview")),
    (
        "states",
        "manage_state_machine",
        dict(
            blueprint=path,
            state_machine="AnimGraph/Locomotion",
            operations=[dict(action="get")],
        ),
    ),
    (
        "rule",
        "read_blueprint",
        dict(blueprint=path, graph="AnimGraph/Locomotion/Walk->Run", mode="describe"),
    ),
]:
    s = k.call(toolname, **kw)
    (r / (what + ".json")).write_text(s)
    print(what, json.loads(s)["success"], py("editor()\ndirty()"))
obj = pin(p, "anim.decompile_agir", assetPath=path)
print("after PinWright", py("editor()\ndirty()"))
(r / "pin.json").write_text(json.dumps(obj))
