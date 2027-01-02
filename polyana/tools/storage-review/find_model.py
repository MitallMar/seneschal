"""Read the local model catalogue without downloading or modifying weights."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import sys


def digest(path):
    before = path.stat()
    with path.open('rb') as stream:
        result = hashlib.file_digest(stream, "sha256").hexdigest()
    after = path.stat()
    def signature(s):
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns
    if signature(before) != signature(after):
        raise RuntimeError(f"Файл изменился при чтении {path}")
    return result


def search(root, args):
    index = json.loads((root / "_registry" / "catalog.json").read_text("utf-8-sig"))
    if index.get("version") != 1:
        raise ValueError("Неизвестный формат каталога")
    terms = [v.casefold() for v in args.query]
    seen = set()
    for entry in index["items"]:
        if args.shared and entry["area"] != "shared":
            continue
        if args.size is not None and entry["size"] != args.size:
            continue
        if args.sha256 and entry.get("sha256") and args.sha256 != entry["sha256"]:
            continue
        label = " ".join([entry["path"], entry["area"], entry.get("source",""),
                          entry.get("revision",""), *entry.get("users",[])]).casefold()
        if not all(word in label for word in terms):
            continue
        path = Path(entry["path"])
        if entry["area"] == "shared":
            if path.anchor or ".." in path.parts or ":" in entry["path"]:
                raise ValueError("Ожидается относительный путь к общему файлу")
            path = root / path
        elif not path.is_absolute():
            raise ValueError("Ожидается полный путь к внешнему файлу")
        item = dict(entry, path=str(path))
        try:
            s = path.stat()
            key = (s.st_dev, s.st_ino)
            if key in seen:
                continue
            seen.add(key)
            if not path.is_file() or s.st_size != entry["size"]:
                item["status"] = "изменился размер"
            elif args.verify or args.sha256:
                current = digest(path)
                item["measured"] = current
                if current != entry.get("sha256", current) or (args.sha256 and current != args.sha256):
                    item["status"] = "SHA-256 отличается"
                else:
                    item["status"] = "проверен" if args.sha256 or entry.get("sha256") else "измерен"
            else:
                item["status"] = "по описи"
        except OSError:
            item["status"] = "недоступен"
        yield item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="*", help="слова в имени, источнике или профиле")
    parser.add_argument("--library", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--size", type=int, help="точный размер в байтах")
    parser.add_argument("--sha256", type=str.lower, help="ожидаемый SHA-256")
    parser.add_argument("--shared", action="store_true", help="только общие модели")
    parser.add_argument("--verify", action="store_true", help="перечитать найденные файлы")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.sha256 and not re.fullmatch("[0-9a-f]{64}", args.sha256):
        parser.error("Нужен SHA-256 из 64 шестнадцатеричных знаков")
    if args.sha256 and args.size is None and not args.query:
        parser.error("Укажите также --size или имя для ограничения чтения")
    items = list(search(args.library.resolve(strict=True), args))
    if args.json:
        print(json.dumps(items, ensure_ascii=False))
    elif not items:
        print("Совпадений в локальной описи нет. Проверьте новые загрузки и версии.")
    else:
        for i in items:
            print(i["status"], i["size"], i["path"])
            print("  ", i.get("measured") or i.get("sha256") or "хеш не измерен")
            if i.get("users"):
                print("  ", ", ".join(i["users"]))
    if not items:
        return 1
    if args.sha256:
        return 0 if any(i['status'] == 'проверен' for i in items) else 2
    return 2 if any(i["status"] not in ("по описи", "проверен", "измерен") for i in items) else 0


if __name__ == "__main__":
    sys.exit(main())
