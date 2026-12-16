"""Только после явного согласия владельца на edit тестового графа."""

from dsl import *
import uuid

mode = sys.argv[2]
assert mode in ("slow", "restore") and sys.argv[3] == "--approved-gait-only"
p, k = clients()
original = (w / "build/applied.dsl").read_text()
needle = "(transition `Walk` `Run` :`CrossfadeDuration` 0.18"
assert original.count(needle) == 1
slow = original.replace(needle, needle[:-4] + "0.6")
before, after, value = (
    (original, slow, 0.6) if mode == "slow" else (slow, original, 0.18)
)
assert py("editor()\ndirty()") == "[]"
assert dsl("Read", assetPath=path)["returnValue"]["dsl"] == before
revision = json.loads(k.call("read_blueprint", blueprint=path, mode="overview"))[
    "data"
]["asset_revision"]
label = "Gait" + uuid.uuid4().hex[:12]
print(label, flush=True)


def cmd(x):
    py(
        "u.SystemLibrary.execute_console_command(editor(),"
        + repr("KismetAI.Authority." + x)
        + ")"
    )


try:
    cmd("Grant mcp edit " + path + " " + label)
    reply = k.call(
        "manage_state_machine",
        blueprint=path,
        expected_revision=revision,
        state_machine="AnimGraph/Locomotion",
        operations=[
            {
                "action": "set_transition_properties",
                "from": "Walk",
                "to": "Run",
                "crossfade_duration": value,
            }
        ],
    )
finally:
    cmd("Revoke " + label)
(r / (label + ".json")).write_text(reply)
print(reply[:750])
current = dsl("Read", assetPath=path)["returnValue"]["dsl"]
(r / (label + ".dsl")).write_text(current)
assert json.loads(reply)["success"] and current == after, current[-500:]
print(
    py("""editor()
a=u.load_asset(base+"/ABP_Gait")
if dirty():
    assert dirty()==[base+"/ABP_Gait"]
    assert u.EditorAssetLibrary.save_loaded_asset(a,False)
dirty()""")
)
