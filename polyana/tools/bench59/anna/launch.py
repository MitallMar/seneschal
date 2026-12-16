import json, shutil, sys, subprocess as sp, uuid
from pathlib import Path

w = Path(__file__).resolve().parent
b = Path("C:/Polyana/Tools/Bench59")
engine = Path.home() / "Epic Games/UE_5.9/Engine/Binaries/Win64"
src = Path("C:/Polyana/00/03_Codex/Anna_C1/UE59_HairPhysics")
dst = w / "Copy"
project = dst / "AnnaC1.uproject"


def snapshot(op):
    sp.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-X",
            "utf8",
            Path.home() / ".codex/skills/character-experiment/scripts/snapshot.py",
            op,
            dst if op == "copy" else src,
            w / "original.json",
            *(
                ["AnnaC1.uproject", "Content", "Config", "Scripts"]
                if op == "record"
                else []
            ),
        ],
        check=True,
    )


def prepare():
    assert not dst.exists() and not (w / "original.json").exists()
    snapshot("record")
    dst.mkdir()
    for n in ("Content", "Config", "Scripts"):
        shutil.copytree(src / n, dst / n)
    shutil.copy2(src / project.name, project)
    snapshot("copy")
    p = json.loads(project.read_text())
    for name in ("ModelContextProtocol", "AllToolsets", "PinWright", "KismetAI"):
        p["Plugins"].append({"Name": name, "Enabled": True})
    project.write_text(json.dumps(p, indent=2))
    for name in ("PinWright", "KismetAI"):
        shutil.copytree(
            b / name / "Plugins" / name,
            dst / "Plugins" / name,
            ignore=shutil.ignore_patterns(".git", "Intermediate", "*.pdb"),
        )
    man = Path("C:/Polyana/Unreal/Forest59_1212/Content/Characters/Mannequins")
    for f in [
        "Meshes/SK_Mannequin",
        "Meshes/SKM_Quinn_Simple",
        "Meshes/SKM_Manny_Simple",
        "Rigs/PA_Mannequin",
        "Anims/Unarmed/MM_Idle",
        "Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd",
        "Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
    ]:
        target = dst / "Content/Characters/Mannequins" / (f + ".uasset")
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(man / (f + ".uasset"), target)
    for n in ("Materials", "Textures"):
        shutil.copytree(man / n, dst / "Content/Characters/Mannequins" / n)


if __name__ == "__main__":
    assert (
        b'"unrealeditor'
        not in sp.check_output(["tasklist", "/NH", "/FO", "CSV"]).lower()
    )
    assert sys.argv[1].isalnum() and not (w / sys.argv[1]).exists()
    if sys.argv[1] == "build":
        prepare()
    else:
        snapshot("verify")
    for m in [
        engine / "UnrealEditor.modules",
        *(dst / "Plugins").glob("*/Binaries/Win64/UnrealEditor.modules"),
    ]:
        assert json.loads(m.read_text())["BuildId"] == "61469031"
    r = w / sys.argv[1]
    r.mkdir()
    args = [
        engine / "UnrealEditor.exe",
        project,
        "/Game/Tests/L_Anna_C1",
        "-dx12",
        "-NoSound",
        "-NoSplash",
        "-NoP4",
        "-RenderOffscreen",
        "-NoThrottle",
        "-unattended",
        "-trace=cpu,frame,gpu,log,bookmark,loadtime,animation",
        "-tracefile=" + (r / "flight.utrace").as_posix(),
        "-abslog=" + (r / "ue.log").as_posix(),
    ]
    proc = sp.Popen(
        args, creationflags=sp.CREATE_NO_WINDOW, stdout=sp.DEVNULL, stderr=sp.STDOUT
    )
    (r / "pid").write_text(str(proc.pid))
    print(proc.pid, flush=True)
    (r / "exit.txt").write_text(str(proc.wait()))
