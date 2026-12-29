"""Испытание смены адреса на копии. Два независимых журнала, часы заданы сценарием."""
from contextlib import closing
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idle_demo as example
import daily
import daily_stand as threads
from daily_stand import FIRST, SECOND, THIRD, database
from stand import STUDIO, history, journal, storage, require
from memory import compare_snapshot

MORNING = int(datetime(2026, 12, 30, 8, tzinfo=storage.MSK).timestamp())
DAY = 86400


def copy_before_post(root, db, chat):
    for name, connection in (("desk", db), ("history", chat)):
        with closing(database(root / f"{name}-before.sqlite", create=True)) as target:
            connection.backup(target)
            require(list(connection.iterdump()) == list(target.iterdump()), "Дефект копии")


def interrupt(folder):
    require(re.fullmatch("daily-[0-9a-f]{10}", folder), "Неизвестный прогон")
    root = example.stand.HOME / folder

    def stop(phase, _):
        if phase == "posted":
            os._exit(63)

    with closing(storage.connect(root / "trial.sqlite")) as memory, \
            closing(database(root / "desk.sqlite")) as db, \
            closing(database(root / "history.sqlite")) as chat:
        require(daily.tick(db, chat, MORNING+180, daily.snapshot(memory), stop) == "confirmed",
                "Не было выдачи")
        raise ValueError("Обрыв не сработал")


def answer(memory, source, stamp):
    """На пропущенном дне автор разрешил один из двух вопросов."""
    source.pair("После перевозки макет проверяет мастер.", "Принял ответ.", stamp)
    require(not history.sync(memory, source, aliases={STUDIO})["problems"], "Нет сверки")
    batch, receipt = history.collect(memory, source, STUDIO, only=13)
    require(batch[0][4][0] == ["U", [], "После перевозки макет проверяет мастер."], "Связь ответа")
    old = memory.execute("SELECT * FROM current_facts WHERE id='pilot.idle.12.3'").fetchone()
    require(old["kind"] == "вопрос" and "перевозки" in old["title"], "Другой вопрос")
    key = old["id"] + "@2"
    with memory:
        history.acknowledge(memory, receipt)
        journal.apply(memory, dict(facts=[[key, old["domain"], "вопрос", "закрыто", old["scope"],
            old["title"], "Проверяет мастер.", "1.13.1", dict(version=old["version"])]],
            links=[[key, "переход", old["id"]]], review=[[STUDIO, 13, 13]], note="Уточнение до запуска"))


