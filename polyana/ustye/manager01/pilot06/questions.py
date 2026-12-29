"""Пропущенный вопрос между двумя переданными решениями. Только вымышленные данные."""
from contextlib import closing
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import demo
import stand
from stand import f, storage, require, STUDIO, MAKER
from flow import OFFICE
from memory import compare_snapshot

TEXT = "Раму делаем медной. Кто проверит крепление перед показом? Крышу делаем синей."
SENT = ("Раму делаем медной.", "Крышу делаем синей.")
QUESTION = "Кто проверит крепление перед показом?"
REPLY = "Крепление проверяет мастер макета."


def start(db, source, root):
    for actor, kind, value in [(STUDIO, "decision", "янтарное стекло"), (MAKER, "received", "")]:
        f.put(root, actor, source.send(db, kind, value))
        f.refresh(db, source, root)
    require(f.current(db)["stage"] == "received", "Нет подтверждения мастера")


def reports(db, source, root, body=TEXT, sent=SENT):
    turn, item = source.add(STUDIO, "U", body)
    row = f.current(db)
    packets = []
    for value in sent:
        p = f.packet(STUDIO, turn, item, "resolution", row["id"], row["version"], value)
        f.put(root, STUDIO, p)
        packets.append(p)
    return turn, item, packets


def reply(db, source, root, key, answer=REPLY, version="v2", role="U"):
    turn, item = source.add(OFFICE, role, f"Ответ по макету {version} ({key}). {answer}")
    f.put(root, OFFICE, f.packet(OFFICE, turn, item, "answer", key, version, answer))


def run():
    source = stand.Source()
    root = stand.fresh("questions")
    print(root, flush=True)
    stand.create_copy(root, source)
    trial = root / "trial.sqlite"
    with closing(storage.connect(trial, write=True)) as db:
        start(db, source, root)
        snapshot = storage.copy_db(db, root / "baseline.sqlite")
        before = len(source.opened)
        turn, item, sent = reports(db, source, root)
        # Оба решения приняты. Приёмник остановился до первой публикации обзора.
        require(not f.scan(db, source, root) and not f.drain(db, root), "Приём решений")
        require(len(source.opened) == before + 1, "Лишнее чтение")
        reviewed = storage.progress(db)
        require(reviewed["read"] == 4 and reviewed["reviewed"] == 3, "Закрыт неполный ход")
        decisions = list(db.execute("SELECT id,title FROM facts WHERE subject LIKE 'pilot.d.%' ORDER BY id"))
        require(tuple(row["title"] for row in decisions) == SENT, "Потеряны решения")
        require(not db.execute("SELECT 1 FROM facts WHERE kind='вопрос'").fetchone(),
                "Вопрос уже был в отчёте")
        frozen = storage.integrity(db)
        storage.copy_db(db, root / "reported.sqlite")

    with closing(storage.connect(trial, write=True)) as db:
        f.refresh(db, source, root)
        question, = db.execute("SELECT * FROM current_facts WHERE kind='вопрос'")
        key = question["id"]
        require(question["title"] == QUESTION and question["status"] == "открыто", "Нет вопроса")
        require(json.loads(question["extra"])["offset"] == TEXT.index(QUESTION), "Смещение")
        stored = storage.integrity(db)
        require(stored["changes"] == frozen["changes"] + 1 and stored["facts"] == frozen["facts"] + 1,
                "Нужна только запись вопроса")

    trace = []
    def check(db, folder, marker):
        card, = f.refresh(db, source, folder)["cards"]
        require(marker in card["result"] and card["fact"] == f.WORK+"@3", "Неверная сводка")
        require(not any(f.inbox(db, i) for i in stand.IDS), "Повторная выдача")
        require(decisions == list(db.execute(
            "SELECT id,title FROM facts WHERE subject LIKE 'pilot.d.%' ORDER BY id")), "Смена решений")
        trace.append(dict(result=card["result"], next=card["next"], opened=len(source.opened),
                          reviewed=storage.progress(db)["reviewed"], replayed=demo.verify_replay(db)))
        return card

    with closing(storage.connect(trial, write=True)) as db:
        f.put(root, STUDIO, dict(sent[0], ticket="b"*64))
        card = check(db, root, "2 из 3")
        require(QUESTION in card["result"] and card["state"] == "check", "Не видно пропуска")
        require(storage.integrity(db) == stored and len(source.opened) == before+1, "Повтор решения")
        answer = f.lookup.concise(db, "проверит крепление")
        require(QUESTION in answer and key in answer, "Не находится в памяти")
        f.mail.atomic(root / "Память.txt", answer.encode())
        # Основную копию оставляем для осмотра именно в точке пропуска.
        later = root / "later"
        storage.copy_db(db, later / "trial.sqlite")

    for name in stand.NAMES.values():
        (later / name).mkdir()
    with closing(storage.connect(later / "trial.sqlite", write=True)) as db:
        f.put(later, STUDIO, f.packet(STUDIO, turn, item, "question", f.WORK+"@3", "v2", QUESTION))
        card = check(db, later, "Ожидает ответа")
        require(QUESTION in card["result"] and "2 из 3" not in card["result"]
                and storage.progress(db)["reviewed"] == 4 and len(source.opened) == before+1,
                "Запоздалый отчёт")
        require(f.lookup.detail(db, key)["status"] == "открыто", "Отчёт подменил ответ")
        done = root / "answered"
        storage.copy_db(db, done / "trial.sqlite")

    for name in stand.NAMES.values():
        (done / name).mkdir()
    with closing(storage.connect(done / "trial.sqlite", write=True)) as db:
        reply(db, source, done, key)
        card = check(db, done, "Мастер получил")
        require(card["next"] == f.current(db)["follow"] and QUESTION not in card["result"]
                and f.lookup.detail(db, key+"@2")["status"] == "закрыто"
                and len(source.opened) == before+2, "Ответ не сопоставлен")
    with closing(storage.connect(root / "baseline.sqlite")) as db:
        require(storage.sha((root / "baseline.sqlite").read_bytes()) == snapshot["sha256"],
                "Изменился исходный снимок")
        storage.copy_db(db, root / "rollback/restored.sqlite")
        with closing(storage.connect(root / "rollback/restored.sqlite")) as restored:
            compare_snapshot(db, restored)
            require(not f.points.ledger(restored)[0] and f.current(restored)["stage"] == "received",
                    "Не восстановлена исходная редакция")
    f.mail.atomic(root / "Проверка.json", json.dumps(trace, ensure_ascii=False, indent=2).encode())
    print(storage.encode(trace))


if __name__ == "__main__":
    run()
