"""Offline recheck planner for declared kits and the saved Outfit01 contact graph."""

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

FIELD = Path(__file__).resolve().parent
PROJECT = FIELD.parents[3]
sys.path[:0] = [
    str(FIELD),
    str(FIELD.parent),
    str(PROJECT / "polyana/codex-skills/packages/equipment-workshop/scripts"),
]
import checks
import matrix
from equipment import outfit
from equipment.catalog import Catalog
from equipment.common import read
from equipment.signatures import digest as signature
from stage import LAB, digest, inside, label, require, verify

ARCHIVE = Path("C:/Polyana/_work/Ustye/Equipment02/final")
TITLES = {
    "form": "Форма и конструкция",
    "fit": "Посадка и опоры",
    "delivery": "Выдача и импорт",
    "chain": "Поза, ограничения и траектория",
    "motion": "Движение вещи",
    "contact": "Контакт",
    "visual": "Вид в игре, материал и иконка",
}
FIELDS = {
    "body": "тело или риг",
    "motion": "движение",
    "construction": "конструкция",
    "fit": "посадка",
    "supports": "опорные слои",
    "files": "файлы",
    "shape": "геометрия",
    "guide": "рецепт",
    "kit": "состав или вид",
    "views": "камера или свет",
    "states": "состояния",
    "mount": "крепление",
    "weights": "веса",
    "displacement": "смещение вершин",
    "limits": "ограничения",
    "coupled_fit": "связанные слои",
    "method": "метод",
    "trajectory": "траектория или выборка",
    "skin": "привязка",
    "chain": "кинематическая цепь",
    "moving": "движущиеся поверхности",
    "fitted": "установка",
    "identity": "версия или поза",
}


def classify(result):
    groups = {k: [] for k in ("repeat", "blocked", "unproven", "reuse", "removed")}
    for k in ("reuse", "removed"):
        for name in result[k]:
            groups[k].append(
                [
                    name,
                    "Подтверждение совпало" if k == "reuse" else "Больше нет в составе",
                ]
            )
    for name, why in result["repeat"].items():
        group = "repeat"
        if isinstance(why, dict):
            if "unknown" in why:
                group = "blocked"
            key = "unknown" if group == "blocked" else "changed"
            note = (
                "Нет данных — " if group == "blocked" else "Изменились входы — "
            ) + ", ".join(FIELDS.get(x, x) for x in why[key])
        elif why == "no proof":
            group = "unproven"
            note = "Ключ совпал. Найти протокол или выполнить проверку"
        else:
            note = {
                "new": "Новая зависимость",
                "previous failure": "Ранее не пройдено",
            }[why]
        groups[group].append([name, note])
    return groups


def rig_for(snapshot, book):
    for name, ref in book["rig01"].items():
        expected = book["sources"][ref]
        if (
            snapshot["body"]
            and snapshot["body"]["file"] == expected["glb"]
            and snapshot["bind"] == expected["bind"]
        ):
            return name
    return None


def matrix_links(snapshot, table, book):
    rig = rig_for(snapshot, book)
    rows = {r["ref"]: r for r in table["rows"]}
    linked = []
    for name, item in snapshot["items"].items():
        ref = item["ref"]
        state = "unknown"
        note = "Для этого тела, привязки или версии нет строки матрицы."
        if rig and ref in rows:
            state, note = rows[ref]["cells"][rig]
        linked.append({"name": name, "ref": ref, "state": state, "note": note})
    return {"rig": book["rig01"].get(rig), "body": rig, "items": linked}


def changes(a, b):
    found = {}
    for k in ("bind", "method", "sampling", "views", "states"):
        if a[k] != b[k]:
            found[k] = [k]
    for k in ("body", "pose"):
        if a[k] != b[k]:
            found[k] = diff_mesh(a[k], b[k])
    for name in sorted(a["items"].keys() | b["items"].keys()):
        before = a["items"].get(name)
        after = b["items"].get(name)
        if not before or not after:
            found["item/" + name] = ["added" if after else "removed"]
            continue
        diff = []
        for k in after:
            if after[k] != before[k]:
                if k in ("detail", "lod"):
                    diff.extend(k + "/" + s for s in diff_mesh(before[k], after[k]))
                else:
                    diff.append(k)
        if diff:
            found["item/" + name] = diff
    return found


