"""Package local results only. Registration and index updates use library.py separately."""

import argparse
import json
import zipfile
from pathlib import Path

from base import HERE, SCRIPTS, read, require, save, sha
from evaluate import audit
from profile_check import check
from room import TITLES, copy


def archive(target):
    equipment = SCRIPTS / "equipment"
    files = {
        p.name: p
        for p in HERE.iterdir()
        if p.is_file()
        and p.suffix in (".py", ".gd", ".godot", ".json", ".html", ".md", ".ps1", ".cjs")
    }
    for p in equipment.iterdir():
        if p.is_file() and p.suffix in (".py", ".json", ".gd", ".html"):
            files["scripts/equipment/" + p.name] = p
    files["scripts/workshop.py"] = SCRIPTS / "workshop.py"
    with zipfile.ZipFile(target, "x") as out:
        for name, path in sorted(files.items()):
            out.writestr(
                zipfile.ZipInfo(name), path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )
    with zipfile.ZipFile(target) as bundle:
        require(not bundle.testzip(), "damaged code archive")
        for name, path in files.items():
            require(bundle.read(name) == path.read_bytes(), name)
    return sha(target)


def materials(w, v):
    for src, name in [
        (HERE / "design.json", "recipe.json"),
        (HERE / "limits.json", "limits.json"),
        (w / "gaps08.json", "gaps.json"),
        (w / "icon04/EQ14.png", "EQ14.png"),
    ]:
        copy(src, v / name)
    save(v / "straight.json", check(w / "g08", w / "g04"))
    for name in TITLES:
        folder = v / "room" / name
        copy(w / "poses05" / name / "mirror.json", folder / "mirror.json")
        copy(w / "limits05" / name / "selection.json", folder / "selection.json")
        for k in ("bare", "boot"):
            src = w / "g08" / name / k
            dest = folder / k
            for n in ("recipe.json", "coat/steel.glb", "coat/steel_lod.glb"):
                require(sha(src / n) == sha(dest / Path(n).name), "model differs " + name + " " + k)
            for n in (
                "raw.sculta",
                "raw_lod.sculta",
                "raw.glb",
                "raw_lod.glb",
                "coat/edit.blend",
                "coat/special.glb",
                "coat/special_lod.glb",
                "links.json",
                "geometry.json",
                "reopen.json",
            ):
                copy(src / n, dest / Path(n).name)


def album(v):
    results = read(v / "results.json")
    cast = read(v / "room/cast.json")
    straight = read(v / "straight.json")
    data = {
        "cast": [{"key": row["key"], "title": row["title"], "cap": row["cap"]} for row in cast],
        "issues": sum(sum(r["source"]["hits"].values()) for r in results.values()),
        "body": sum(r[k]["cases"]["body"] for r in results.values() for k in ("boot", "bare")),
        "bow": max(v["final"]["max_mm"] for v in straight.values()),
    }
    require(
        data["body"] == 59472
        and all(
            not r[k]["hits"] and not r[k]["shoe_failures"]
            for r in results.values()
            for k in ("bare", "boot")
        ),
        "check collision report",
    )
    (v / "album.js").write_text("const album=" + json.dumps(data) + ";\n", encoding="utf-8")
    (v / "index.html").write_bytes((HERE / "index.html").read_bytes())


def entry(v, draft):
    files = []

    def add(key, role, label, rel):
        p = v / rel
        require(p.is_file(), str(p))
        files.append(
            {
                "slot": key,
                "role": role,
                "label": label,
                "path": p.relative_to(v.parents[1]).as_posix(),
            }
        )

    add("icon", "reference", "Иконка пары", "EQ14.png")
    add("code", "package", "Рецепт, общая библиотека, примерочная и контроль", "source.zip")
    add("design", "source", "Единый крой", "recipe.json")
    add("limits", "source", "Пробные пределы подвижности", "limits.json")
    add("cast", "source", "Фигуры, камеры и крепления", "room/cast.json")
    add("film", "movie", "Босиком и в сапогах", "motion.mp4")
    for slot, label, file in [
        ("proof", "Проверка", "REVIEW.md"),
        ("range", "Пределы и источники", "MOTION.md"),
        ("motion", "Контакты и углы", "results.json"),
        ("straight", "Геометрия ребра", "straight.json"),
        ("gaps", "Зазоры ремней", "gaps.json"),
        ("engine", "Сверка с Godot", "views.json"),
    ]:
        add(slot, "report", label, file)
    for i, (name, title) in enumerate(TITLES.items()):
        root = "room/" + name + "/"
        for key, label, path in [
            ("shoes", "Сапоги для проверки", "boots.glb"),
            ("bare_pose", "Клипы без обуви", "bare_motion.glb"),
            ("boot_pose", "Клипы в обуви", "boot_motion.glb"),
        ]:
            add(name + "_" + key, "model", title + " · " + label, root + path)
        for k in ("boot", "bare"):
            prefix = "" if name == "human_m" and k == "boot" else name + "_" + k + "_"
            subtitle = title + (" · в сапогах" if k == "boot" else " · босиком")
            for key, role, label, path in [
                ("glb", "model", "Подробно", "steel.glb"),
                ("lod", "model", "В походе", "steel_lod.glb"),
                ("master", "master", "Мастер", "edit.blend"),
                ("recipe", "source", "Выкройка", "recipe.json"),
                ("sculta", "source", "Sculta", "raw.sculta"),
                ("sculta_lod", "source", "Sculta в походе", "raw_lod.sculta"),
            ]:
                add(prefix + key, role, label + " · " + subtitle, root + k + "/" + path)
        add(
            name + "_pair",
            "image",
            "На ногах · " + title,
            "frames/" + str(i) + "_0_Watch_0_100101.png",
        )
    for key, label, num in [
        ("rear", "Два ремня", 8),
        ("side", "Прямое ребро", 9),
        ("front", "Сталь и сукно", 7),
    ]:
        add(key, "reference", label, "frames/0_" + str(num) + "_Watch_0_100101.png")
    version = {
        "rev": "watch01",
        "state": "study",
        "rights": "review",
        "origin": "Мастерская снаряжения · EQ14, Gear26, Rig01, Sculta 0.5.1, Blender 5.2.1, Godot 4.8",
        "note": "Один крой и 12 посадок. Использовать с соответствующим движением и креплениями cast. В исходном Climb есть пересечения. Опыт с подвижностью и сапогами, без утверждения для выпуска.",
        "primary": "glb",
        "poster": "icon",
        "files": files,
    }
    save(
        draft,
        {
            "id": "auto",
            "kind": "gear",
            "title": "Поножи дозорного",
            "aliases": ["EQ14", "EQ14-watch"],
            "family": "Поножи Устья",
            "tags": ["поножи", "дозорный", "примерка", "Sculta", "голень", "сапоги"],
            "links": [{"to": f"DI-{i:04d}", "note": "Скелет и мерки rig01"} for i in range(43, 49)],
            "version": version,
        },
    )
    print("SLOTS", len(files))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("action", choices=["materials", "audit", "album", "draft"])
    a = p.parse_args()
    w, v = a.work, a.out
    if a.action == "materials":
        materials(w, v)
    if a.action == "audit":
        audit(w, v / "results.json")
    if a.action == "album":
        album(v)
    if a.action == "draft":
        copy(HERE / "README.md", v / "REVIEW.md")
        copy(HERE / "MOTION.md", v / "MOTION.md")
        print("ARCHIVE", archive(v / "source.zip"))
        entry(v, w / "draft.json")
