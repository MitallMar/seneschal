"""Проверка передачи двумерных материалов, макета интерфейса и четырёх вариантов куртки."""

import hashlib
import re
import zipfile

from action import clean_log, picture
from pairs import require


def interface(folder):
    proof = 'PROOF final=complete clicks=31 pages=["map", "bag", "hero"] cashQ=16 errors=[]'
    state = 'RESULT completed=79 checks=3950 events={ "sister": 22, "light": 9, "": 48 } fails=[]'
    tests = {"layout": "RESULT layouts=551 issues=0", "state": state, "verify-clean-state": state,
             "packaged": proof, "release-A2186AEC": proof, "verify-clean-interface": proof,
             "final1280": "AUDIT 235 fails []", "final1920": "AUDIT 235 fails []"}
    logs = folder / "logs"
    captures = []
    for name, result in tests.items():
        text = clean_log(logs / (name + ".log"))
        require(text.splitlines()[-1:] == [result] and text.splitlines().count(result) == 1,
                f"{name} · итог интерфейса")
        require(clean_log(logs / (name + "-out.log")) == text
                and not (logs / (name + "-err.log")).read_text(encoding="utf-8-sig").strip(),
                f"{name} · потоки вывода")
        if name.startswith("final"):
            size = (1280, 720) if name == "final1280" else (1920, 1080)
            frames = folder / "frames" / name
            paths = {p.stem: p for p in frames.glob("*.png")}
            shots = re.findall(r"^FRAME (\S+) \((\d+), (\d+)\) (.+)$", text, re.M)
            require(len(shots) == len(paths) == 39 and {s[0] for s in shots} == paths.keys(),
                    f"{name} · кадры")
            for shot, width, height, _ in shots:
                require((int(width), int(height)) == size, f"{name} · разрешение журнала")
                picture(paths[shot], size)
            require(text.splitlines().count("FREE path decisions 14") == 1, f"{name} · основной путь")
            captures.append([(s[0], s[3]) for s in shots])
    require(captures[0] == captures[1], "разные состояния при изменении окна")
    with (folder / "DolyaUI01.exe").open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() ==
                "a2186aec10e3662b52faeb5f191a69536183d53998c85002ba1ec7fd65e39d39", "сборка интерфейса")
    return {"logs": len(tests), "states": len(captures[0]), "png": sum(map(len, captures))}


def art(folder, root):
    source, target = folder / "Surface01", root / "Action01/release-project/ui"
    for name in ("ustye", "lift", "smith", "inn", "hire", "home"):
        path = (source if name == "ustye" else source / "signs") / (name + ".png")
        picture(path, (1672, 941) if name == "ustye" else (80, 80))
        require(path.read_bytes() == (target / path.name).read_bytes(), f"площадь · {name}")
    quilt = folder / "Tripo02/Quilted"
    files = {"dye.gdshader", "project.godot", "check.gd", "Wardrobe/Jacket.res"}
    maps = {"fabric", "ridges", "surface"}
    files.update(f"Wardrobe/{texture}.res" for texture in maps)
    for pattern, color in enumerate(("Ochre", "Madder", "Moss", "Indigo")):
        files.update(f"Wardrobe/{color}.{ext}" for ext in ("tscn", "tres"))
        scene = (quilt / f"Wardrobe/{color}.tscn").read_text(encoding="utf-8-sig")
        material = (quilt / f"Wardrobe/{color}.tres").read_text(encoding="utf-8-sig")

        def links(text):
            ids = {key: value for value, key in re.findall(r'path="res://([^"]+)" id="([^"]+)"', text)}
            return {field: ids[key] for field, key in
                    re.findall(r'^([\w/]+) = ExtResource\("([^"]+)"\)$', text, re.M)}

        require(links(scene) == {"mesh": "Wardrobe/Jacket.res", "material_override": f"Wardrobe/{color}.tres"},
                f"{color} · сетка или материал")
        textures = {"shader_parameter/" + k: f"Wardrobe/{k}.res" for k in maps}
        require(links(material) == dict(textures, shader="dye.gdshader") and
                re.findall(r"^shader_parameter/pattern = (\d+)$", material, re.M) == [str(pattern)],
                f"{color} · карты или отделка")
    # Read known names only. look.gd is a local viewer outside the delivered ZIP.
    with zipfile.ZipFile(quilt.with_suffix(".zip")) as package:
        require(sorted(package.namelist()) == sorted(files), "состав комплекта куртки")
        for name in sorted(files):
            path = quilt / name
            require(0 < package.getinfo(name).file_size == path.stat().st_size
                    and package.read(name) == path.read_bytes(), f"куртка · {name}")
    return {"surface_files": 6, "finishes": 4, "packed_files": len(files)}