def diff_mesh(a, b):
    if not a or not b:
        return ["unknown"]
    return [
        k
        for k in ("shape", "deformation", "clips", "finish", "maps", "alpha")
        if a[k] != b[k]
    ] or ["file"]


def task(old, new, receipt, table, book, catalog):
    def load(f):
        request = read(f)
        for item in request["items"].values():
            # Never borrow the evidence of a different version via a misleading label.
            if item["ref"].startswith("DI-"):
                for k in ("detail", "lod"):
                    if (item[k] or "").startswith("DI-"):
                        require(
                            item[k].split("/")[0] == item["ref"],
                            "Слот другой версии " + k,
                        )
        return request, outfit.capture(request, catalog, f.parent)

    _, a = load(old)
    request, b = load(new)
    proof = read(receipt) if receipt else {}
    result = outfit.recheck(a, b, proof, catalog, receipt.parent if receipt else None)
    groups = classify(result)
    changed = changes(a, b)
    # A matrix cell describes a family of trials. Its label is never a receipt.
    context = matrix_links(b, table, book)
    for it in context["items"]:
        it["slots"] = [request["items"][it["name"]][k] for k in ("detail", "lod")]
        if not all((slot or "").startswith(it["ref"] + "/") for slot in it["slots"]):
            it.update(
                state="unknown",
                note="Внешняя сетка или испытательная подстановка. Сведения карточки не распространяются на неё.",
            )
    return {
        "title": old.stem + " → " + new.stem,
        "context": context,
        "groups": groups,
        "changed": changed,
        "method": b["method"],
        "sampling": b["sampling"],
        "input_ids": [signature(a), signature(b)],
        "proof_id": signature(proof),
        "keys": outfit.build(b)["checks"],
        "removed": result["removed"],
    }


def neighborhood(names, affected, whole=False):
    require(affected and set(affected) <= set(names), "Неизвестная группа")
    return [
        a + "/" + b
        for a, b in combinations(names, 2)
        if whole or a in affected or b in affected
    ]


def motion_scope(snapshot, table, book):
    """What-if only. Read actual matrix identities, fitted nodes and measured contact pairs."""
    folder = inside(LAB, Path("inputs") / label(snapshot))
    inputs = verify(folder, False)
    local = read(folder / "rigs.json")
    fit = read(folder / "orc/room/orc_m/fit.json")
    require(
        checks.body_id(fit, book) == checks.body_id(fit, local) == "DI-0045@rig01"
        and fit["key"] == "orc_m",
        "Другая фигура",
    )
    kit = book["profiles"]["pass"]["fit"]["kit"]
    require(
        kit == local["profiles"]["pass"]["fit"]["kit"]
        and fit["design"]["version"] == "pass01",
        "Другая сборка",
    )
    card = read(matrix.CAT / "DI-0045.json")
    (actor,) = [v for v in card["versions"] if v["rev"] == "pass01"]
    registered = {v["slot"]: v["sha256"] for v in actor["files"]}
    lookup = {r["ref"]: r for r in table["rows"]}
    raw = read(folder / "orc/checks/contacts.json")
    meshes = {}
    for mesh in ("detail", "lod"):
        spec = fit["meshes"][mesh]
        require(
            spec["sha256"] == registered["glb" if mesh == "detail" else "lod"],
            "Снимок другого выпуска Outfit01",
        )
        require(
            spec["sha256"]
            == raw[mesh]["sha256"]
            == inputs[f"orc/room/orc_m/{mesh}.glb"],
            "Неверная сетка",
        )
        names = spec["nodes"]
        series = checks.contacts(raw[mesh], names)
        require(set(neighborhood(names, names)) == set(series), "Порядок групп изменён")
        rows = {r["pair"]: r for r in checks.compare(series)}
        scoped = {}
        for code, ref in kit.items():
            row = lookup[ref]
            require(
                row["code"] == code and row["cells"]["orc_m"][0] == "review",
                "Нет подтверждения сборки " + ref,
            )
            require(
                book["records"][row["id"]]["versions"][row["rev"]]
                == local["records"][row["id"]]["versions"][row["rev"]],
                "Обновлён состав " + ref,
            )
            nodes = [
                k for k in names if k == code or k.startswith((code + ".", code + "_"))
            ]
            keys = neighborhood(names, nodes)
            scoped[ref] = {"nodes": nodes, "checks": keys, "title": row["title"]}
        meshes[mesh] = {
            "items": scoped,
            "pairs": {
                k: [r["before"], r["after"], r["frame"], r["peak_b"]]
                for k, r in rows.items()
            },
            "nodes": names,
            "total": len(series),
        }
    require(verify(folder, False) == inputs, "Снимок изменился")
    return {"name": snapshot, "inputs": inputs, "meshes": meshes}


