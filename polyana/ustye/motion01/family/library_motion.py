"""An offline, revision-specific motion index. Never writes to DI or to the game."""

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
USTYE = HERE.parents[1]
sys.path[:0] = [str(USTYE / "library"), str(HERE.parent)]
import registry as di
from stage import LAB, digest, inside, require

ROLL = Path("C:/Polyana/Dolya/research/Roll01")
STRIDE = {
    "DI-0004": "slate01",
    "DI-0005": "ford01",
    "DI-0006": "motion01",
    "DI-0007": "motion01",
}
ALIASES = {
    "F01_Sidestep": "StepR",
    "F03_Sidestep": "StepR",
    "F01_Brake": "BrakeR",
    "F03_Brake": "BrakeR",
    "F01_Sweep": "Sweep",
    "F03_Snatch": "Snatch",
    "K01_Ambush": "Ambush",
}


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def route_data(m, book, ref):
    require(set(book["clips"]) == set(m["clips"]), f"{ref}: расходятся списки клипов")
    roles = book.get("roles", {})
    if roles:
        require(
            len(roles) == len(m["clips"]) and set(roles.values()) == set(m["clips"]),
            "Неполная таблица ролей",
        )
    legacy = "rate_hz" in book
    hz = book.get("fps") or book.get("rate") or book.get("rate_hz")
    rate = book.get("root_rate", hz)
    scale = book.get("parent_scale", 1)
    require(
        all(finite(x) and x > 0 for x in [scale, hz, rate]),
        "Неверный масштаб или частота",
    )
    clips = {}
    for name, c in book["clips"].items():
        role = c.get("role", name)
        if roles:
            require(roles.get(role) == name, "Неверная роль " + name)
        elif ref.split("@")[0] in STRIDE:
            role = ALIASES.get(
                name, name[4:] if name.startswith(("K03_", "K04_")) else name
            )
        require(role and role not in clips, "Повтор роли " + role)
        seconds = m["clips"][name]["seconds"]
        if legacy:
            require(
                abs((c["keys"] - 1) / hz - seconds) < 1e-5 and finite(c["dx"]),
                "Старый путь " + name,
            )
            root = [[0, 0, 0, 0], [seconds, c["dx"], 0, 0]]
        else:
            require(abs(c["duration"] - seconds) < 1e-5, "Длительность " + name)
            root = c["root"]
            require(len(root) == round(seconds * rate) + 1, "Число ключей пути " + name)
            for i, point in enumerate(root):
                require(
                    len(point) == 4
                    and all(map(finite, point))
                    and abs(point[0] - i / rate) < 1e-5,
                    "Время или координаты " + name,
                )
        begin, end = c.get(
            "states", [c.get("begin", c.get("from")), c.get("end", c.get("to"))]
        )
        require(
            (begin is None and end is None)
            or (isinstance(begin, str) and begin and isinstance(end, str) and end),
            "Состояния",
        )
        contacts = c.get("contacts", {})
        for windows in contacts.values():
            for a, b in windows:
                require(
                    finite(a) and finite(b) and 0 <= a <= b <= seconds + 1e-5,
                    "Окно опоры " + name,
                )
        dx, dz = (root[-1][i] - root[0][i] for i in [1, 2])
        clips[role] = dict(
            name=name,
            **m["clips"][name],
            begin=begin,
            end=end,
            shift=round(math.hypot(dx, dz) * scale, 6),
            scale=scale,
            hz=hz,
            rate=None if legacy else rate,
            path_hash=di.fingerprint(
                [root, scale, book.get("coordinate"), c.get("curve")]
            ),
            contacts=contacts or None,
            events=c.get("events", []),
            legacy=legacy,
        )
    return clips


def describe(card, version, model, route, source):
    ref = di.urlkey(card, version)
    clips = (
        route_data(model, route, ref)
        if route
        else {n: dict(name=n, **q) for n, q in model["clips"].items()}
    )
    joins = sum(
        bool(x.get("end")) and x["end"] == y.get("begin")
        for x in clips.values()
        for y in clips.values()
    )
    return {
        "ref": ref,
        "animal": card["id"],
        "family": card["family"],
        "title": card["title"],
        "current": card["current"] == version["rev"],
        "status": di.stage_label(card, version),
        "rigs": model["rigs"],
        "clips": clips,
        "source": source,
        "joins": joins if any(r.get("end") for r in clips.values()) else None,
        "windows": sum(
            len(w) for r in clips.values() for w in (r.get("contacts") or {}).values()
        ),
        "coordinate": route.get("coordinate", route.get("axes")) if route else None,
    }


