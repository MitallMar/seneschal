"""Run from the repository. Prepare scripts in a fresh, separately verified Curve lab."""

from pathlib import Path
import sys

src = Path(__file__).parent
rig = src.parent / "rig01"
prev = src.parent / "slim01"
w = Path(sys.argv[1]).resolve()
v = sys.argv[2]
assert (
    w.parent == Path("C:/Polyana/_work")
    and w.name.startswith("Anna_Curve")
    and w.name.isidentifier()
    and v.isalnum()
)


def read(p):
    return p.read_text(encoding="utf-8-sig")


def put(n, s):
    with (w / (n + ".py")).open("x", encoding="utf-8") as file:
        file.write(s)


def repl(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


m = read(rig / "morph.py").split("for mesh in (u.load_asset")[0]
m = repl(
    m,
    "v = delta(p, name)",
    """if name!="AnnaBustE":
            old,shift=lookup[str(i)]
            assert (p-u.Vector(*old)).length()<0.001
            v=u.Vector(*shift)
        else:
            v=delta(p,name)""",
)
put(
    "fit" + v,
    m
    + f"""
import json
for part,mesh in [('Coat',u.load_asset('/Game/Wardrobe/OutfitC')),('Body',body.get_skinned_asset())]:
    if 'Slimt8' not in map(str,mesh.get_all_morph_target_names()):
        lookup=json.loads((w/(part+'_t8.json')).read_text())
        morph(mesh,"AnnaBustE")
        morph(mesh,"Slimt8")
    for n in "TU":
        lookup=json.loads((w/(part+'_{v}'+n+'.json')).read_text())
        morph(mesh,"Curve{v}"+n)
""",
)
for n in "TU":
    script = (
        read(prev / "mapping.py")
        .replace('"t8/E.npz", "t8/S.npz"', f'"t8/S.npz", "{v}/{n}.npz"')
        .replace("_t8.json", "_" + v + n + ".json")
    )
    assert v + "/" + n + ".npz" in script
    put("map" + v + n, script)
seq = read(rig / "series.py")
seq = repl(
    seq,
    'mesh.set_morph_target("AnnaWaistE", waist)',
    f"""mesh.set_morph_target("Slimt8",1)
            for letter in "TU":
                mesh.set_morph_target("Curve{v}"+letter, float(label==letter))""",
)
seq = repl(
    seq,
    "bust=[c.get_morph_target",
    f"""curves=[[c.get_morph_target(k) for k in ("Slimt8","Curve{v}T","Curve{v}U")] for c in (body,coat)],
            bust=[c.get_morph_target""",
)
seq = repl(
    seq,
    '(-90, "side", 427, 591),',
    """(-90, "side", 427, 591), (90,"left",427,591), (180,"back",427,591),
            (-53,"shape",232,616), (0,"body",225,616), (-90,"line",225,616),""",
)
seq = repl(seq, '("close", -37, 162, 655)', '("close", 148, 458, 591)')
put("views" + v, seq)
for run, labels, count in [
    ("form", "STUR", 0),
    ("startS", "S", 45),
    ("midT", "T", 45),
    ("fullU", "U", 45),
]:
    put(
        run + v,
        f'''probe="M_Sleeves"
configs={[(3, n, 1, 0) for n in labels]}
count={count}
run="{run + v}"
exec((w/"views{v}.py").read_text(encoding="utf-8"))
''',
    )
