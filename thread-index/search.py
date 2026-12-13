"""Поиск по локальному реестру тредов. Нужен только Python 3."""
import argparse
import re
from pathlib import Path


INDEX = Path(__file__).with_name("INDEX.md")
HEADER = re.compile(r"### \[(.+)\]\(codex://threads/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\)")
FIELDS = ("Суть", "Ключи", "История")


def normalize(text):
    return text.casefold().replace("ё", "е")


def read_cards(text):
    seen = set()
    section = ""
    for block in re.split(r"(?m)(?=^#{2,3} )", text):
        if block.startswith("## "):
            section = block.splitlines()[0][3:].strip()
        elif block.startswith("### "):
            lines = block.strip().splitlines()
            match = HEADER.fullmatch(lines[0])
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", nargs="*", help="Все слова должны встретиться в одной карточке")
    parser.add_argument("--check", action="store_true", help="Проверить структуру и уникальность ID")
    args = parser.parse_args()
    try:
        cards = list(read_cards(INDEX.read_text(encoding="utf-8-sig")))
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
