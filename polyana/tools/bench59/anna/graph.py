from dsl import *

p, k = clients()
assert json.loads(py("editor()\ndirty()")) in [[], [path]]


def make():
    lines = [
        "(animgraph `AnimGraph` (bind Loco (`StateMachine` :`Machine` `Locomotion`)) (bind Output (`Root` :`Result` Loco)))",
        "(statemachine `Locomotion` (entry `Idle`)",
    ]
    for i, (label, clip) in enumerate(
        zip(
            ["Idle", "Walk", "Run"],
            ["MM_Idle", "MF_Unarmed_Walk_Fwd", "MF_Unarmed_Jog_Fwd"],
        )
    ):
        lines.append(
            f'(state `{label}` :!pos [{i * 360} 0] (bind Clip (`SequencePlayer` :`Sequence` "/Game/BenchAnna/{clip}.{clip}" :`bLoopAnimation` true)) (bind Out (`StateResult` :`Result` Clip)))'
        )
    for a, z, op, v in [
        ("Idle", "Walk", ">", 15),
        ("Walk", "Run", ">", 260),
        ("Run", "Walk", "<", 220),
        ("Walk", "Idle", "<", 8),
    ]:
        lines.append(
            f"(transition `{a}` `{z}` :`CrossfadeDuration` 0.18 (rule ({op} (`self.GaitSpeed`) {v}.0)))"
        )
    return "\n".join(lines) + ")"


doc = make()
old = dsl("Read", assetPath=path)["returnValue"]["dsl"]
assert "statemachine" not in old
res = dsl("Write", assetPath=path, dsl=doc)
print(str(res)[:1000])
text = dsl("Read", assetPath=path)["returnValue"]["dsl"]
(r / "applied.dsl").write_text(text)
assert text.count("(transition ") == 4 and text.count("(state ") == 3
c = pin(p, "blueprint.compile", path=path)
assert c.get("compiled") and not c["errors"]
print(
    py("""editor()
a=u.load_asset(base+"/ABP_Gait")
assert a.get_path_name()==base+"/ABP_Gait.ABP_Gait"
assert u.EditorAssetLibrary.save_loaded_asset(a,False)
dirty()""")
)
