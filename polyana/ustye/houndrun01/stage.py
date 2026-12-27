"""An isolated Godot 4.8 stage, with the original 60 Hz import profile."""

from pathlib import Path
import sys

HERE = Path(__file__).parent.resolve()
MC = HERE.parent / "workshop/mocap01"
sys.path.insert(0, str(MC))
import engine


def setup(root, archive, trial):
    stand = root / "Stand"
    for exe in ["Godot_v4.8-stable_win64.exe", "Godot_v4.8-stable_win64_console.exe"]:
        engine.copy(archive / "40-stage/godot" / exe, root / "godot" / exe)
    (root / "godot/_sc_").touch()
    for name in ["hound.gd", "contact.gdshader", "QA/poses.gd"]:
        engine.copy(HERE.parent / "hound01/40-stage/Stand" / name, stand / name)
    for name in ["Hound", "Original"]:
        profile = name + ".glb.import"
        engine.copy(archive / "40-stage/Stand/Hound" / profile, stand / "Hound" / profile)
    for name in ["Hound.glb", "motion.json"]:
        engine.copy(trial / name, stand / "Hound" / name)
    engine.copy(archive / "v02/Hound.glb", stand / "Hound/Original.glb", engine.MODEL)
    engine.copy(
        archive / "v02/motion.json",
        stand / "Hound/before.json",
        "3ae622e0a8d1835ee03305f0d985c3a2a4220189d6524b563ba392bc226c201a",
    )
    for resource in ["studio.gd", "floor.gdshader", "ghost.gdshader", "ink.gd", "lab.tscn"]:
        engine.copy(MC / "stand" / resource, stand / resource)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "setup":
        setup(root, Path(sys.argv[3]), Path(sys.argv[4]))
        print("STAGED", root)
    else:
        engine.HERE = HERE
        engine.main()
