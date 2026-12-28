"""Small, local project index. No model or state writes on the lookup path."""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import learn as L
import shadow as S

ROOT = L.ROOT
OUT = Path("outputs/experience-weekly")
USTYE_PATHS = {
    "codex/ustye": ("ustye/", "docs/design/filial/"),
    "codex/dolya-iskatelya": (
        "dolya/", "dolya-lab/", "dolya-3d/", "dolya-ux/", "dolya-art/",
        "dolya-action/", "resource-lab/", "route-lab/", "world-perf/",
    ),
    # Box contains the three earlier stress reports unchanged.
    "codex/cavern05-box": ("stress05/", "dolya-3d/BOX.md"),
    # Each lab inherits a copy of the game. Only its own reports are evidence.
    "codex/u19-atlas": ("dolya/atlas-lab/",),
    "codex/u19-combat": ("combat-lab/",),
    "codex/u19-world": ("expedition-lab/",),
    "codex/u19-classes": ("dolya/classes-lab/",),
    "codex/u19-depth": ("depth-lab/",),
    "codex/u19-charts": ("chart-lab/",),
    "codex/u19-prologue": ("dolya/prologue-lab/",),
}
BRANCHES = {
    "main": "game",
    **dict.fromkeys(USTYE_PATHS, "ustye"),
    "lore": "lore",
    "lore2": "lore",
    "unreal-blender": "art",
    "codex/anna-c1": "project",
    "palatka-files": "palatka",
}
LOCAL = Path("C:/Polyana/Harness")
DOC_MAX = 2 * 1024 * 1024
SCOPES = [
    "all",
    "anna-c1",
    "ork",
    "bench59",
    "skills",
    "harness",
    *sorted(set(BRANCHES.values())),
]


def git(root, *args, data=None):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        input=data,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout


def selected(name):
    parts = Path(name).parts
    return (
        name.endswith(".md")
        and not set(parts).intersection(
            {"arhiv", "archive", "thread-index", ".codex", "node_modules", "outputs"}
        )
        and not any(x.startswith(".") for x in parts)
        and Path(name).name not in {"CLAUDE.md", "AGENTS.md"}
        and not re.search(
            r"(?i)(?:secret|credential|password|парол|секрет|_keys)", name
        )
    )


def documents(root, scope, warnings, harness=LOCAL):
    """Only indexed Markdown blobs. Never check out a branch or execute its contents."""
    docs, refs, local = {}, {}, {}
    for branch, domain in BRANCHES.items():
        if scope not in ("all", domain) and not (
            scope == "bench59"
            and domain == "art"
            or scope in ("skills", "ustye")
            and domain == "project"
        ):
            continue
        try:
            rev = (
                git(
                    root,
                    "rev-parse",
                    "--verify",
                    "refs/remotes/origin/" + branch + "^{commit}",
                )
                .decode()
                .strip()
            )
            tree = git(root, "ls-tree", "-rz", "-l", rev)
        except (OSError, subprocess.SubprocessError):
            warnings.append("Нет локального снимка origin/" + branch)
            continue
        refs[branch] = rev
        for line in tree.split(b"\0"):
            if not line:
                continue
            meta, raw = line.split(b"\t", 1)
            mode, kind, oid, size = meta.split()
            if kind != b"blob" or not mode.startswith(b"100") or int(size) > DOC_MAX:
                continue
            name = raw.decode("utf-8", errors="replace")
            if not selected(name):
                continue
            if scope == "ustye" and domain == "project" and not name.startswith("polyana/ustye/"):
                continue
            if branch in USTYE_PATHS and not any(
                name.startswith(p) if p.endswith("/") else name == p for p in USTYE_PATHS[branch]
            ):
                continue
            if scope == "bench59" and not name.startswith("polyana/tools/bench59/"):
                continue
            if scope == "skills" and not name.startswith("polyana/codex-skills/"):
                continue
            docs[branch + ":" + name] = oid.decode()
    if scope in ("all", "harness", "skills") and harness is not None:
        if not harness.is_dir():
            warnings.append("Нет локальных материалов Harness.")
        else:
            paths = list((harness / "skills").glob("*/SKILL.md"))
            if scope != "skills":
                paths.extend(harness.glob("0[3-8]*.md"))
            for p in paths:
                rel = p.relative_to(harness)
                try:
                    data = L.read(L.safe(harness, rel))
                    key = "Harness:" + rel.as_posix()
                    docs[key] = L.digest(data)
                    local[docs[key]] = data
                except (ValueError, OSError):
                    warnings.append("Пропущен документ Harness " + rel.name)
    return docs, refs, local


