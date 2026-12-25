"""Поиск по локальному реестру тредов. Нужен только Python 3."""
import argparse
import re
from pathlib import Path


INDEX = Path(__file__).with_name("INDEX.md")
CATALOG = INDEX.with_name("CATALOG.md")
HEADER = re.compile(r"### \[(.+)\]\(codex://threads/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\)")
PUBLIC = re.compile(r"### (.+) · `([0-9a-f]{8,32})`")
FIELDS = ("Суть", "Ключи", "История")


def normalize(text):
    return text.casefold().replace("ё", "е")


def read_cards(text, header=HEADER):
    seen = set()
    section = ""
    for block in re.split(r"(?m)(?=^#{2,3} )", text):
        if block.startswith("## "):
            section = block.splitlines()[0][3:].strip()
        elif block.startswith("### "):
            lines = block.strip().splitlines()
            match = header.fullmatch(lines[0])
            if not match or not section:
                raise ValueError(f"Проверьте заголовок и раздел {lines[0]}")
            title, thread_id = match.groups()
            if thread_id in seen:
                raise ValueError(f"Повтор ID {thread_id}")
            seen.add(thread_id)
            for field in FIELDS:
                prefix = f"- **{field}** "
                if not any(line.startswith(prefix) and line[len(prefix):].strip() for line in lines):
                    raise ValueError(f"В карточке «{title}» пропущено поле «{field}»")
            yield section, block.strip()
    if not seen:
        raise ValueError("В индексе нет карточек")


def public_cards(cards):
    """Личные карточки и локальные примечания остаются на компьютере."""
    result = []
    for section, card in cards:
        if ("только локально" in normalize(card)
                or normalize(section) in {"без раздела", "только локально"}):
            continue
        lines = [line for line in card.splitlines()
                 if not line.lstrip().startswith("- **Локально**")]
        result.append((section, "\n".join(lines)))
    return result


def export_catalog(cards):
    cards = public_cards(cards)
    if not cards:
        raise ValueError("Нет карточек для публикации")
    rows = ["# Сенешаль · Указатель обсуждений", "",
            "Ищите по теме, старому названию или коду через Ctrl+F. "
            "Код связывает карточку с локальным реестром Codex. "
            "[Поиск по нескольким словам](README.md)."]
    previous = None
    ids = [HEADER.fullmatch(card.splitlines()[0])[2].replace("-", "") for _, card in cards]
    for (section, card), key in zip(cards, ids):
        if section != previous:
            rows.extend(["", "## " + section])
            previous = section
        length = 8
        while any(other != key and other.startswith(key[:length]) for other in ids):
            length += 1
        first, body = card.split("\n", 1)
        title = HEADER.fullmatch(first)[1]
        rows.extend(["", f"### {title} · `{key[:length]}`", body.rstrip()])
    text = "\n".join(rows) + "\n"
    if re.search(r"(?i)codex:|https?://|[a-z]:[\\/]|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|"
                 r"[\w.+-]+@[\w.-]+\.\w+|gh[pousr]_\w{20,}|sk-[\w-]{20,}|PRIVATE KEY", text):
        raise ValueError("Проверьте ссылки, личные данные и секреты перед публикацией")
    if len(list(read_cards(text, PUBLIC))) != len(cards):
        raise ValueError("Количество карточек изменилось при экспорте")
    CATALOG.write_text(text, encoding="utf-8")
    return len(cards)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", nargs="*", help="Все слова должны встретиться в одной карточке")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Проверить структуру и уникальность ID")
    modes.add_argument("--export", action="store_true", help="Создать CATALOG.md для проверки перед публикацией")
    parser.add_argument("--public", action="store_true", help="Искать по CATALOG.md")
    args = parser.parse_args()
    if args.export and args.public:
        parser.error("Экспорт возможен только из INDEX.md")
    public = args.public or (not INDEX.exists() and not args.export)
    source = CATALOG if public else INDEX
    try:
        cards = list(read_cards(source.read_text(encoding="utf-8-sig"), PUBLIC if public else HEADER))
        if args.export:
            count = export_catalog(cards)
            print(f"Создан {CATALOG.name}. Карточек — {count}. Только локально — {len(cards) - count}.")
            return
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.check:
        print(f"Проверено карточек — {len(cards)}. ID уникальны.")
        return
    terms = normalize(" ".join(args.words)).split()
    found = False
    for section, card in cards:
        haystack = normalize(section + " " + card)
        if all(word in haystack for word in terms):
            found = True
            print(f"{section}\n{card}\n")
    if not found:
        print("Совпадений в реестре нет. Попробуйте часть слова или проверьте историю Codex.")


if __name__ == "__main__":
    main()
