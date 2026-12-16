"""Prepare scripts only. The project copy and snapshots are separate operations."""

from pathlib import Path

src = Path(__file__).resolve().parent
rig = src.parent / "rig01"
w = Path("C:/Polyana/_work/Anna_Slim01_Rerun")


def get(name):
    return (rig / name).read_text(encoding="utf-8-sig")


def put(name, value):
    with (w / name).open("x", encoding="utf-8") as f:
        f.write(value)


def replace(text, a, b):
    if text.count(a) != 1:
        raise ValueError(f"Check rig01 scripts for {a}")
    return text.replace(a, b)


if __name__ == "__main__":
    w.mkdir()
    for name in (
        "start.ps1",
        "mcp.py",
        "node.py",
        "place.py",
        "quit.py",
        "check.py",
        "traits.py",
    ):
        put(
            name,
            get(name).replace("Anna_E01", w.name).replace("-AnnaE01", "-AnnaSlim01"),
        )
    for name in (
        "export",
        "shape",
        "read",
        "screen",
        "mapping",
        "verify",
        "plates",
        "step",
        "sections",
    ):
        put(name + ".py", (src / (name + ".py")).read_text(encoding="utf-8-sig"))
    put("preview.py", get("../preview.py"))
    m = get("morph.py").split("for mesh in (u.load_asset")[0]
    m = replace(
        m,
        "v = delta(p, name)",
        """if name=="Slimt8":
            old,shift=lookup[str(i)]
            assert (p-u.Vector(*old)).length()<0.001
            v=u.Vector(*shift)
        else:
            v=delta(p,name)""",
    )
    put(
        "fit.py",
        m
        + """
import json
for part,mesh in [('Coat',u.load_asset('/Game/Wardrobe/OutfitC')),('Body',body.get_skinned_asset())]:
    lookup=json.loads((w/(part+'_t8.json')).read_text())
    for key in ("AnnaBustE","Slimt8"):
        morph(mesh,key)
""",
    )
    seq = replace(get("series.py"), "AnnaWaistE", "Slimt8")
    seq = replace(
        seq,
        "bust=[c.get_morph_target",
        'slim=[c.get_morph_target("Slimt8") for c in (body,coat)],\n            bust=[c.get_morph_target',
    )
    put(
        "views.py",
        replace(
            seq,
            '(-90, "side", 427, 591),',
            '(-90, "side", 427, 591), (90,"left",427,591), (180,"back",427,591),',
        ),
    )
    for run, configs, count in [
        ("silhouettet8", [("E", 0), ("S", 1), ("R", 0)], 0),
        ("old", [("E", 0)], 45),
        ("thint8", [("S", 1)], 45),
    ]:
        put(
            run + ".py",
            f'''probe="M_Sleeves"
configs={[(3, n, 1, v) for n, v in configs]}
count={count}
run="{run}"
exec((w/"views.py").read_text(encoding="utf-8"))
''',
        )
    sleeves = (
        get("sleeves.py")
        .replace('"AE"', '"ES"')
        .replace("[594, 212], [628, 244]", "[594, 190], [628, 222]")
        .replace('"01Б   /   A", "Примерка E"', '"E   /   Было", "S   /   Примерка"')
    )
    put("sleeves.py", sleeves)
