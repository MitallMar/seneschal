"""Build the portable review and data package in a fresh directory. Never register implicitly."""

import argparse
import json
import shutil
import struct
import zipfile
from pathlib import Path

import numpy as np
from base import HERE, SCRIPTS, YUP, Glb, fresh, read, require, save, sha
from film import ORDER
from shoot import stage
from sizes import variant
from split import ASSETS, EXISTING


def sized(source, path):
    """E31C without the body. Preserve texture bytes and handle origin at zero."""
    raw = Glb(source)
    doc = raw.j
    body = bytearray(raw.b)
    prim = doc["meshes"][0]["primitives"][0]
    idx = prim["attributes"]["POSITION"]
    acc = doc["accessors"][idx]
    view = doc["bufferViews"][acc["bufferView"]]
    require(view.get("byteStride", 12) == 12 and acc["componentType"] == 5126, "different layout")
    v = variant(raw.arr(idx) @ YUP.T * 1000, "E31C")
    data = (v @ YUP * 0.001).astype("<f4")
    acc.update(min=data.min(0).tolist(), max=data.max(0).tolist())
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    body[start : start + data.nbytes] = data.tobytes()
    doc["meshes"][0]["name"] = "Svod C"
    head = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    head += b" " * (-len(head) % 4)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(head) + len(body), len(head), b"JSON")
        + head
        + struct.pack("<I4s", len(body), b"BIN\0")
        + body
    )
    require(np.max(abs(Glb(path).mesh()[0] - v)) < 0.001, "changed coordinates")


def archive(path):
    files = {
        f.name: f
        for f in HERE.iterdir()
        if f.suffix in (".md", ".json", ".py", ".gd", ".godot", ".ps1", ".html", ".cjs")
        and f.is_file()
    }
    for f in (SCRIPTS / "equipment").iterdir():
        if f.is_file() and f.suffix in (".json", ".py", ".gd", ".html"):
            files["scripts/equipment/" + f.name] = f
    files["scripts/workshop.py"] = SCRIPTS / "workshop.py"
    with zipfile.ZipFile(path, "x") as f:
        for name, value in sorted(files.items()):
            f.writestr(
                zipfile.ZipInfo(name), value.read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )
    with zipfile.ZipFile(path) as f:
        require(
            not f.testzip() and all(f.read(n) == v.read_bytes() for n, v in files.items()),
            "archive",
        )


def pack(w, out, art):
    fresh(out)

    def copy(old, rel):
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        require(not p.exists(), str(p))
        shutil.copyfile(old, p)
        require(sha(p) == sha(old), str(old))

    for name in (*ORDER, "pattern"):
        folder = w / (name + "19")
        dst = ("room/" + name) if name != "pattern" else "pattern"
        for k in ("detail.glb", "lod.glb", "fit.json", "detail_parts.json", "lod_parts.json"):
            copy(folder / k, dst + "/" + k)
        if name not in ("pattern", "orc_m"):
            copy(folder / "grip.json", "checks/" + name + ".json")
    stage(out / "room", [out / "room" / k for k in ORDER], relative=True)
    for k in ("common19", "studio19"):
        dst = "pattern" if k == "common19" else "orc"
        require(read(w / k / "master.json") == read(w / k / "opened.json"), "master not reopened")
        copy(w / k / "edit.blend", dst + "/edit.blend")
        copy(w / k / "opened.json", dst + "/master.json")
    for p in (w / "studio19").glob("*.png"):
        copy(p, "images/" + p.name)
    for p in (w / "icons19").glob("*.png"):
        copy(p, "icons/" + p.name)
    for p in (w / "pieces19").iterdir():
        if p.suffix in (".json", ".glb"):
            copy(p, "items/" + p.name)
    for p in (w / "forge01").iterdir():
        copy(p, "hardware/" + p.name)
    for p in (w / "compare19/shots").glob("*.png"):
        copy(p, "images/" + p.name)
    for p in (w / "film19/frames").glob("*.png"):
        copy(p, "frames/" + p.name)
    for k in ("climb", "motion"):
        copy(w / "film19" / (k + ".mp4"), k + ".mp4")
    for k in ("requests", "observations"):
        copy(w / "film19/frames" / (k + ".json"), "checks/" + k + ".json")
    copy(w / "orc_m19/full.json", "checks/contacts.json")
    copy(w / "verified.json", "checks/summary.json")
    copy(w / "sources.json", "sources.json")
    copy(w / "cyl20/proof.json", "checks/cylinders.json")
    copy(w / "cyl20/sources.json", "checks/handles.json")
    for k in ("design.json", "grips.json", "index.html", "README.md", "GRASP.md", "DISCUSS.md"):
        copy(HERE / k, k)
    for k in ("hand03", "hand04"):
        for stem in ("inputs", "scores"):
            copy(w / k / (stem + ".json"), "checks/" + k + "_" + stem + ".json")
    inputs = read(w / "sources.json")
    for slot, tail in [("glb", ""), ("lod", "_lod")]:
        rec = inputs["DI-0097@v02/" + slot]
        source = art / rec["path"]
        require(sha(source) == rec["sha256"], "wrong weapon")
        sized(source, out / ("items/E31" + tail + ".glb"))
    archive(out / "source.zip")
    print("PACKAGE_OK", out)


