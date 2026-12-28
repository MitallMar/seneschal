"""Read the project map without launching any production tool."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "outputs/workflows"
PREFIX = "https://github.com/MitallMar/seneschal/blob/"
FIELDS = ("Взять", "Передать", "Проверить", "Открыть", "Дальше", "Поиск")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
PINS = {
    "df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2": "codex/dolya-iskatelya",
    "6bec78f87ed309c46cbf436451e013d631d12fde": "unreal-blender",
    "65a7911bdd8b92417859a934b980150bc478f4d9": "codex/cavern05-smooth",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8")


def split_links(text):
    pairs = LINK.findall(text)
    require(
        pairs and " · ".join(f"[{a}]({b})" for a, b in pairs) == text,
        f"Ссылка повреждена — {text}",
    )
    return pairs


def read_map(text):
    cards = {}
    groups = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
    for group, body in zip(groups[1::2], groups[2::2], strict=True):
        parts = re.split(r'^<a id="([a-z]+)"></a>\n### (.+)$', body, flags=re.MULTILINE)
        require(len(parts) > 1 and not parts[0].strip(), group)
        for key, title, lines in zip(
            parts[1::3], parts[2::3], parts[3::3], strict=True
        ):
            require(key not in cards, f"Повтор ID — {key}")
            values = lines.strip().splitlines()
            require(len(values) == len(FIELDS), title)
            for i, label in enumerate(FIELDS):
                prefix = f"- {label} — "
                require(
                    values[i].startswith(prefix) and values[i][len(prefix) :].strip(),
                    title + " / " + label,
                )
                values[i] = values[i][len(prefix) :]
            start, end, check, paths, edges, tags = values
            cards[key] = {
                "key": key,
                "group": group,
                "title": title,
                "start": start,
                "end": end,
                "check": check,
                "links": split_links(paths),
                "next": split_links(edges),
                "tags": tags,
            }
    require(cards and text.count("### ") == len(cards), "Потеряны карточки")
    for key, c in cards.items():
        edges = c["next"]
        require(len(set(edges)) == len(edges), key)
        for title, link in edges:
            require(
                link.startswith("#")
                and link[1:] in cards
                and cards[link[1:]]["title"] == title
                and link[1:] != key,
                f"{key} → {link}",
            )
        c["next"] = [link[1:] for _, link in edges]
    trails = {}
    for label, sequence in re.findall(
        r"^- (.+?) → (.+)$", groups[0], flags=re.MULTILINE
    ):
        steps = split_links(sequence.replace(" → ", " · "))
        require(label not in trails and len(steps) > 1, label)
        previous = None
        for _, address in steps:
            key = address[1:]
            require(
                address.startswith("#")
                and key in cards
                and (not previous or key in cards[previous]["next"]),
                f"{label} / {address}",
            )
            previous = key
        trails[label] = [(name, path[1:]) for name, path in steps]
    require(trails, "Нужны примеры маршрутов")
    return cards, trails


def inventory(cards, partial=False):
    local = set()
    remote = set()
    trees = {}
    missing = []
    for c in cards.values():
        for _, address in c["links"]:
            if address.startswith(PREFIX):
                sha, path = address[len(PREFIX) :].split("/", 1)
                require(
                    sha in PINS
                    and re.fullmatch(r"[\w./-]+", path)
                    and ".." not in path,
                    address,
                )
                if sha not in trees:
                    try:
                        trees[sha] = set(
                            git("ls-tree", "-r", "--name-only", sha).splitlines()
                        )
                    except subprocess.CalledProcessError:
                        if not partial:
                            raise
                        missing.append(PINS[sha])
                        trees[sha] = None
                if trees[sha] is not None:
                    require(path in trees[sha], address)
                    remote.add((sha, path))
            else:
                p = (HERE / address).resolve()
                require(
                    address.startswith("../../")
                    and p.is_relative_to(ROOT)
                    and p.is_file(),
                    address,
                )
                local.add(p.relative_to(ROOT).as_posix())
    expected = {}
    for category, pattern in (
        ("ustye", "polyana/ustye/*/README.md"),
        ("skills", "polyana/codex-skills/packages/*/SKILL.md"),
    ):
        files = {p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern)}
        require(files and not files - local, f"Вне карты — {sorted(files - local)}")
        expected[category] = len(files)
    return {
        "cards": len(cards),
        "links": sum(len(c["next"]) for c in cards.values()),
        **expected,
        "local_files": len(local),
        "branch_files": len(remote),
        "not_checked": missing,
    }


def words(text):
    return set(re.findall(r"[a-zа-я0-9]+", text.lower().replace("ё", "е")))


def find(cards, query):
    tokens = words(query)
    matches = []
    for c in cards.values():
        primary = words(" ".join([c["key"], c["title"], c["tags"]]))
        other = words(
            " ".join(
                [c["start"], c["end"], c["check"], *(label for label, _ in c["links"])]
            )
        )
        if tokens and tokens <= primary | other:
            matches.append((len(tokens & primary), c))
    return [c for _, c in sorted(matches, key=lambda pair: -pair[0])]


def build(cards, stats, trails):
    require(not stats["not_checked"], "Для сборки нужны закреплённые версии веток")
    for c in cards.values():
        c["links"] = [
            [
                name,
                path
                if path.startswith(PREFIX)
                else "../../"
                + quote((HERE / path).resolve().relative_to(ROOT).as_posix()),
            ]
            for name, path in c["links"]
        ]
    data = json.dumps(
        {"cards": cards, "stats": stats, "trails": trails}, ensure_ascii=False
    ).replace("<", r"\u003c")
    html = (HERE / "page.html").read_text(encoding="utf-8")
    require(html.count("/*MAP*/") == 1, "Шаблон карты")
    OUT.mkdir(parents=True, exist_ok=True)
    require(
        OUT.resolve() == OUT and (OUT / "index.html").resolve() == OUT / "index.html",
        "Проверь каталог результата",
    )
    (OUT / "index.html").write_text(html.replace("/*MAP*/", data), encoding="utf-8")
    print(OUT / "index.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["find", "check", "build"])
    parser.add_argument("query", nargs="*")
    parser.add_argument(
        "--partial",
        action="store_true",
        help="Report unavailable commits for check only",
    )
    args = parser.parse_args()
    cards, trails = read_map((HERE / "MAP.md").read_text(encoding="utf-8"))
    if args.command == "find":
        matches = find(cards, " ".join(args.query))
        if not matches:
            sys.exit("Совпадений нет. Уточните ключевое слово или откройте MAP.md.")
        for c in matches[:4]:
            print(f"{c['title']} · MAP.md#{c['key']}")
            address = c["links"][0][1]
            print(
                address
                if address.startswith(PREFIX)
                else (HERE / address).resolve().relative_to(ROOT).as_posix()
            )
            print(c["check"])
        return
    stats = inventory(cards, args.partial and args.command == "check")
    print(json.dumps(stats, ensure_ascii=False))
    if args.command == "build":
        build(cards, stats, trails)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        sys.exit(f"Проверка карты прервана — {err}")