def read_di(card, v, files):
    primary = di.slot(v)
    sources = [r for r in v["files"] if r["slot"] in ("motion", "route")]
    require(len(sources) <= 1, "Несколько описаний движения")
    selected = [primary, *sources, *[r for r in v["files"] if r["slot"] == "feet"]]
    errors = files.audit([(card, dict(v, files=selected))])
    require(not errors, " ".join(errors))

    def live(r):
        path = di.local_file(files.art, r["path"])
        require(digest(path) == r["sha256"], "Изменён вход " + r["slot"])
        return path

    book = di.load_json(live(sources[0])) if sources else None
    require(not sources or book, "Пустая таблица пути")
    ref = di.urlkey(card, v)
    if ref.endswith("@stride01"):
        expected = STRIDE[card["id"]]
        require(
            book
            and book.get("source") == card["id"] + "@" + expected
            and book.get("actor") == f"K{int(card['id'][3:]) - 3:02d}"
            and book.get("rate") == 30
            and book.get("root_rate") == 120
            and book.get("parent_scale") in (1, 1.38, 1.5)
            and book.get("roles"),
            "Неизвестный родитель Stride01",
        )
    src = {r["slot"]: {"path": r["path"], "sha": r["sha256"]} for r in selected}
    return describe(card, v, primary["model"], book, src)


def extension(folder, tag, base):
    files = di.Files(folder)
    body = di.load_json(di.local_file(folder, "body.json"))
    require(body["id"] == base["ref"] and body["form"] == tag, "Форма Roll01")
    for slot in ("glb", "motion"):
        require(body["hashes"][slot] == base["source"][slot]["sha"], "Основа Roll01")
    manifest = di.load_json(di.local_file(folder, "export.json"))["sha256"]
    src = {}
    for slot, name in [("glb", tag + ".glb"), ("motion", "motion.json")]:
        info = files.describe(name)
        require(info["sha256"] == manifest[name], "Смена выпуска Roll01")
        src[slot] = {"path": folder.name + "/" + name, "sha": manifest[name]}
        if slot == "glb":
            model = info["model"]
    ref = base["ref"] + "+" + folder.name
    clips = route_data(model, di.load_json(di.local_file(folder, "motion.json")), ref)
    require(model["rigs"] == base["rigs"], "Изменена привязка Roll01")
    for k, c in base["clips"].items():
        require(clips[k] == c, "Изменён базовый клип " + k)
    return {
        "ref": ref,
        "base": base["ref"],
        "source": src,
        "extra": {k: c for k, c in clips.items() if k not in base["clips"]},
    }


def compare(a, b):
    # A name alone never establishes a transferable action.
    key = di.classify(a, b)
    if a["family"] != b["family"] or a["family"].startswith("Архив"):
        return {"rig": key, "level": "separate", "pairs": []}
    if key not in ("remap", "same_bind") or not a["clips"] or not b["clips"]:
        return {"rig": key, "level": "insufficient", "pairs": []}
    pairs = []
    for role in sorted(a["clips"].keys() & b["clips"].keys()):
        x, y = a["clips"][role], b["clips"][role]

        def equal(field, x=x, y=y):
            return (
                x.get(field) == y.get(field)
                if all(v.get(field) is not None for v in (x, y))
                else None
            )

        pairs.append(
            {
                "role": role,
                "tracks": equal("digest"),
                "path": equal("path_hash"),
                "contacts": equal("contacts"),
                "states": None
                if not x.get("begin") or not y.get("begin")
                else (equal("begin") and equal("end")),
            }
        )
    return {
        "rig": key,
        "level": "adapt" if key == "remap" else "verify",
        "pairs": pairs,
    }


