"""Read the current DI catalog and local releases. Only write the Motion01 view."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from checks import BODIES, body_id
from stage import DOLYA, HERE, LAB, RIGS, digest, inside, js, require

CAT = HERE.parent / "library/catalog"
ART = DOLYA / "art"
KIT = ART / "Outfit01/v01"
LABELS = {
    "motion": "Проба",
    "review": "Осмотр",
    "fit": "В сборке",
    "unknown": "—",
    "absent": "Нет тела",
    "stale": "Сверить",
}


def stamp(slots):
    return hashlib.sha256(
        json.dumps(
            slots, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def validate(card, record):
    versions = {v["rev"]: v for v in card["versions"]}
    require(
        len(versions) == len(card["versions"]) and card["current"] in versions,
        "Неверная версия DI",
    )
    require(versions.keys() == record["versions"].keys(), "Состав версий расходится")
    for rev, v in versions.items():
        slots = {f["slot"]: f["sha256"] for f in v["files"]}
        require(
            len(slots) == len(v["files"])
            and stamp(slots) == record["versions"][rev]["slots_sha256"],
            "Изменены файлы DI",
        )
    return versions


def file_for(version, slot):
    (f,) = [r for r in version["files"] if r["slot"] == slot]
    path = inside(ART, f["path"])
    require(digest(path) == f["sha256"], "Контрольная сумма " + slot)
    return path


def evidence(row, key, book, summary):
    ref = row["ref"]
    rig = book["rig01"][key]
    info = book["records"][row["id"]]["versions"][row["rev"]]
    prof = info["profile"]
    v = row["version"]
    if prof == "bracer":
        m = info["motion"]
        if ref == "DI-0107@pilot01" and m["bodies"] == "rig01":
            file_for(v, "proof")
            return (
                "motion",
                "Rig01 · 6 клипов, открытое предплечье, обе стороны. Проверка тела с наручем по отчёту, без остального комплекта.",
            )
        if ref == "DI-0107@fit02" and rig in m["bodies"]:
            file_for(v, "checks")
            return (
                "motion",
                "Fit02 · орк, 6 клипов. Отдельная проба Climb с поножами требует учёта версии ремня, обуви и траектории.",
            )
    if prof == "watch" and ref == "DI-0108@watch01":
        result = js(file_for(v, "motion"))[key]
        n = result["source"]["hits"].get("Climb.body", 0)
        extra = any(result[k]["hits"] for k in ("bare", "boot"))
        return (
            "review",
            f"Исходный Climb · {n} срабатываний. Опытный предел колена {result['knee']}°. "
            + (
                "Есть контакты после коррекции."
                if extra
                else "В пробах bare и boot после коррекции для поножей нет срабатываний. Не переносить на свободное движение."
            ),
        )
    if (
        prof == "pass"
        and row["id"] in ("DI-0115", "DI-0116", "DI-0117")
        and row["rev"] == "v01"
    ):
        if rig not in info["fit"]["rigs"]:
            return None
        hold = js(file_for(v, "poses"))
        for mesh, slot in [("detail", "glb"), ("lod", "lod")]:
            block = hold[key + "/" + mesh]
            require(
                block["actor_sha"] == summary()[key][mesh]["sha256"],
                "Другая сборка щита",
            )
            sha = digest(file_for(v, slot))
            for clip, n in [("Watch", 321), ("Grasp", 241)]:
                motion = block["motions"][clip]
                test = motion["shields"][row["code"]]
                require(
                    motion["samples"] == n
                    and test["sha"] == sha
                    and test["control"] > 0,
                    "Неверный контроль щита",
                )
                if test["crossings"]:
                    return "review", "Есть пересечения щита. Проверить протокол."
        return (
            "motion",
            "Щит против 24 групп · Watch и Grasp, 2 сетки, 1124 положения. Без пересечений в выборке. Удар не проверялся.",
        )
    if (
        prof == "pass"
        and book["profiles"]["pass"]["fit"]["kit"].get(row["code"]) == ref
    ):
        fit = js(KIT / "room" / key / "fit.json")
        require(body_id(fit, book) == rig and fit["key"] == key, "Чужое тело")
        frames = summary()[key]
        for mesh in ("detail", "lod"):
            spec = fit["meshes"][mesh]
            require(
                spec["sha256"]
                == frames[mesh]["sha256"]
                == digest(KIT / "room" / key / (mesh + ".glb")),
                "Изменена сборка",
            )
            require(
                any(t.split(".")[0] == row["code"] for t in spec["nodes"]), "Нет детали"
            )
        if key == "orc_m":
            return (
                "review",
                "Outfit01 · 8 движений, обе сетки, 351 пара в комплекте. Есть пересечения между слоями. Статус относится к комплекту, не к дефекту каждой вещи.",
            )
        return (
            "fit",
            "Outfit01 · вариант в составе сборки на этом теле. Сверены модель и отчёт. Отдельная посадка снятой вещи и полный контроль контактов не подтверждены.",
        )
    return None


def build():
    book = js(RIGS)
    cards = [js(f) for f in sorted(CAT.glob("DI-*.json"))]
    gear = {c["id"]: c for c in cards if c["kind"] == "gear"}
    require(
        gear.keys() == book["records"].keys(),
        "Состав вещей изменён. Сверить мастерскую.",
    )
    profiles = []
    for key, n in BODIES.items():
        rig = book["rig01"].get(key)
        if rig:
            rid, rev = rig.split("@")
            (card,) = [c for c in cards if c["id"] == rid]
            (v,) = [v for v in card["versions"] if v["rev"] == rev]
            for slot in ("glb", "bind"):
                require(
                    digest(file_for(v, slot)) == book["sources"][rig][slot], "Новый риг"
                )
        profiles.append(
            {
                "key": key,
                "title": n + " " + ("М" if key.endswith("_m") else "Ж"),
                "rig": rig,
            }
        )
    from functools import lru_cache

    @lru_cache(maxsize=1)
    def summary():
        card = next(c for c in cards if c["id"] == "DI-0045")
        v = next(v for v in card["versions"] if v["rev"] == "pass01")
        return js(file_for(v, "summary"))["figures"]

    rows = []
    for code, card in gear.items():
        record = book["records"][code]
        versions = validate(card, record)
        for rev, ver in versions.items():
            entry = record["versions"][rev]
            prof = entry["profile"]
            report = entry.get("report", book["profiles"][prof].get("report"))
            note = {
                "drawing": "Есть рисунок.",
                "study": "Этюд.",
                "static": "Статическая проба на более раннем теле p2.",
                "weapon": "Статический образец или хват на прежней основе.",
                "pass": "Версия для комплекта.",
                "bracer": "Примерка наруча.",
                "watch": "Примерка поножей.",
            }.get(prof, "")
            if code == "DI-0118":
                note = "Образец для масштаба, проверено 0 поз."
            row = {
                "id": code,
                "code": record["code"],
                "rev": rev,
                "ref": code + "@" + rev,
                "title": card["title"],
                "version": ver,
                "current": rev == card["current"],
                "note": note,
                "cells": {},
            }
            if report and inside(HERE.parent, report).is_file():
                row["report"] = str((HERE.parent / report).as_uri())
            for p in profiles:
                key = p["key"]
                if not p["rig"]:
                    cell = ("absent", "Модель ещё не зарегистрирована.")
                else:
                    try:
                        cell = evidence(row, key, book, summary) or (
                            "unknown",
                            "Нет прямой проверки этой версии с данным ригом в подключённых источниках.",
                        )
                    except (OSError, ValueError, TypeError, KeyError, StopIteration):
                        cell = (
                            "stale",
                            "Первичные данные недоступны или изменились. Требуется сверка.",
                        )
                row["cells"][key] = cell
            del row["version"]
            rows.append(row)
    totals = Counter(c[0] for row in rows for c in row["cells"].values())
    return {
        "rows": rows,
        "profiles": profiles,
        "labels": LABELS,
        "totals": totals,
        "items": len(gear),
        "book": digest(RIGS),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--save", action="store_true")
    a = cli.parse_args()
    state = build()
    print(state["items"], len(state["rows"]), state["totals"])
    if a.save:
        from run import commit, encode

        LAB.mkdir(parents=True, exist_ok=True)
        page = (
            Path(__file__)
            .with_suffix(".html")
            .read_text(encoding="utf-8")
            .replace("/*DATA*/", encode(state).decode().replace("<", "\\u003c"))
        )
        commit(inside(LAB, "matrix.html"), page.encode())
        print(LAB / "matrix.html")
    sys.exit(int(bool(state["totals"]["stale"])))
