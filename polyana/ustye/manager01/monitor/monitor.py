"""Local read-only feed for the Windows monitor. Never schedules or sends a turn."""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import os
import re
import sys
import time
from contextlib import closing, contextmanager

sys.path.insert(0,str(Path(__file__).resolve().parent))
import resources

MSK = timezone(timedelta(hours=3))
SECTION = "Устье · В работе"
DISPLAY = {"decision": "Нужен выбор", "ready": "Можно продолжить",
           "review": "На просмотре", "check": "Сверить", "active": "В работе",
           "fresh": "Обновлено"}
HIDDEN = {"finished", "cancelled", "paused", "transferred"}
ORDER = ("decision", "review", "ready", "active", "fresh", "check")
ICONS = {"book", "person", "magic", "sword", "paw", "shield", "office", "folder"}
UID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}")
IDFILE = "работы.json"
CURRENT = "Сейчас"
SOURCE = "Источник"
SUMMARY = "Сводка.txt"
SNAPSHOT = "Обзор.json"


def text(x, limit):
    if not isinstance(x, str) or len(x) > limit or any(ord(v) < 32 for v in x):
        raise ValueError("Неверное поле")
    return x.strip()


def check_record(r):
    allowed = {"id", "status", "stamp", "section", "title", "line", "result", "next",
               "icon", "case", "priority", "fact", "hold", "label"}
    if not isinstance(r, dict) or set(r)-allowed or not UID.fullmatch(str(r.get("id"))):
        raise ValueError("Неверная запись")
    if r.get("status") not in set(DISPLAY) | HIDDEN:
        raise ValueError("Неизвестный статус")
    if type(r.get("stamp")) is not int or r["stamp"] <= 0:
        raise ValueError("Нет времени")
    if type(r.get("priority", 0)) is not int or not 0 <= r.get("priority", 0) <= 100:
        raise ValueError("Неверный приоритет")
    if type(r.get("hold", False)) is not bool or r.get("icon", "folder") not in ICONS:
        raise ValueError("Неверная категория")
    for field in ("section", "title", "line", "result", "next", "fact", "case", "label"):
        text(r.get(field, ""), 1200 if field in ("result", "next") else 200)
    if r["status"] in DISPLAY and not all(r.get(k, "").strip() for k in ("title", "line", "result", "next")):
        raise ValueError("Не хватает сведений для показа")
    return r


def load_records(path):
    if not path.exists():
        return {}
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("Ожидался список результатов")
    records = {check_record(r)["id"]: r for r in rows}
    if len(records) != len(rows):
        raise ValueError("Повтор записи")
    return records


def atomic(path, body):
    """Replace only this monitor's fixed files, never remove unrelated files."""
    if path.name not in {SUMMARY, SNAPSHOT, IDFILE} or path.is_symlink():
        raise ValueError("Недопустимый путь")
    tmp = path.with_name(path.name+".part")
    if tmp.is_symlink():
        raise ValueError("Недопустимая ссылка")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        f.write(body)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def folder(path):
    path.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or getattr(path, "is_junction", lambda:False)():
        raise ValueError("Переадресованный каталог")
    return path