def connect(plan, scope):
    """Map redo keys to historical neighbours for prioritisation only."""
    plan["history"] = {}
    if not scope or plan["context"]["body"] != "orc_m":
        return
    names = {
        q
        for k in ("repeat", "blocked", "unproven")
        for check, _ in plan["groups"][k]
        if check.startswith(("motion/", "contact/", "fit/"))
        for q in check.split("/")[1:]
    }
    for row in plan["context"]["items"]:
        ref = row["ref"]
        if row["name"] not in names or row["state"] != "review":
            continue
        if ref in scope["meshes"]["detail"]["items"]:
            plan["history"][row["name"]] = ref


def package(cases, snapshot=None):
    cat = Catalog(PROJECT)
    table = matrix.build()
    book = read(matrix.RIGS)
    require(table["book"] == digest(matrix.RIGS), "Реестр изменился во время проверки")
    results = [task(a, b, c, table, book, cat) for a, b, c in cases]
    scope = motion_scope(snapshot, table, book) if snapshot else None
    for plan in results:
        connect(plan, scope)
    return {
        "schema": 1,
        "plans": results,
        "scope": scope,
        "labels": matrix.LABELS,
        "matrix": table,
        "titles": TITLES,
        "book": table["book"],
        "review_only": True,
    }


def save(data):
    from run import commit, encode

    directory = inside(LAB, Path("plans") / signature(data))
    directory.mkdir(exist_ok=True, parents=True)
    payload = encode(data)
    html = (
        Path(__file__)
        .with_suffix(".html")
        .read_text(encoding="utf-8")
        .replace("/*DATA*/", payload.decode().replace("<", "\\u003c"))
    )
    commit(inside(directory, "plan.json"), payload)
    table = dict(data["matrix"])
    if data["scope"]:
        table["preview"] = list(data["scope"]["meshes"]["detail"]["items"])
    page = (
        (FIELD / "matrix.html")
        .read_text(encoding="utf-8")
        .replace("/*DATA*/", encode(table).decode().replace("<", "\\u003c"))
    )
    commit(inside(directory, "matrix.html"), page.encode())
    commit(inside(directory, "index.html"), html.encode())
    print(directory / "index.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="*")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument(
        "--motion", help="Снимок Outfit01 для отдельного просмотра зависимостей"
    )
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    if args.demo:
        if args.inputs or args.evidence:
            parser.error("Для демо используются сохранённые протоколы")
        cases = [
            (
                ARCHIVE / (a + ".json"),
                ARCHIVE / (b + ".json"),
                ARCHIVE / "evidence.json" if a == "base" else None,
            )
            for a, b in [
                ("base", "finish"),
                ("base", "wide"),
                ("source_kit", "derived_kit"),
                ("source_kit", "source_boot"),
            ]
        ]
    elif len(args.inputs) == 2:
        cases = [(*args.inputs, args.evidence)]
    elif not args.inputs and args.motion and not args.evidence:
        cases = []
    else:
        parser.error("Нужны два описания, --demo или --motion")
    data = package(cases, args.motion)
    data["demo"] = args.demo
    if args.save:
        save(data)
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    if any(p["groups"]["blocked"] for p in data["plans"]):
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, IndexError) as err:
        print("План не построен.", err, file=sys.stderr)
        sys.exit(2)
