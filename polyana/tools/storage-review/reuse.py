"""Локальный поиск стендов и библиотек. Без установки, запуска редакторов и сети."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys


def fold(value):
    return str(value).casefold().replace("ё", "е")


def path_key(path):
    return os.path.normcase(os.path.abspath(path)).casefold()


def package_key(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def default_registry():
    candidates = [Path(__file__).resolve().with_name("registry.json")]
    if os.name == "nt":
        candidates.append(Path(Path.home().anchor) / "Polyana/Tools/Reuse/registry.json")
    return next((p for p in candidates if p.is_file()), candidates[0])


def relative(root, value):
    ref = Path(value)
    if not value or ref.anchor or ":" in value or ".." in ref.parts:
        raise ValueError(f"Недопустимый путь {value}")
    return root / ref


def read_catalog(path):
    obj = load(path)
    if obj["version"] != 1:
        raise ValueError("Формат описи не поддерживается")
    roots = {k:Path(v) for k,v in obj["roots"].items()}
    if not all(p.is_absolute() for p in roots.values()):
        raise ValueError("Нужны полные пути корней")
    items = list(obj["items"])
    for extra in sorted(path.with_name("entries").glob("*.json")):
        items.append(load(extra))
    seen = set()
    for entry in items:
        key = entry["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*",key) or key in seen:
            raise ValueError(f"Повтор или неверный ID {key}")
        seen.add(key)
        if entry["kind"] not in ("stand", "tool", "python", "catalog", "cache"):
            raise ValueError(key)
        for k in ("title", "use", "probe"):
            if not isinstance(entry[k],str) or not entry[k].strip():
                raise ValueError(f"{key} — нет поля {k}")
        base = roots[entry["root"]]
        entry["location"] = relative(base, entry["path"])
        entry["checks"] = [relative(base,p) for p in entry.get("also",[])]
        if entry["kind"] == "python":
            entry["libraries"] = [relative(roots[k],p) for k,p in entry["sites"]]
            entry["checks"].extend(entry["libraries"])
        if entry.get("sha256") and not re.fullmatch(r"[0-9a-f]{64}",entry["sha256"]):
            raise ValueError(f"Неверный хеш {key}")
    return items, obj.get("queue")


def protected(queue):
    if not queue:
        return None
    try:
        db = sqlite3.connect(Path(queue).as_uri()+"?mode=ro",uri=True,timeout=5)
        try:
            rows = db.execute("SELECT path FROM files WHERE status IN ('pending','deleting')")
            return {path_key(row[0]) for row in rows}
        finally:
            db.close()
    except (sqlite3.Error,OSError,ValueError):
        return None


def inspect(entry, blocked, verify=False):
    for p in [entry["location"],*entry["checks"]]:
        if blocked is not None and path_key(p) in blocked:
            return f"в очереди — {p.name}"
        if not p.exists():
            return f"нет — {p.name}"
        if blocked is not None and path_key(p.resolve()) in blocked:
            return f"в очереди — {p.name}"
    if verify and entry.get("sha256"):
        with entry["location"].open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != entry["sha256"]:
            return "изменилась версия, сверить"
    return "найден" if blocked is not None else "очередь неизвестна"


def requirements(args):
    result = {}
    for arg in args:
        parts=arg.split("==")
        if (len(parts)>2 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",parts[0])
                or len(parts)==2 and not re.fullmatch(r"[\w.+!-]+",parts[1])):
            raise ValueError(f"Укажите имя дистрибутива или имя==версия вместо {arg}")
        key = package_key(parts[0])
        value = parts[1] if len(parts)==2 else None
        if key in result and result[key] != value:
            raise ValueError(f"Две версии {key}")
        result[key] = value
    return result


def versions(entry, needed):
    # Read metadata only. Never import another application's code or execute .pth.
    found = {}
    for folder in entry["libraries"]:
        for foldername, filename in (("*.dist-info", "METADATA"),("*.egg-info", "PKG-INFO")):
            for meta in folder.glob(foldername):
                # The hyphen in .dist-info belongs to the suffix, not the version.
                guess = package_key(meta.stem.rsplit("-",1)[0])
                if guess not in needed and package_key(meta.stem) not in needed:
                    continue
                try:
                    path = meta / filename if meta.is_dir() else meta
                    with path.open(encoding="utf-8",errors="replace") as stream:
                        fields = {}
                        for line in stream:
                            if not line.strip():
                                break
                            k, _, v = line.partition(":")
                            if k in ("Name","Version"):
                                fields[k] = v.strip()
                            if "Name" in fields and "Version" in fields:
                                break
                    key = package_key(fields["Name"])
                    if key in needed:
                        found.setdefault(key,set()).add(fields["Version"])
                except (KeyError,OSError):
                    continue
    return {k:sorted(v) for k,v in found.items()}


def search(args):
    entries, queue = read_catalog(args.registry)
    blocked = protected(queue)
    matches = []
    terms = [fold(s) for t in args.terms for s in t.split()] if args.mode=="find" else []
    need = requirements(args.terms) if args.mode=="env" else {}
    for item in entries:
        if args.mode=="env" and item["kind"]!="python":
            continue
        if args.kind and item["kind"]!=args.kind:
            continue
        if args.python and not (item.get("python","")+".").startswith(args.python+"."):
            continue
        text = fold(" ".join([item["id"],item["title"],item["use"],item["path"],
                               item.get("tags",""),item.get("python","")]))
        if not all(t in text for t in terms):
            continue
        state = inspect(item,blocked,args.verify)
        record = dict(id=item["id"],kind=item["kind"],title=item["title"],status=state,
                      path=str(item["location"]),use=item["use"],probe=item["probe"])
        if "python" in item:
            record["python"]=item["python"]
        if args.mode=="env":
            if state not in ("найден","очередь неизвестна"):
                continue
            actual=versions(item,need)
            missing=[name for name,ver in need.items() if not actual.get(name)
                     or len(actual[name])!=1 or ver and actual[name]!=[ver]]
            if missing:
                continue
            record["packages"]={k:v[0] for k,v in actual.items()}
        matches.append(record)
    return matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["find","env","check"], help="поиск, окружения, сверка описи")
    parser.add_argument("terms", nargs="*", help="слова для поиска либо имена пакетов")
    parser.add_argument("--registry", type=Path, default=default_registry())
    parser.add_argument("--python", help="например 3.12")
    parser.add_argument("--kind", choices=["stand","tool","python","catalog","cache"])
    parser.add_argument("--verify",action="store_true",help="дополнительно сверить закреплённые SHA-256")
    parser.add_argument("--json",action="store_true")
    args = parser.parse_args()
    if args.mode=="check" and args.terms:
        parser.error("check не принимает поисковые слова")
    try:
        matches = search(args)
    except (OSError,ValueError,TypeError,KeyError) as e:
        print("Проверьте локальную опись",e,file=sys.stderr)
        return 2
    issues=[r for r in matches if r["status"]!="найден"]
    if args.json:
        print(json.dumps(matches,ensure_ascii=False,indent=2))
    elif not matches:
        print("Совпадений в описи нет. Проверьте карту лабораторий и локальные кэши.")
    else:
        if args.mode=="check":
            print(f"Записей {len(matches)}, требуют проверки {len(issues)}")
        for r in (issues if args.mode=="check" else matches):
            print(f"{r['id']}  ·  {r['title']}  ·  {r['status']}")
            print(f"  {r['path']}")
            if r.get("packages"):
                print("  "+", ".join(f"{k} {v}" for k,v in sorted(r["packages"].items())))
            print("  "+r["use"])
            print("  "+r["probe"])
        if args.mode=="env":
            print("Пакеты сверены по метаданным. До работы проверьте импорт и короткую пробу.")
    if not matches:
        return 1
    return 2 if (args.mode=="check" and issues) or len(issues)==len(matches) else 0


if __name__=="__main__":
    sys.exit(main())
