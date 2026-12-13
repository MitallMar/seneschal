"""Собирает отдельный проект по ссылкам в пакетах. Повторную запись запрещаем."""

from pathlib import Path
import json, shutil, hashlib, re

src = Path("C:/Polyana/Unreal/Forest59_1212")
lab = src.parent / "Grass59_1312"
work = Path("C:/Polyana/_work/Grass59_1312")
root = "Fab/Megascans/Plants/Swamp_Grass_tefocd1r/High/tefocd1r_tier_1/StaticMeshes"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


if __name__ == "__main__":
    groups = json.loads((work / "forest.json").read_text())["groups"]
    todo = {root + "/SM_tefocd1r_Var" + v for v in "ACDEH"}
    assert {g["mesh"][6:].split(".")[0] for g in groups} == todo
    assert len(groups) == 500 and sum(len(g["rows"]) for g in groups) == 31783
    hashes = {}
    while todo:
        key = todo.pop()
        if key in hashes:
            continue
        assert key.startswith("Fab/")
        p = src / "Content" / (key + ".uasset")
        hashes[key] = sha(p)
        todo.update(
            x.decode()
            for x in re.findall(rb"/Game/([a-zA-Z0-9_/-]+)(?=[.\x00])", p.read_bytes())
        )
    lab.mkdir()
    for key, h in hashes.items():
        p = Path("Content") / (key + ".uasset")
        (lab / p).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src / p, lab / p)
        assert not (src / p).samefile(lab / p) and sha(lab / p) == h
    (work / "packages.json").write_text(json.dumps(hashes, indent=2))
    plugins = [
        "PythonScriptPlugin",
        "EditorScriptingUtilities",
        "ModelContextProtocol",
        "AllToolsets",
    ]
    (lab / "GrassLab.uproject").write_text(
        json.dumps(
            dict(
                FileVersion=3,
                EngineAssociation="5.9",
                Plugins=[dict(Name=p, Enabled=True) for p in plugins],
            ),
            indent=2,
        )
    )
    (lab / "Config").mkdir()
    ini = (src / "Config/DefaultEngine.ini").read_text(encoding="utf-8-sig")
    settings = ini[
        ini.index("[/Script/Engine.RendererSettings]") : ini.index(
            "[/Script/LinuxTargetPlatform"
        )
    ]
    (lab / "Config/DefaultEngine.ini").write_text(
        """[/Script/EngineSettings.GameMapsSettings]
EditorStartupMap=/Engine/Maps/Entry.Entry
GameDefaultMap=/Engine/Maps/Entry.Entry
GlobalDefaultGameMode=/Script/Engine.GameModeBase

"""
        + settings
    )
    print(len(hashes), "packages checked", sha(work / "forest.json"))