def draft(out, drafts):
    fresh(drafts)

    def file(slot, role, label, rel):
        path = out / rel
        require(path.is_file(), str(path))
        return {
            "slot": slot,
            "role": role,
            "label": label,
            "path": path.relative_to(out.parents[1]).as_posix(),
        }

    def version(files, note):
        return {
            "rev": "pass01",
            "state": "study",
            "rights": "review",
            "origin": "Outfit01 · Rig01, Sculta 0.5.1, Blender 5.2.1, Godot 4.8",
            "note": note,
            "primary": "glb",
            "poster": "icon",
            "files": files,
        }

    for code, title in {**ASSETS, "E31": "Молот «Свод» C"}.items():
        fl = [
            file("glb", "model", "Подробная сетка", "items/" + code + ".glb"),
            file("lod", "model", "Облегчённая сетка", "items/" + code + "_lod.glb"),
            file("icon", "reference", "Иконка с подробной сетки", "icons/" + code + ".png"),
            file("design", "source", "Конструкция", "design.json"),
            file("code", "package", "Рецепты и проверки", "source.zip"),
            file("master", "master", "Мастер комплекта, группы по кодам", "orc/edit.blend"),
            file("fit", "anchors", "Установка и привязки", "room/orc_m/fit.json"),
            file("proof", "report", "Проверки и ограничения", "README.md"),
        ]
        desc = (
            title
            + ". Отдельная деталь на скелете комплекта DI-0045@pass01, в координатах примерки. Проверка движения и нахлёсты в отчёте. Этюд."
        )
        if code == "E31":
            desc = "Размер C по выбору автора для мужчины-орка. Копия v02 с более длинным и толстым древком и увеличенной головой. Нуль в хвате, без рига. Характеристики игры прежние."
        entry = {
            "id": {**EXISTING, "E31": "DI-0097"}.get(code, "auto"),
            "version": version(fl, desc),
        }
        if entry["id"] == "auto":
            entry.update(
                title=title,
                kind="gear",
                family="Дозорный перевала",
                aliases=[code],
                tags=["посадка", "доспех", "Дозорный перевала"],
                links=[{"to": "DI-0045", "note": "Комплект pass01"}],
            )
        save(drafts / (code + ".json"), entry)
    fl = [
        file("glb", "model", "Весь комплект", "room/orc_m/detail.glb"),
        file("lod", "model", "Облегчённая сетка", "room/orc_m/lod.glb"),
        file("icon", "image", "Дозорный", "images/hero.png"),
        file("grip", "image", "Хват молота", "images/hand.png"),
        file("film", "movie", "Восемь движений и проб", "motion.mp4"),
        file("climb", "movie", "Два подъёма", "climb.mp4"),
        file("master", "master", "Редактируемая сцена", "orc/edit.blend"),
        file("pattern", "master", "Общая конструкция", "pattern/edit.blend"),
        file("code", "package", "Исходники", "source.zip"),
        file("proof", "report", "Отчёт", "README.md"),
        file("fit", "anchors", "Опоры и мерки", "room/orc_m/fit.json"),
        file("summary", "report", "Проверки", "checks/summary.json"),
    ]
    save(
        drafts / "actor.json",
        {
            "id": "DI-0045",
            "version": version(
                fl,
                "Дозорный перевала. Риг с походной посадкой и хватом. Climb сохранён, ClimbGear пробный. Скрыты закрытые участки тела. Есть неразобранные контакты слоёв.",
            ),
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--art", type=Path, default=Path("C:/Polyana/Dolya/art"))
    a = p.parse_args()
    pack(a.work, a.out, a.art)
    draft(a.out, a.work / "admit")