def blobs(root, docs, local):
    seen = set()
    ids = sorted(set(docs.values()) - local.keys())
    if ids:
        buf = git(root, "cat-file", "--batch", data=("\n".join(ids) + "\n").encode())
        offset = 0
        for oid in ids:
            end = buf.index(b"\n", offset)
            key, kind, size = buf[offset:end].split()
            if key.decode() != oid or kind != b"blob" or int(size) > DOC_MAX:
                raise ValueError("Некорректный объект Git")
            offset = end + 1
            local[oid] = buf[offset : offset + int(size)]
            offset += int(size) + 1
    for name, oid in docs.items():
        if oid not in seen:
            seen.add(oid)
            yield name, local[oid].decode("utf-8-sig", errors="replace")


def evidence(root, config, scopes, rows, warnings):
    # A card and an incident may refer to exactly the same primary observation.
    entries = {}
    for scope in scopes:
        cards, issues = S.catalog(root, scope, config)
        warnings.extend(issues)
        for card in cards.values():
            key = (scope, card["source"])
            entries.setdefault(key, []).append((card["key"], card["description"]))
    if S.PILOT in scopes:
        for record in rows:
            key = (S.PILOT, record["source"])
            entries.setdefault(key, []).insert(
                0, ("journal/" + record["run"], S.body(record))
            )
    return entries


def tokens(s):
    return set(re.findall(r"[\w]+", s.lower().replace("ё", "е")))


def rank(query, items, limit=2):
    terms = tokens(query)
    if not terms or len(query) > 200:
        raise ValueError("Задайте короткий предметный запрос.")
    hits = []
    frequency = Counter()
    for src, text, priority in items:
        words = tokens(text)
        exact = terms & words
        prefix = {
            t
            for t in terms - exact
            # A build number is significant. DolyaAction01 used to match any dolya/.
            if len(t) >= 5
            and not any(c.isdigit() for c in t)
            and any(w.startswith(t[:5]) for w in words)
        }
        if not exact and not prefix:
            continue
        frequency.update(exact | prefix)
        hits.append((exact, prefix, priority, src, " ".join(text.split())))

    def score(hit):
        exact, prefix, priority, _, _ = hit
        weight = sum(1 / frequency[t] for t in exact | prefix)
        return (len(exact) + len(prefix), weight, len(exact), priority)

    seen, sources = set(), set()
    best = max((score(h)[0] for h in hits), default=0)
    for exact, prefix, _, src, excerpt in sorted(hits, key=score, reverse=True):
        if len(exact) + len(prefix) < best:
            break
        norm = excerpt.casefold()
        anchor = src.split(" · ")[-1]
        if norm in seen or anchor in sources:
            continue
        seen.add(norm)
        sources.add(anchor)
        at = min(
            (norm.find(t[:5]) for t in exact | prefix if len(t) >= 4 and t[:5] in norm),
            default=0,
        )
        start = max(0, at - 70) if len(excerpt) > 290 else 0
        yield (
            src,
            ("…" if start else "")
            + excerpt[start : start + 290]
            + ("…" if len(excerpt) > start + 290 else ""),
        )
        if len(seen) >= limit:
            break


def lookup(root, scope, query, config):
    issues = []
    scopes = (
        list(config["objects"])
        if scope == "all"
        else [scope]
        if scope in config["objects"]
        else []
    )
    rows = []
    if S.PILOT in scopes:
        rows, problems = L.extract(root)
        issues.extend(problems)
    entries = evidence(root, config, scopes, rows, issues)
    docs, _refs, local = documents(root, scope, issues)

    def items():
        for (area, source), values in entries.items():
            for key, description in values:
                yield f"{key} · {source}", description, 1
        for name, body in blobs(root, docs, local):
            for n, line in enumerate(body.splitlines(), 1):
                if (
                    name.startswith("codex/anna-c1:")
                    and (S.PILOT, name.split(":", 1)[1] + ":" + str(n)) in entries
                ):
                    continue
                if len(line.strip()) < 12 or line.lstrip().startswith(
                    ("#", "|---", "~~~", "```")
                ):
                    continue
                if re.search(
                    r"(?i)https?://(?:chatgpt|chat\.openai)|password|bearer |api[_-]?key|token=|[a-z]:[/\\]users[/\\]",
                    line,
                ):
                    continue
                yield f"{name}:{n}", line, 0

    return list(rank(query, items())), issues