def author_decision(entry):
    """Specific movement review, independent of the catalog's selected edition."""
    return (
        entry["ref"] == "DI-0005@stride01"
        and len(entry["clips"]) == 19
        and entry["source"]["glb"]["sha"]
        == "1a6577706a1e3ba0083a6d7de4d870448b81df77a6e3d8143092db58b733c4eb"
        and entry["source"]["motion"]["sha"]
        == "081399731b7ba3e9426ebbf2e0ab7ed4bd26683b50f44795637bea18e9e0f422"
    )


def profiles(entries):
    rows = di.load_json(HERE / "profiles.json")
    for family, p in rows.items():
        group = [entries[k] for k in p["sample"] if k in entries]
        p["ready"] = len(group) == len(p["sample"])
        if p["ready"]:
            require(
                all(di.classify(group[0], x) in ("remap", "same_bind") for x in group),
                "Не совпала схема семейства " + family,
            )
        require(all(a["family"] == family for a in group), "Чужое семейство")
        p["common"] = (
            sorted(set.intersection(*(set(a["clips"]) for a in group)))
            if p["ready"]
            else []
        )
        p["specific"] = (
            {a["ref"]: sorted(set(a["clips"]) - set(p["common"])) for a in group}
            if p["ready"]
            else {}
        )
        p["report"] = (
            (USTYE / p["report"].split("#")[0]).as_uri()
            + "#"
            + p["report"].split("#")[1]
        )
    return rows


def build():
    all_cards = di.read_catalog()
    cards = {k: c for k, c in all_cards.items() if c["kind"] == "creature"}
    files = di.Files(di.DEFAULT_ART)
    entries = {}
    warnings = []
    for c, v in di.selected(cards, True):
        f = di.slot(v)
        if not f.get("model"):
            continue
        ref = di.urlkey(c, v)
        try:
            entries[ref] = read_di(c, v, files)
            entries[ref]["author_motion"] = author_decision(entries[ref])
            entries[ref]["selected"] = c["current"]
        except (ValueError, OSError, KeyError, IndexError, TypeError, di.Issue) as ex:
            warnings.append(f"{ref} · {ex}")
    extra = []
    for folder, form, ref in [
        ("Spring", "Hound", "DI-0001@v11"),
        ("Flanker", "Flanker", "DI-0003@v03"),
        ("Matron", "Matron", "DI-0002@v09"),
    ]:
        try:
            extra.append(extension(ROLL / folder, form, entries[ref]))
        except (ValueError, OSError, KeyError, IndexError, TypeError, di.Issue) as ex:
            warnings.append("Roll01/" + folder + " · " + str(ex))
    for k, parent in STRIDE.items():
        old = entries.get(k + "@" + parent)
        new = entries.get(k + "@stride01")
        if not (old and new):
            warnings.append("Нет одной из версий " + k)
            continue
        original = {x["name"]: x["digest"] for x in old["clips"].values()}
        expanded = {x["name"]: x["digest"] for x in new["clips"].values()}
        new["baseline"] = old["ref"]
        new["added"] = sorted(expanded.keys() - original.keys())
        new["changed"] = sorted(n for n, v in original.items() if expanded.get(n) != v)
        if new["changed"]:
            warnings.append("Изменились старые дорожки " + k)
    matches = {
        k: {
            q: compare(a, b)
            for q, b in entries.items()
            if a["family"] == b["family"] and q != k
        }
        for k, a in entries.items()
    }
    active = [r for r in entries.values() if r["current"]]
    summary = {
        "cards": len(cards),
        "versions": len(entries),
        "moving": sum(bool(r["clips"]) for r in entries.values()),
        "current": sum(bool(r["clips"]) for r in active),
        "current_clips": sum(len(r["clips"]) for r in active),
        "tracks": len(
            {
                clip["digest"]
                for row in entries.values()
                for clip in row["clips"].values()
            }
        ),
        "occurrences": sum(len(r["clips"]) for r in entries.values()),
    }
    missing = [
        {"id": k, "title": c["title"], "family": c["family"], "current": c["current"]}
        for k, c in cards.items()
        if "model" not in di.slot(di.version(c))
    ]
    require(
        di.read_catalog() == all_cards,
        "DI изменился во время чтения. Повторите сборку.",
    )
    return {
        "entries": entries,
        "matches": matches,
        "extra": extra,
        "summary": summary,
        "warnings": warnings,
        "missing": missing,
        "profiles": profiles(entries),
    }