@contextmanager
def locked(base):
    import msvcrt
    with (base/"monitor.lock").open("a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def as_msk(epoch):
    return datetime.fromtimestamp(epoch, MSK)


def clean_name(name):
    name = " ".join((name or "").split())[:140]
    m = re.match(r"^(\d{1,4}) · \d\d\.\d\d · (.+)$", name)
    return (m[1], m[2]) if m else ("", name or "Новый тред")


def memory_sources(storage):
    """Only intake metadata, current source keys and evidence from the local review."""
    with closing(storage.connect()) as db:
        db.execute("BEGIN")
        people = {r["uuid"]:dict(r) for r in db.execute(
            "SELECT uuid,alias,role,root,updated,title,checked,error FROM threads")}
        indexed = db.execute("SELECT min(checked) FROM threads WHERE role='review'").fetchone()[0]
        facts = {r[0] for r in db.execute(f"SELECT id FROM {storage.SELECTED}")}
    return people, facts, indexed


def sources_for(cards, home):
    """Include just the basis of selected open items, without the thread archive."""
    path = home / "stage04/2026-12-29/cases.txt"
    if not path.is_file():
        return
    data = path.read_text(encoding="utf-8").splitlines()
    for item in cards:
        key = item.get("case", "")
        if not re.fullmatch(r"[0-9]{2}", key) or not 1 <= int(key) <= len(data):
            continue
        columns = data[int(key)-1].split("|")
        if len(columns) == 7 and item.get("fact") in columns[6].split():
            item["basis"] = dict(topic=columns[1], body=columns[4], step=columns[5])


def section_rows(listing):
    return {uid:m for uid,m in listing.items() if not m.get("archived")
            and (m.get("section") or {}).get("name") == SECTION and UID.fullmatch(uid)}


def select(listing, people, records, facts, now, new_roots):
    cutoff = now.date()-timedelta(days=1)
    result = []
    for uid, meta in section_rows(listing).items():
        known = people.get(uid)
        if known:
            if known["role"] not in ("review", "reports") or known["root"] != meta["cwd"]:
                continue
        elif meta["cwd"] not in new_roots:
            continue
        updated = int(meta["updatedAt"])
        r = records.get(uid)
        recent = cutoff <= as_msk(updated).date() <= now.date()
        reports = bool(known and known["role"] == "reports")
        if not r:
            # Closed, already-analysed history is not new activity.
            if reports or not recent or (known and updated <= (known.get("updated") or 0)):
                continue
        elif r["status"] in HIDDEN:
            continue
        elif not (recent or (r.get("hold") and updated <= r["stamp"]) or as_msk(r["stamp"]).date() >= cutoff):
            continue
        number, raw = clean_name(meta.get("name") or (known or {}).get("title"))
        changed = not r or updated > r["stamp"]
        invalid = bool(known and known.get("error")) or bool(r and r.get("fact") and r["fact"] not in facts)
        status = "check" if invalid else ("fresh" if changed else r["status"])
        item = {"id":uid, "number":number, "name":raw, "state":status,
                "status":DISPLAY[status], "title":(r or {}).get("title",raw),
                "section":(r or {}).get("section","Рабочий тред"),
                "icon":(r or {}).get("icon","folder"), "priority":(r or {}).get("priority",0),
                "time":updated, "date":as_msk(updated).strftime("%d.%m"),
                "limited":reports, "unverified":changed or invalid,
                "source":(r or {}).get("label","Список рабочих тредов"),
                "case":(r or {}).get("case","")}
        if changed or invalid:
            item.update(line="Нужна новая сверка" if invalid else "Есть изменения после сводки" if r else "Новая активность в рабочем разделе",
                        result="Сведения из памяти требуют проверки." if invalid else
                        "Тред изменился после последней записи. Содержание новых сообщений не читалось." if r else
                        "Тред появился в рабочем разделе. Подтверждённого итога пока нет.",
                        next="Проверить последний доступный отчёт." if reports else
                        "Открыть обсуждение и посмотреть последнее решение.",
                        source="Только метаданные", case="")
        else:
            item.update(line=r["line"],result=r["result"],next=r["next"],fact=r.get("fact",""))
        result.append(item)
    return sorted(result, key=lambda x:(-x["priority"] if not x["unverified"] else -50,
                    ORDER.index(x["state"]),-x["time"],x["id"]))


def summary(cards, stamp, stats=None, *, include_steps=False):
    lines = ["Устье · "+stamp.strftime("%d.%m.%Y, %H:%M")+" МСК"]
    if not cards:
        lines.append("Актуальных тем в рабочем разделе нет.")
    for state,label in [({"decision"},"Нужен выбор"),({"review"},"На просмотре"),
                        ({"ready"},"Можно продолжить"),({"active"},"В работе"),
                        ({"fresh","check"},"Сверить")]:
        picks = [x for x in cards[:7] if x["state"] in state]
        if include_steps:
            for card in picks:
                lines.append(f"{label} — {card['title']}. {card['result']} {card['next']}")
        elif picks:
            lines.append(label+" — "+", ".join((("№"+x["number"]+" ") if x["number"] else "")
                        + x["title"] for x in picks)+".")
    if len(cards)>7:
        lines.append("Ещё тем в мониторе — "+str(len(cards)-7)+".")
    if stats is not None:
        lines.extend(["",*resources.describe(stats)])
    return "\n".join(lines)


def save(base, cards, stamp, checked, stats=None, *, include_steps=False):
    dest=folder(base/CURRENT)
    data={"schema":1,"updated":stamp.isoformat(timespec="seconds"),"memory":checked,
          "cards":cards,"resources":stats,"brief":summary(cards,stamp,stats,include_steps=include_steps)}
    raw=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
    if len(raw.encode("utf-8"))>3000000:
        raise ValueError("Превышен размер снимка")
    atomic(dest/SNAPSHOT,raw)
    atomic(dest/SUMMARY,data["brief"]+"\n")
    return data


def register(patch, records, people, live, roots, clock):
    check_record(patch)
    uid=patch["id"]
    row=people.get(uid)
    if uid not in live or (row and (row["role"] not in ("review","reports") or
                           row["root"]!=live[uid]["cwd"])):
        raise ValueError("Не подтверждён источник")
    if not row and (uid not in section_rows(live) or live[uid]["cwd"] not in roots):
        raise ValueError("Источник вне рабочего проекта")
    if records.get(uid)==patch:
        return False
    if uid in records and patch["stamp"]<=records[uid]["stamp"]:
        raise ValueError("Итог не новее сохранённого")
    if patch["stamp"]>clock+60 or patch["stamp"]<live[uid]["updatedAt"]:
        raise ValueError("Сверьте время источника")
    records[uid]=patch
    return True


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--record",action="store_true",help="Один итог из JSON в stdin")
    parser.add_argument("--brief",action="store_true",help="Показать сводку после обновления")
    opt=parser.parse_args()
    base=Path(__file__).resolve().parent
    settings=json.loads((base/"install.json").read_text(encoding="utf-8-sig"))
    root=Path(settings["work"]).resolve(strict=True)
    if not (root/"manager01/memory/storage.py").is_file():
        raise RuntimeError("Путь к памяти недоступен")
    sys.path.insert(0,str(root/"manager01/memory"))
    import history, storage
    os.environ["PATH"]=str(Path(settings["codex"]).parent)+os.pathsep+os.environ.get("PATH","")
    with locked(base):
        people,facts,checked=memory_sources(storage)
        src=folder(base/SOURCE)/IDFILE
        records=load_records(src)
        with history.Codex() as api:
            live=history.directory(api)
        if not live or (people and not set(people).intersection(live)):
            raise ValueError("Не удалось подтвердить реестр")
        roots={str(root),str(root.parent.parent)}
        if opt.record:
            patch=json.load(sys.stdin.buffer)
            if register(patch,records,people,live,roots,time.time()):
                atomic(src,json.dumps(list(records.values()),ensure_ascii=False,indent=2)+"\n")
        stamp=datetime.now(MSK)
        cards=select(live,people,records,facts,stamp,roots)
        sources_for(cards,storage.HOME)
        stats=resources.collect(storage.REPO,base/SOURCE,stamp,people)
        snapshot=save(base,cards,stamp,checked,stats)
        if opt.brief:
            print(snapshot["brief"])


if __name__=="__main__":
    main()