def deployed(root, installed, issues):
    code = str(Path(__file__).resolve().parents[1])
    if code not in sys.path:
        sys.path.insert(0, code)
    from sync_skills import content, read_tree

    files = {}
    try:
        base = L.safe(root, L.PACKAGES)
        names = {p.name for p in base.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()}
        source = read_tree(base, names)
        local = read_tree(installed, names)
        for rel, raw in sorted(source.items()):
            src = content(rel, raw)
            files[rel] = L.digest(src)
            if rel not in local:
                issues.append("Не проверена установка " + rel)
            elif src != content(rel, local[rel]):
                issues.append("Версия установки отличается " + rel)
        for rel in sorted(local.keys() - source.keys()):
            issues.append("Дополнительный локальный файл " + rel)
    except (ValueError, OSError, RuntimeError) as err:
        issues.append("Не удалось сверить пакеты: " + str(err))
    if not files:
        issues.append("Нет исходников навыков.")
    return files


def snapshot(root, config, installed):
    report = S.review(root, config, S.Matcher(root))
    issues = list(report["warnings"])
    rows = report["records"]
    index = evidence(root, config, list(config["objects"]), rows, issues)
    docs, refs, _ = documents(root, "all", issues)
    lessons = {}
    for row in rows:
        doc = row["source"].rsplit(":", 1)[0]
        ident = doc + "#" + row["quote_hash"]
        lessons[ident] = {
            "source": row["source"],
            "content": L.digest(
                L.encode([row[k] for k in ("problem", "fix", "check", "rule", "topic")])
            ),
        }
    cards = {}
    for (area, source), values in index.items():
        for key, text in values:
            if key.startswith("journal/"):
                continue
            cards[key] = {"source": source, "content": L.digest(text.encode())}
    return {
        "schema": 1,
        "lessons": lessons,
        "cards": cards,
        "anchors": dict(Counter(area for area, _ in index)),
        "proposals": {
            p["id"]: p["path"] + " · " + p["status"] for p in report["proposals"]
        },
        "analogies": {
            p["id"]: (p["decision"] or {}).get("action", "pending")
            for p in report["pairs"]
        },
        "method": report["search"],
        "docs": docs,
        "refs": refs,
        "skills": deployed(root, installed, issues),
        "warnings": list(dict.fromkeys(issues)),
    }


def changes(before, after):
    def simplified(x):
        return x["content"] if isinstance(x, dict) and "content" in x else x

    return {
        "added": sorted(after.keys() - before.keys()),
        "updated": sorted(
            k
            for k in after.keys() & before.keys()
            if simplified(after[k]) != simplified(before[k])
        ),
        "removed": sorted(before.keys() - after.keys()),
    }


def document_changes(before, after):
    """Track content once even when the same commit is merged into another branch."""
    events = changes(before, after)
    seen = set(before.values())
    for kind in ("updated", "added"):
        unique = []
        for key in events[kind]:
            if after[key] not in seen:
                unique.append(key)
                seen.add(after[key])
        events[kind] = unique
    kept = set(after.values())
    events["removed"] = list(
        {
            before[key]: key for key in events["removed"] if before[key] not in kept
        }.values()
    )
    return events