def select(state, ref):
    require(ref in state["entries"], "Нужен проверенный адрес DI-XXXX@версия с GLB")
    return state["entries"][ref]


def explain(state, donor, target):
    a, b = select(state, donor), select(state, target)
    pair = compare(a, b)
    return dict(
        donor=donor,
        target=target,
        **pair,
        donor_only=sorted(set(a["clips"]) - set(b["clips"]))
        if pair["level"] in ("verify", "adapt")
        else [],
        checks=state["profiles"]
        .get(b["family"], {})
        .get("checks", {})
        .get(b["animal"]),
        review_only=True,
    )


def plan_family(state, family, role=None):
    profile = state["profiles"].get(family)
    if not profile:
        return {
            "mode": "new",
            "review_only": True,
            "advice": "Нет проверенного профиля. Задайте цепи, оси, рабочие точки и контрольный жест на своей форме.",
        }
    require(profile["ready"], "Пропущен один или несколько источников семейства")
    candidates = []
    for ref in profile["sample"]:
        entry = state["entries"][ref]
        for action, c in entry["clips"].items():
            if role and di.norm(role) not in (di.norm(action), di.norm(c["name"])):
                continue
            candidates.append(
                {
                    "ref": ref,
                    "role": action,
                    "clip": c["name"],
                    "seconds": c["seconds"],
                    "main_di": entry["current"],
                    "motion_review": entry["author_motion"],
                    "from": c["begin"],
                    "to": c["end"],
                    "scale": c["scale"],
                    "control": profile["checks"][entry["animal"]],
                }
            )
    return {
        "mode": "study" if candidates else "new_action",
        "review_only": True,
        "common": profile["common"],
        "reuse": profile["reuse"],
        "adapt": profile["adapt"],
        "proof": profile["proof"],
        "source": profile["report"],
        "candidates": candidates,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--compare", nargs=2, metavar=("DONOR", "TARGET"))
    group.add_argument("--find", metavar="QUERY")
    group.add_argument("--family", metavar="FAMILY")
    parser.add_argument("--role", metavar="ACTION")
    group.add_argument("--save", action="store_true")
    args = parser.parse_args()
    if args.role and not args.family:
        parser.error("--role requires --family")
    state = build()
    result = {"summary": state["summary"], "warnings": state["warnings"]}
    result["families"] = {name: p["common"] for name, p in state["profiles"].items()}
    result["author_motion"] = [
        ref for ref, r in state["entries"].items() if r["author_motion"]
    ]
    if args.family:
        result.pop("families")
        key = next(
            (k for k in state["profiles"] if di.norm(k) == di.norm(args.family)),
            args.family,
        )
        result["plan"] = plan_family(state, key, args.role)
    elif args.compare:
        result["comparison"] = explain(state, *args.compare)
    elif args.find:
        terms = args.find.casefold().split()
        require(terms, "Пустой запрос")
        result["hits"] = []
        for ref, row in state["entries"].items():
            for role, c in row["clips"].items():
                hay = " ".join(
                    (ref, row["title"], row["family"], role, c["name"])
                ).casefold()
                if all(t in hay for t in terms):
                    result["hits"].append(
                        [
                            ref,
                            row["title"],
                            role,
                            c["name"],
                            c["seconds"],
                            row["current"],
                        ]
                    )
        result["extensions"] = [
            (ext["ref"], name)
            for ext in state["extra"]
            for name in ext["extra"]
            if all(
                t
                in (
                    ext["ref"]
                    + " "
                    + state["entries"][ext["base"]]["title"]
                    + " "
                    + name
                ).casefold()
                for t in terms
            )
        ]
    elif args.save and not state["warnings"]:
        from run import commit, encode

        out = inside(LAB, "family")
        out.mkdir(parents=True, exist_ok=True)
        payload = encode(state)
        html = (
            (HERE / "page.html")
            .read_text(encoding="utf-8")
            .replace("/*DATA*/", payload.decode().replace("<", "\\u003c"))
        )
        commit(inside(out, "index.json"), payload)
        commit(inside(out, "index.html"), html.encode())
        result["page"] = str(out / "index.html")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(state["warnings"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError) as e:
        sys.exit("Индекс не обновлён. " + str(e))
