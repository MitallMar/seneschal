"""Сквозная проверка на новой изолированной копии. Запуск без параметров."""
from contextlib import closing
from pathlib import Path
import json
import os
import re
import sqlite3
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stand
from stand import f, journal, storage, require, MAKER, STUDIO
from memory import compare_snapshot

VALUES = {
    "decision": "янтарное стекло",
    "result": "Стекло установлено. Устойчивость крепления подтвердить не удалось.",
    "partial": "Мастеру поправить крепление, снова проверить и показать макет.",
}
EXITS = {"inside": 61, "after": 62}


def interrupt(name, where):
    # Дочерний процесс может открыть только именованную копию этой пробы.
    require(re.fullmatch("run-[0-9a-f]{10}", name), "Неверная копия")
    root = storage.secure_path(stand.HOME / name)
    with closing(storage.connect(root / "trial.sqlite", write=True)) as db:
        require(f.current(db)["stage"] == "waiting", "Не исходная редакция")
        if where == "inside":
            def stop(sql):
                if sql == "COMMIT":
                    os._exit(EXITS["inside"])
            db.set_trace_callback(stop)
        require(not f.drain(db, root), "Отклонено")
        require(f.current(db)["stage"] == "decision", "Не записано решение")
        os._exit(EXITS["after"])


def verify_replay(db):
    with closing(sqlite3.connect(":memory:")) as copy:
        copy.row_factory = sqlite3.Row
        db.backup(copy)
        copy.execute("PRAGMA foreign_keys=ON")
        with copy:
            count = journal.replay(copy)
        compare_snapshot(db, copy)
        storage.integrity(copy)
        return count


def run():
    source = stand.Source()
    root = stand.fresh("run")
    print(root, flush=True)
    stand.create_copy(root, source)
    before = root / "before.sqlite"
    checksum = storage.sha(before.read_bytes())
    trial = root / "trial.sqlite"
    trace = []

    def step(db, stage):
        card, = f.refresh(db, source, root)["cards"]
        row = f.current(db)
        require(row["stage"] == stage and card["fact"] == row["id"] and
                card["next"] == row["follow"] and card["state"] == row["display"], "Неверный шаг")
        recipients = [stand.NAMES[i] for i in stand.IDS if f.inbox(db, i)]
        require(recipients == ([stand.NAMES[row["to"]]] if row.get("to") else []), "Адресат")
        trace.append(dict(stage=stage, fact=row["id"], next=card["next"], result=card["result"],
                          recipient=recipients, reads=len(source.opened)))

    with closing(storage.connect(trial, write=True)) as db:
        step(db, "waiting")
        decision = source.send(db, "decision", VALUES["decision"])
        f.put(root, STUDIO, decision)
        # У приёмника пока нет никакой отметки. Обрыв после сверки, до выдачи квитанции.
        require(not f.scan(db, source, root), "Ошибка при чтении")
        require(not f.inbox(db, MAKER), "Преждевременная передача")
    for where, code in EXITS.items():
        process = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", __file__,
                                  "--interrupt", root.name, where], timeout=20)
        require(process.returncode == code, "Не воспроизведён обрыв")
        with closing(storage.connect(trial, write=True)) as db:
            counts = storage.integrity(db)
            committed = where == "after"
            require(counts["changes"] == 1 + committed and bool(f.inbox(db, MAKER)) == committed,
                    "Неполная транзакция")
            if committed:
                try:
                    f.read_view(db, root)
                except ValueError as exc:
                    require("отстал" in str(exc), "Ожидался старый снимок")
                else:
                    raise ValueError("Разрешена выдача предыдущей версии")
            trace.append(dict(interruption=where, changes=counts["changes"]))
    with closing(storage.connect(trial, write=True)) as db:
        f.put(root, STUDIO, decision)
        f.put(root, STUDIO, dict(decision, ticket="a"*64))
        step(db, "decision")
        message = f.inbox(db, MAKER)
        require(VALUES["decision"] in message["title"] and message["version"] == "v2", "Нет решения")
        require(len(message["history"]) == 2, "Повторная выдача")
    for kind in list(f.STEPS)[1:]:
        with closing(storage.connect(trial, write=True)) as db:
            data = source.send(db, kind, VALUES.get(kind, ""))
            if kind != "result":  # Мастер забыл передать итог. Есть только реплика источника.
                f.put(root, f.STEPS[kind][1], data)
            step(db, kind)

    with closing(storage.connect(trial, write=True)) as db:
        prior = storage.integrity(db)
        previous = len(source.opened)
        step(db, "noted")
        require(len(source.opened) == previous and prior == storage.integrity(db), "Повтор")
        recovered = db.execute("""SELECT count(*) FROM observations o JOIN turns v ON
            v.t=o.t AND v.uid=json_extract(o.value,'$.turn') JOIN reviews r ON r.t=v.t AND r.n=v.n
            JOIN facts a ON a.change=r.change WHERE o.what='pilot.reconstructed'
            AND json_extract(a.extra,'$.stage')='result'""").fetchone()[0]
        require(recovered == 1, "Не восстановлен пропуск")
        final = f.current(db)
        require(final["owner"] == MAKER and final["left"] == "крепление",
                "Потерян остаток")
        count = verify_replay(db)
        brief = f.lookup.concise(db, "макет маяка")
        require(VALUES["partial"] in brief and VALUES["decision"] in brief, "Нет ответа из памяти")
        f.mail.atomic(root / "Память.txt", brief.encode())
        trace.append(dict(replayed=count, unchanged_reads=len(source.opened)-previous,
                          recovered=recovered, active=prior))

    # Отключение — открыть исходную копию в отдельной папке без очереди пробы.
    rollback = root / "rollback"
    with closing(storage.connect(before)) as original:
        storage.copy_db(original, rollback / "restored.sqlite")
        with closing(storage.connect(rollback / "restored.sqlite")) as db:
            compare_snapshot(original, db)
            require(not f.inbox(db, MAKER), "После отката осталось поручение")
            f.publish(db, rollback, {})
            require(f.read_view(db, rollback)["cards"][0]["fact"] == f.WORK, "Не восстановлен обзор")
            require(f.current(db)["version"] == "v1", "Не восстановлена версия")
    require(storage.sha(before.read_bytes()) == checksum, "Изменена исходная копия")
    trace.append(dict(rollback="v1", original_unchanged=True))
    f.mail.atomic(root / "Проверка.json", json.dumps(trace, ensure_ascii=False, indent=2).encode())
    print(storage.encode(trace[-2:]))
    print(final["follow"])


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    elif len(sys.argv) == 4 and sys.argv[1] == "--interrupt" and sys.argv[3] in EXITS:
        interrupt(*sys.argv[2:])
    else:
        sys.exit("Запустите без аргументов")
