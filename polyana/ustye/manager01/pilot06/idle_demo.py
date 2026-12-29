"""Учебный разговор. Один ход содержит реплику автора и ответ исполнителя."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stand
import questions
import idle
import demo
from memory import compare_snapshot
from stand import STUDIO, storage, require

END = int(datetime(2026, 12, 26, 12, tzinfo=timezone.utc).timestamp())
NOW = END + idle.DELAY

CONVERSATION = [
    ("Кто сошьёт чехол для запасной линзы?", "Пока никого не назначили."),
    ("Покажи макет на белом фоне.", "Показал на белом фоне."),
    ("Для проверки крепления наклони основание на 15 градусов и удерживай десять секунд. "
     "Если стекло сдвинется, крепление придётся менять.", "Условия записал."),
    ("Можно ли приблизить верхнюю площадку?", "Показал крупнее."),
    ("Это тень под карнизом или щель?", "Тень, на разрезе стык закрыт."),
    ("С другого бока тоже покажи.", "Показал обратную сторону."),
    ("Теперь тот же ракурс без теней.", "Готово."),
    ("На двери оставляем круглую ручку. Скобу больше не рассматриваем.",
     "Заменил скобу на круглую ручку. На листе сборки пока осталась подпись «прозрачное стекло»."),
    ("Кто проверит макет после перевозки?", "Пока непонятно, кому это поручить."),
    ("Проверь крепление по условиям из хода 5. Потом остановись, продолжим, когда привезут ящик.",
     "Наклонил на 15 градусов. На шестой секунде запись оборвалась, до этого стекло не сдвигалось."),
]


class Conversation(stand.Source):
    def __init__(self):
        super().__init__()
        self.start = END - len(CONVERSATION) - 2
        t, k, _, r, text = self.rows[STUDIO][0]
        self.rows[STUDIO][0] = (t, k, self.start, r, text)
        self.answers = {}

    def pair(self, user, reply, at=None):
        turn, _ = self.add(STUDIO, "U", user)
        if at is not None:
            rows = self.rows[STUDIO]
            t, k, _, role, text = rows[-1]
            rows[-1] = (t, k, at, role, text)
        self.answers[turn] = reply
        return turn

    def append_scene(self):
        for pair in CONVERSATION:
            self.pair(*pair)
        require(self.rows[STUDIO][-1][2] == END, "Время последнего хода")

    def call(self, method, params):
        page = super().call(method, params)
        turn = params.get("turnId")
        if method == "thread/items/list" and turn in self.answers:
            page["data"].append(dict(turnId=turn, startedAtMs=page["data"][0]["startedAtMs"],
                item=dict(id="reply-"+turn, type="agentMessage", phase="final_answer", text=self.answers[turn])))
        return page


def sample(review=None, *, screen=True):
    root = stand.fresh("idle-more" if screen else "idle")
    expected = [3, 5, 6, 10, 11, 12] if screen else [5, 10, 11, 12]
    opened = len(CONVERSATION) if screen else len(expected)
    remaining = sorted(set(range(3, 13)) - set(expected))
    print(root, flush=True)
    source = Conversation()
    stand.create_copy(root, source)
    with closing(storage.connect(root / "trial.sqlite", write=True)) as db:
        questions.start(db, source, root)
        baseline = storage.copy_db(db, root / "baseline.sqlite")
        source.append_scene()
        source.opened.clear()
        before = idle.inspect(db, source, NOW-1)
        require(before["state"] == "waiting" and before["due"] == NOW, "Порог")
        require(idle.prepare(db, source, root, NOW-1, screen=screen) is None and not source.opened, "Раннее чтение")
        at = idle.inspect(db, source, NOW)
        require(at["state"] == "due", "Пропущен срок")
        ticket = idle.prepare(db, source, root, NOW, screen=screen)
        packet = idle.get_packet(root, ticket)
        require(packet["selected"] == expected and len(source.opened) == len(set(source.opened)) == opened,
                "Лишнее чтение")
        chars = db.execute("SELECT sum(chars) FROM reads WHERE t=? AND n>=3", (STUDIO,)).fetchone()[0]
        print(storage.encode(dict(before=before, at=at, ticket=ticket, opened=source.opened)))
        print(storage.encode(packet))
    if review is None:
        return root
    with closing(storage.connect(root / "trial.sqlite", write=True)) as db:
        require(idle.prepare(db, source, root, NOW+1, screen=screen) == ticket and len(source.opened) == opened,
                "Повтор при возобновлении")
        done = idle.record(db, source, root, NOW+1, review)
        require(done["reviewed"] == expected and done["left"] == remaining,
                "Неверная граница")
        count = storage.integrity(db)
        memory = stand.f.lookup.concise(db, "макет маяка", limit=10)
        stand.f.mail.atomic(root / "Память.txt", memory.encode())
        data = idle.publish(db, root)
        print(data["brief"])
    with closing(storage.connect(root / "trial.sqlite", write=True)) as db:
        require(idle.record(db, source, root, NOW+2, review) == done, "Повтор вывода")
        require(idle.prepare(db, source, root, END+168*3600, screen=screen) is None, "Повтор на седьмые сутки")
        require(len(source.opened) == opened and storage.integrity(db) == count, "Изменение без повода")
        require(not any(stand.f.inbox(db, i) for i in stand.IDS), "Выдано поручение")
        require(stand.f.current(db)["id"] == packet["base"] and
                storage.progress(db, STUDIO)["продолжить"] == min(remaining), "Потерян остаток")
        require(stand.f.lookup.detail(db, "pilot.glass@2")["current"], "Отменено решение")
        require(demo.verify_replay(db) == count["changes"], "Неполное восстановление")
        require((root / "Сейчас/Сводка.txt").read_text(encoding="utf-8") == data["brief"] + "\n",
                "Сводка расходится с окном")
    with closing(storage.connect(root / "baseline.sqlite")) as db:
        require(storage.sha((root / "baseline.sqlite").read_bytes()) == baseline["sha256"],
                "Снимок изменён")
        storage.copy_db(db, root / "rollback.sqlite")
        with closing(storage.connect(root / "rollback.sqlite")) as copy:
            compare_snapshot(db, copy)
            require(not idle.last(copy, "done") and not idle.last(copy, "draft"), "Ошибка отката")
    result = dict(before=before, due=at, done=done, opened=source.opened, chars=packet["chars"],
                  repeated_reads=len(source.opened)-opened, replay=count, rollback=True, local_chars=chars)
    stand.f.mail.atomic(root / "Проверка.json", json.dumps(result, ensure_ascii=False, indent=2).encode())
    return root


def example_review(screen=True):
    review = json.loads(Path(__file__).with_name("idle-example.json").read_text(encoding="utf-8"))
    if screen:
        extra = json.loads(Path(__file__).with_name("idle-extra.json").read_text(encoding="utf-8"))
        review.update(extra, findings=review["findings"] + extra["findings"])
    return review


if __name__ == "__main__":
    import argparse
    args = argparse.ArgumentParser(description=__doc__)
    selection = args.add_mutually_exclusive_group()
    selection.add_argument("--screen", action="store_true", default=True, help="Поиск вопросов включён по умолчанию")
    selection.add_argument("--tail", action="store_false", dest="screen", help="Старая проба без поиска вопросов")
    group = args.add_mutually_exclusive_group()
    group.add_argument("--replay", action="store_true", help="Подставить сохранённый разбор примера")
    group.add_argument("--record", action="store_true", help="Разбор из stdin")
    params = args.parse_args()
    review = None
    if params.replay:
        # Отдельная запись разбора выборки, сделанного читателем во время опыта.
        review = example_review(params.screen)
    if params.record:
        review = idle.protocol.decode(sys.stdin.buffer.read())
    sample(review, screen=params.screen)
