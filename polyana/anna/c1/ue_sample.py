"""Экспорт только управляющих кривых штатных клипов для локальной проверки."""

import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if root.name != "UE59" or root.parent.name != "Anna_C1":
    raise RuntimeError("Test project only")
dest = root.parent / "cache/smooth"
dest.mkdir(exist_ok=True)
base = "/MetaHumanCharacter/Optional/Animation/TemplateAnimations/"
for name, src, start in [
    ("idle", "Technical_Loops/Idle/mhc_mh001_fmn_f_idle", 0),
    ("happy", "Expression_Loops/HappyA/mhc_mh002_fmn_f_facialloop_happy_f_s001", 5.3),
    ("blink", "Technical_Loops/FaceROM/mhc_mh001_fmn_rom_face", 16.13333333),
]:
    anim = u.load_asset(base + src)
    if name == "idle":
        print(
            "C1CHECK animation API",
            [v for v in dir(anim) if "controller" in v or "frame" in v],
        )
        print(
            "C1CHECK controller",
            [
                v
                for v in dir(u.AnimationDataController)
                if any(w in v for w in ("frame", "curve", "bracket"))
            ]
            if hasattr(u, "AnimationDataController")
            else "none",
        )
    lib = u.AnimationLibrary
    curves = lib.get_animation_curve_names(anim, u.RawCurveTrackTypes.RCT_FLOAT)
    d = {}
    for c in curves:
        label = str(c).lower()
        if not label.startswith("ctrl_expressions_"):
            continue
        times, values = lib.get_float_keys(anim, c)
        if times:
            d[label] = [list(times), list(values)]
    print("C1CHECK sample", name, len(curves), len(d))
    (dest / (name + ".json")).write_text(json.dumps({"curves": d, "start": start}))