def run():
    root = example.stand.fresh("daily")
    print(root, flush=True)
    source = example.Conversation()
    example.stand.create_copy(root, source)
    trial = root / "trial.sqlite"
    with closing(storage.connect(trial, write=True)) as memory:
        initial = root / "До ревизии"
        for name in example.stand.NAMES.values():
            (initial / name).mkdir(parents=True)
        example.questions.start(memory, source, initial)
        source.append_scene()
        example.idle.prepare(memory, source, root, example.NOW)
        example.idle.record(memory, source, root, example.NOW+1, example.example_review())
        data = daily.snapshot(memory)
        storage.copy_db(memory, root / "memory-before.sqlite")
    trace = []

    def step(at, expect):
        status = daily.tick(db, chat, at, data)
        require(status == expect, f"Ожидалось {expect}, получено {status}")
        count = chat.execute("SELECT count(*) FROM messages").fetchone()[0]
        route = threads.office(chat)
        trace.append(dict(time=storage.when(at), status=status, messages=count,
                          office=threads.MANAGERS.index(route["current"])+1, epoch=route["epoch"]))

    with closing(database(root / "desk.sqlite", create=True)) as db, \
            closing(database(root / "history.sqlite", create=True)) as chat:
        daily.install(db, daily.monitor.as_msk(MORNING).date())
        threads.install(chat)
        step(MORNING-1, "not_due")
        token = threads.transfer(chat, FIRST, SECOND, 1)
        step(MORNING, "handoff")
        require(daily.find(db, "2026-12-30")["phase"] == "ready", "Нет готового выпуска")
        threads.accept(chat, SECOND, token, persistent=True)
        step(MORNING+60, "wait_start")
        threads.started(chat, SECOND, 2, persistent=True, command=True)
        copy_before_post(root, db, chat)

    proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", __file__,
                           "--interrupt", root.name], timeout=20)
    require(proc.returncode == 63, "Не воспроизведён обрыв после принятия")

    with closing(database(root / "desk.sqlite")) as db, closing(database(root / "history.sqlite")) as chat:
        day = "2026-12-30"
        issue = daily.find(db, day)
        require(issue["phase"] == "pending" and issue["message"] is None, "Ожидалась потеря квитанции")
        msg, = threads.evidence(chat, issue["issue"])
        require(msg["target"] == SECOND and msg["body"] == issue["body"], "Неверная доставка")
        trace.append(dict(time=storage.when(MORNING+180), status="crash_after_post", messages=1,
                          office=2, epoch=2))
        token = threads.transfer(chat, SECOND, THIRD, 2)
        threads.accept(chat, THIRD, token)
        with chat:
            chat.execute("UPDATE visibility SET complete=0")
        step(MORNING+240, "history_unavailable")
        with chat:
            chat.execute("UPDATE visibility SET complete=1")
        step(MORNING+300, "already_sent")
        step(MORNING+360, "already_sent")
        saved = daily.previous_brief(db, chat, THIRD)
        require(saved["target"] == SECOND and saved["message"] == msg["id"], "Нет связи с прежним выпуском")
        require(daily.item_by_number(db, day, 2) == "pilot.idle.12.6", "Изменился порядок")
        require(not threads.instructions(chat), "Сводка вызвала новое поручение")

        # Одна актуальная сводка при первом запуске после двух пропусков, в 07:30.
        with closing(storage.connect(trial, write=True)) as memory:
            answer(memory, source, MORNING+DAY+3600)
            restart = MORNING + 3*DAY-1800
            data = daily.snapshot(memory, checked=restart)
            example.demo.verify_replay(memory)
        step(restart, "confirmed")
        step(restart+1800, "already_sent")
        step(restart+1801, "already_sent")
        rows = [dict(x) for x in chat.execute("SELECT * FROM messages ORDER BY id")]
        require([x["target"] for x in rows] == [SECOND, THIRD], "Повтор или потеря сообщения")
        require("после перевозки" in rows[0]["body"] and "после перевозки" not in rows[1]["body"]
                and "чехол" in rows[1]["body"] and "не завершена" in rows[1]["body"]
                and "ручку" not in rows[1]["body"], "Неверный остаток")
        require(daily.item_by_number(db, day, 2) == "pilot.idle.12.6", "Потерян номер прошлого выпуска")
        for name, row in zip(("Первый выпуск", "После перерыва"), rows):
            (root / (name+".txt")).write_text(row["body"]+"\n", encoding="utf-8")
            require(len(row["body"]) <= 1000, "Длина выпуска")
        for connection in (db, chat):
            require(connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "Целостность")

    # Проверка отката в отдельной копии. Чужая история не откатывается вместе с локальной БД.
    with closing(database(root / "desk-before.sqlite")) as before, \
            closing(database(root / "desk-restored.sqlite", create=True)) as restored, \
            closing(database(root / "history.sqlite")) as chat:
        before.backup(restored)
        require(list(before.iterdump()) == list(restored.iterdump()), "Нет отката")
        with closing(storage.connect(root / "memory-before.sqlite")) as memory:
            require(daily.tick(restored, chat, MORNING+300, daily.snapshot(memory)) == "confirmed",
                    "Не найдена прежняя отправка после отката")
        require(chat.execute("SELECT count(*) FROM messages").fetchone()[0] == 2, "Откат вызвал повтор")
    with closing(storage.connect(root / "memory-before.sqlite")) as memory:
        storage.copy_db(memory, root / "memory-restored.sqlite")
        with closing(storage.connect(root / "memory-restored.sqlite")) as restored:
            compare_snapshot(memory, restored)
    (root / "Проверка.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    print(storage.encode(trace))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    elif len(sys.argv) == 3 and sys.argv[1] == "--interrupt":
        interrupt(sys.argv[2])
    else:
        sys.exit("Запустите без аргументов")
