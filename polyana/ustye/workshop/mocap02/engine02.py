"""Staging only in an isolated portable 4.8 project. Reuse 01's process checks."""

from pathlib import Path
import sys

HERE = Path(__file__).parent.resolve()
MC = HERE.parent / "mocap01"
sys.path.insert(0, str(MC))
import engine

PROFILES = {
    "Hound": engine.PROFILE,
    "Original": "b837b5b50067543e4c7cf0891b4a8128e833df4ed373cd408fe5818160a932b1",
}
VERSIONS = {
    "v10": ("Original", engine.MODEL, "3ae622e0a8d1835ee03305f0d985c3a2a4220189d6524b563ba392bc226c201a"),
    "v11": (
        "Hound",
        "0cffcb3217aa45bac86d3187fbe9ecee967ac48c00e6090d4afb55ae3e30df94",
        "17d6fdde95ee441f45eeabc484d55cb47d584589e8b831164472b88234c3a03b",
    ),
}


def setup(root, archive):
    stand = root / "Stand"
    for filename in ("Godot_v4.8-stable_win64.exe", "Godot_v4.8-stable_win64_console.exe"):
        engine.copy(archive / "40-stage/godot" / filename, root / "godot" / filename)
    (root / "godot/_sc_").touch()
    for version, (name, hg, hm) in VERSIONS.items():
        dest = stand / "Hound"
        profile = name + ".glb.import"
        engine.copy(archive / "40-stage/Stand/Hound" / profile, dest / profile, PROFILES[name])
        engine.copy(root / version / "Hound.glb", dest / (name + ".glb"), hg)
        engine.copy(root / version / "motion.json", dest / (version + ".json"), hm)
    for name in ("studio.gd", "lab.tscn", "floor.gdshader", "ghost.gdshader", "ink.gd"):
        engine.copy(MC / "stand" / name, stand / name)
    print("STAGE_OK")


if __name__ == "__main__":
    if sys.argv[2] == "setup":
        setup(Path(sys.argv[1]), Path(sys.argv[3]))
    else:
        if "--archive" in sys.argv:
            raise ValueError("Use setup before import")
        engine.HERE = HERE
        engine.main()
