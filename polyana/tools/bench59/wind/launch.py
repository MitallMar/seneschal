import hashlib, json, shutil, subprocess as sp
from pathlib import Path

src = Path("C:/Polyana/Unreal/Forest59_1212")
root = Path(__file__).resolve().parent
dst = root / "Copy"
bench = Path("C:/Polyana/Tools/Bench59")
engine = Path.home() / "Epic Games/UE_5.9/Engine/Binaries/Win64"


def manifest(base):
    paths = [base / "Polyana.uproject"]
    for folder in ("Config", "Content", "Plugins"):
        paths.extend(p for p in (base / folder).rglob("*") if p.is_file())
    return {
        p.relative_to(base).as_posix(): hashlib.file_digest(
            p.open("rb"), "sha256"
        ).hexdigest()
        for p in paths
    }


if __name__ == "__main__":
    assert not (root / "pid").exists() and not dst.exists()
    assert (
        b'"unrealeditor'
        not in sp.check_output(["tasklist", "/NH", "/FO", "CSV"]).lower()
    )
    assert " " not in str(root) and not (root / "flight.utrace").exists()
    dst.mkdir()
    original = manifest(src)
    (root / "original.json").write_text(json.dumps(original))
    for f in original:
        (dst / f).parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(src / f, dst / f)
    assert original == manifest(dst)
    shutil.copytree(
        src / "Saved/Config/WindowsEditor", dst / "Saved/Config/WindowsEditor"
    )
    shutil.copytree(
        bench / "PinWright/Plugins/PinWright",
        dst / "Plugins/PinWright",
        ignore=shutil.ignore_patterns("Intermediate", "*.pdb", ".git"),
    )
    for m in [
        engine / "UnrealEditor.modules",
        *(dst / "Plugins").glob("*/Binaries/Win64/UnrealEditor.modules"),
    ]:
        assert json.loads(m.read_text())["BuildId"] == "61469031"
    args = [
        engine / "UnrealEditor.exe",
        dst / "Polyana.uproject",
        "/Game/Polyana/Maps/L_TerrainTest",
        "-dx12",
        "-NoSplash",
        "-NoSound",
        "-NoThrottle",
        "-RenderOffscreen",
        "-unattended",
        "-NoP4",
        "-trace=cpu,frame,gpu,log,bookmark,loadtime",
        "-tracefile=" + (root / "flight.utrace").as_posix(),
        "-abslog=" + (root / "forest.log").as_posix(),
    ]
    proc = sp.Popen(
        args, creationflags=sp.CREATE_NO_WINDOW, stdout=sp.DEVNULL, stderr=sp.STDOUT
    )
    (root / "pid").write_text(str(proc.pid))
    print(proc.pid, len(original), flush=True)
    (root / "exit.txt").write_text(str(proc.wait()))