def overview(now, prev):
    print("Сенешаль ·", "сравнение с " + prev["at"] if prev else "первый срез")
    print(
        "Журнал Анны C1 · уникальных наблюдений",
        len(now["lessons"]),
        "· карточек по объектам",
        len(now["cards"]),
        "· отдельных ссылок после объединения",
        now["anchors"],
    )
    print(
        "Предложения",
        len(now["proposals"]),
        *[v.split("/")[-1] for v in now["proposals"].values()][:4],
    )
    print(
        "Аналогии", dict(Counter(now["analogies"].values())), "· поиск", now["method"]
    )
    print(
        "Материалы · без повторов",
        len(set(now["docs"].values())),
        "· по источникам",
        dict(Counter(k.split(":", 1)[0] for k in now["docs"])),
    )
    print(
        "Навыки · пакетов",
        len({f.split("/")[0] for f in now["skills"]}),
        "· файлов",
        len(now["skills"]),
    )
    if prev:
        if "setbacks" in now:
            if "setbacks" not in prev:
                print("Отрицательный опыт · исходный срез", len(now["setbacks"]))
            else:
                for event, ids in changes(prev["setbacks"], now["setbacks"]).items():
                    if ids:
                        print("Отрицательный опыт", event, len(ids), "·", ", ".join(ids[:5]))
        for field in ("lessons", "cards", "proposals", "analogies", "skills", "docs"):
            if field == "docs":
                before, after = set(prev["refs"]), set(now["refs"])
                if not after or before - after or (after - before) - USTYE_PATHS.keys():
                    print("Неполный набор веток, сравнение документов пропущено.")
                    continue
                if after - before:
                    print("Первое подключение, исходные материалы:", sorted(after - before))
                    common = {k: v for k, v in now[field].items()
                              if k.partition(":")[0] not in after - before}
                    diff_items = document_changes(prev[field], common)
                else:
                    diff_items = document_changes(prev[field], now[field])
            else:
                diff_items = changes(prev[field], now[field])
            for event, keys in diff_items.items():
                if not keys:
                    continue
                names = []
                for key in keys[:5]:
                    value = now[field].get(key, prev[field].get(key))
                    if field in ("lessons", "cards"):
                        names.append(value["source"])
                    elif field == "proposals":
                        names.append(value)
                    else:
                        names.append(key)
                if field == "docs":
                    print(
                        "Документы",
                        event,
                        dict(Counter(k.split(":", 1)[0] for k in keys)),
                    )
                print(field, event, len(keys), "·", ", ".join(names))
    for warning in now["warnings"][:8]:
        print("Проверить ·", warning)
    if len(now["warnings"]) > 8:
        print("Всего предупреждений", len(now["warnings"]))


def weekly(root, now, save):
    index = L.safe(root, OUT / "latest.json")

    def update():
        prev = json.loads(L.read(index)) if index.exists() else None
        if prev and prev.get("schema") != now["schema"]:
            raise ValueError("Нужна сверка формата снимка.")
        overview(now, prev)
        if not save:
            return
        if now["warnings"]:
            print("Есть предупреждения, исходная точка сохранена без замены.")
            return
        if prev and {k: v for k, v in prev.items() if k != "at"} == now:
            print("Состав не изменился.")
            return
        state = dict(now, at=datetime.now(UTC).isoformat(timespec="seconds"))
        payload = L.encode(state)
        if len(payload) > L.MAX:
            raise ValueError("Превышен размер сводки.")
        history = L.safe(root, OUT / "history")
        history.mkdir(exist_ok=True)
        L.write_once_changed(
            L.safe(root, OUT / "history" / (L.digest(payload) + ".json")), payload
        )
        L.write_once_changed(index, payload)
        print("Локальная сводка сохранена.")

    if save:
        L.safe(root, OUT).mkdir(exist_ok=True, parents=True)
        with L.lock(L.safe(root, OUT / ".lock")):
            update()
    else:
        update()


def main():
    parser = argparse.ArgumentParser(description="Сенешаль · локальный указатель опыта")
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("find")
    find.add_argument("scope", choices=SCOPES)
    find.add_argument("query", nargs="+")
    report = sub.add_parser("weekly")
    report.add_argument("--save", action="store_true")
    args = parser.parse_args()
    config = json.loads(L.read(S.CONFIG))
    if config["project"] != "seneshal":
        raise ValueError("Другой проект.")
    import negative

    if args.command == "find":
        hits, warnings = lookup(ROOT, args.scope, " ".join(args.query), config)
        for name, excerpt in hits:
            print(name, excerpt, sep="\n")
        if not hits:
            print("Совпадений нет.")
        for warning in warnings[:3]:
            print("Проверить ·", warning)
        negative.hint(ROOT, args.scope, " ".join(args.query))
    else:
        now = snapshot(ROOT, config, Path.home() / ".codex/skills")
        rows, issues = negative.inventory(ROOT)
        now["setbacks"] = {
            r["id"]: L.digest(L.encode({k: v for k, v in r.items() if k != "refs"}))
            for r in rows
        }
        now["warnings"].extend("Отрицательный опыт · " + s for s in issues)
        weekly(ROOT, now, args.save)
        return int(bool(now["warnings"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
