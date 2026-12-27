"""Собирает автономное меню из местного указателя. Публиковать только исходник."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOCAL = HERE / "local"
REG = runpy.run_path(str(HERE / "search.py"))
ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
SENESCHAL = "https://github.com/MitallMar/seneschal/"
MAIN = "Устье · В работе"
DIARY = SENESCHAL + "blob/fed33e8f07f960d4236d6e04ddf7dac44eccd20b/ustye/FEEDBACK.md"


def row(name, link, terms="", tag=""):
    return ('<a class="item" href="' + escape(link, quote=True) + '" data-terms="'
            + escape(terms, quote=True) + '"><span>' + escape(name) + '</span>'
            + '<small>' + escape(tag) + '</small></a>')


def group(name, rows):
    return ('<details><summary>' + escape(name) + '<small>' + str(len(rows))
            + '</small></summary>' + ''.join(rows) + '</details>')


def cards():
    # Личные темы остаются в INDEX.md. Ссылки для перехода берём только из заголовков.
    src = REG["INDEX"].read_text(encoding="utf-8-sig")
    for section, block in REG["read_cards"](src):
        if section in {"Прочее", "Без раздела", "Только локально"}:
            continue
        if "только локально" in block.casefold() and not section.startswith("Устье · "):
            continue
        heading, body = block.split("\n", 1)
        title, key = REG["HEADER"].fullmatch(heading).groups()
        label = re.search(r"^- \*\*Название в меню\*\* (.+)$", body, re.M)
        if label:
            body += "\n" + title
            title = label[1]
        number = re.search(r"^- \*\*Номер\*\* (.+)$", body, re.M)
        if number and not title.startswith(number[1]):
            title = number[1] + " · " + title
        body = "\n".join(line for line in body.splitlines() if not line.startswith("- **Локально**"))
        yield section, title, key, body


def build():
    if not REG["INDEX"].is_file():
        raise SystemExit("Меню требует локального INDEX.md с адресами обсуждений.")
    groups = defaultdict(list)
    quick = []
    seen = set()
    for section, title, key, body in cards():
        seen.add(key)
        link = "codex://threads/" + key
        terms = " ".join((key, body.replace("\n", " ")))
        if section == MAIN:
            quick.append(row(title, link, terms, "Codex"))
        elif "тред не найден в выдаче Codex" in body:
            if key.startswith("01a28460"):
                groups["Архив"].append(row(title, DIARY, terms, "Блокнот · GitHub"))
            else:
                groups["Архив"].append(row(title, REG["INDEX"].as_uri(), terms, "Поиск · " + key[:8]))
        else:
            groups[section].append(row(title, link, terms, key[:8]))

    extra = LOCAL / "links.json"
    if extra.exists():
        for name, key in json.loads(extra.read_text(encoding="utf-8-sig")).items():
            if not ID.fullmatch(key):
                raise ValueError("Проверьте ID в local/links.json")
            if key not in seen:
                groups["Дополнительные ссылки"].append(row(name, "codex://threads/" + key, key, "Codex"))

    docs = []
    for name, path in [
        ("С чего начать", "polyana/ustye/START.md"),
        ("Память и решения", "polyana/ustye/README.md"),
        ("Задание ГДД 02", "polyana/ustye/GDD-02-TASK.md"),
        ("Решения Д01–Д15", "polyana/ustye/GDD-DISCUSSIONS.md"),
        ("Ответы после аудита", "polyana/ustye/GDD-AUDIT-02-DISCUSSION.md"),
        ("План прототипа", "polyana/ustye/PROTOTYPE-02-PLAN.md"),
        ("Семь лабораторий", "polyana/ustye/CHECKPOINT-01.md"),
        ("Карта репозитория", "NAVIGATION.md"),
    ]:
        target = ROOT / path
        if not target.is_file():
            raise FileNotFoundError(path)
        docs.append(row(name, target.as_uri(), path, "MD"))

    nav = (ROOT / "NAVIGATION.md").read_text(encoding="utf-8-sig")
    branches = []
    for section in re.split("^## ", nav, flags=re.M)[1:]:
        items = []
        for line in section.splitlines()[1:]:
            m = re.match(r"\| \[([^]]+)\]\(([^)]+)\) \| (.*) \|$", line)
            if not m:
                continue
            branch, url, desc = m.groups()
            if not url.startswith(SENESCHAL):
                raise ValueError("Неизвестный адрес ветки")
            caption = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", desc.split(" | ")[0])
            items.append(row(branch + " · " + caption.replace("`", ""), url, tag="↗"))
        if items:
            branches.append(group(section.splitlines()[0], items))
    chats = ''.join(group(name, groups[name]) for name in sorted(groups, key=lambda n: n == "Архив"))
    template = (HERE / "desk.html.in").read_text(encoding="utf-8")
    fields = {"quick": ''.join(quick), "docs": ''.join(docs), "groups": chats,
              "branches": ''.join(branches)}
    text = re.sub(r"@@([a-z]+)@@", lambda m: fields[m[1]], template)
    LOCAL.mkdir(exist_ok=True)
    target = LOCAL / "Устье.html"
    target.write_text(text, encoding="utf-8")
    print(target)


if __name__ == "__main__":
    build()
