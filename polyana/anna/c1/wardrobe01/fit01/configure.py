"""Generate controlled UE 5.9 captures on an isolated copy from the existing rig setup."""

import sys
from pathlib import Path

src = Path(__file__).resolve().parent
rig = src.parent / "rig01"
w = Path(sys.argv[1]).resolve()
assert (
    w.parent == Path("C:/Polyana/_work")
    and w.name.startswith("Anna_Fit")
    and w.name.isidentifier()
)
seq = (rig / "series.py").read_text(encoding="utf-8-sig")


def replace(old, new):
    global seq
    assert seq.count(old) == 1, old
    seq = seq.replace(old, new)


replace(
    'mesh.set_morph_target("AnnaWaistE", waist)',
    """mesh.set_morph_target("Slimt8",1)
            mesh.set_morph_target("Curvea4T",1)
        for key in corrections:
            coat.set_morph_target(key,1)""",
)
replace(
    "bust=[c.get_morph_target",
    """tailor=[coat.get_morph_target(k) for k in corrections],
            curves=[[c.get_morph_target(k) for k in ("Slimt8","Curvea4T")] for c in (body,coat)],
            bust=[c.get_morph_target""",
)
replace(
    'if name.endswith("front") or name.startswith("walk"):',
    'if name.endswith("front") or name.startswith(("walk","run")):',
)
replace('[(body, "b"), (face, "f")]', '[(body,"b"),(face,"f"),(coat,"g")]')
seq = (
    seq.split('            (-36, "neck"')[0]
    + """            (180,"back",427,591),
            (-43,"waist",192,607),
            (136,"belt",195,605),
            (-44,"feet",184,535),
        ]:
            yield from view(angle,d,z)
            yield from photo(label+n)
    for c,n in [(face,"Anna/Lips/Gaze_Anim"),(body,"BenchAnna/WalkStable")]:
        anim=u.load_asset("/Game/"+n)
        assert anim.get_editor_property("skeleton")==c.get_skinned_asset().skeleton
        c.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        c.set_animation(anim)
        c.set_position(0,False)
    for label,angle,dist,z,num in [
        ("walk",-34,458,591,45),("rear",148,458,591,45),
        ("run",-39,458,591,53),("jog",142,458,591,53),
        ("hand",-39,208,610,53),("hem",140,210,595,45)
    ]:
        if label in ("run","hem"):
            clip="MF_Unarmed_Jog_Fwd" if label=="run" else "WalkStable"
            anim=u.load_asset("/Game/BenchAnna/"+clip)
            body.set_animation(anim)
        yield from view(angle,dist,z)
        body.set_position(0,False)
        face.set_position(10.5,False)
        yield from wait(70)
        for i in range(num) if not pilot else [0,7,21]:
            body.set_position(i/30,False)
            face.set_position(10.5+i/30,False)
            yield from wait(1)
            yield from photo(label+"%03d"%i)
    console("anna.Shape 0")"""
    + seq.split('    console("anna.Shape 0")')[1]
)
replace(
    "    def photo(name):",
    """    def drape():
        if not corrections:return
        for side in ['l','r']:
            delta=body.get_socket_location('calf_'+side)-body.get_socket_location('thigh_'+side)
            t=min(1.,max(0.,(delta.y-16.)/18.))
            coat.set_morph_target(corrections[0]+side.upper(),t*t*(3-2*t))
    def photo(name):""",
)
replace(
    "tailor=[coat.get_morph_target",
    'drape=[coat.get_morph_target(corrections[0]+v) for v in "LR"] if corrections else [0,0],\n            tailor=[coat.get_morph_target',
)
replace(
    '            yield from photo(label+"%03d"%i)',
    """            drape()
            yield from wait(1)
            yield from photo(label+"%03d"%i)""",
)


def put(name, code):
    with (w / (name + ".py")).open("x", encoding="utf-8") as file:
        file.write(code)


put("motion2", seq)
for name in sys.argv[2:]:
    assert name.isalnum()
    put(
        name + "move",
        f'''probe="M_Sleeves"
configs=[({3 if name == "control" else 15},"T",1,0)]
run="{name}"
pilot={name.startswith("pilot")}
corrections={[] if name in ["pilot", "before", "control"] else ["Fit" + name]}
exec((w/"motion2.py").read_text(encoding="utf-8"))
''',
    )
