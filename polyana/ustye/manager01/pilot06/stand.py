"""Вымышленный источник с интерфейсом чтения 03. Ни одного живого ID или пути."""
from contextlib import closing
from pathlib import Path
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flow as f
from flow import IDS, MAKER, NAMES, PROJECT, RULE, SCOPE, STUDIO, WORK
from flow import history, journal, monitor, require, storage

HOME = storage.HOME / PROJECT


def fresh(label):
    folder = storage.secure_path(HOME / (label + "-" + uuid.uuid4().hex[:10]))
    folder.mkdir(parents=True, exist_ok=False)
    for name in NAMES.values():
        (folder / name).mkdir()
    return folder


class Source:
    """Считает обращения за содержимым отдельно от чтения метаданных."""
    def __init__(self):
        self.start = int(time.time()) - 100
        self.rows = {i: [] for i in IDS}
        self.missing = set()
        self.opened = []
        self.cut = None
        self.add(STUDIO, "U", "У макета v1 прозрачное стекло. Мастер ждёт окончательного выбора.")

    def add(self, actor, role, text):
        pos = len(self.rows[actor]) + 1
        turn, item = f"turn-{actor}-{pos}", f"item-{actor}-{pos}"
        ts = self.start + sum(map(len, self.rows.values()))
        self.rows[actor].append((turn, item, ts, role, text))
        return turn, item

    def send(self, db, kind, value="", *, version="v2"):
        actor = f.STEPS[kind][1]
        previous = f.current(db)
        if previous.get("to"):
            message = f.inbox(db, actor)
            require(message and message["id"] == previous["id"], "Нет адресного сообщения")
        body = f.TEXT[kind].format(base=previous["id"], version=version, value=value)
        turn, item = self.add(actor, f.STEPS[kind][2], body)
        return f.packet(actor, turn, item, kind, previous["id"], version, value)

    def call(self, method, params):
        if method == "thread/list":
            data = [dict(id=IDS[i], cwd=PROJECT, name=NAMES[i], section=dict(name=monitor.SECTION),
                         updatedAt=rows[-1][2] if rows else self.start)
                    for i, rows in self.rows.items() if i not in self.missing]
            return dict(nextCursor=None, data=[] if params["archived"] else data)
        actor = next(i for i in IDS if IDS[i] == params["threadId"])
        rows = self.rows[actor]
        if method == "thread/turns/list":
            data = [dict(id=t, startedAt=ts, completedAt=ts, status="completed",
                         itemsView="notLoaded", items=[]) for t, _, ts, _, _ in rows]
            return dict(nextCursor=None, data=data, itemsRevision=str(len(rows)))
        require(method == "thread/items/list", "Только чтение")
        turn = params["turnId"]
        self.opened.append(turn)
        if turn == self.cut:
            raise OSError("Страница недоступна")
        _, key, ts, role, body = next(r for r in rows if r[0] == turn)
        if role == "U":
            msg = dict(id=key, type="userMessage", content=[dict(type="text", text=body)])
        else:
            msg = dict(id=key, type="agentMessage", phase="final_answer", text=body)
        return dict(nextCursor=None, data=[dict(turnId=turn, startedAtMs=ts*1000, item=msg)])


def prepare(db, source):
    selection = {i: dict(id=uid, title=NAMES[i], role="review", cwd=PROJECT,
                         section=monitor.SECTION, archived=False, registered=source.start,
                         updated=source.start) for i, uid in IDS.items()}
    with db:
        storage.register(db, selection)
    require(not history.sync(db, source)["problems"], "Не сверены источники")
    _, receipt = history.collect(db, source, STUDIO)
    with db:
        history.acknowledge(db, receipt)
        journal.apply(db, dict(
            domains=[[PROJECT, SCOPE, "Испытание передачи", "маяк"]],
            facts=[
                [RULE, PROJECT, "правило", "принято", SCOPE, "Прозрачное стекло.",
                 "Исходный выбор автора.", "1.1.1", {"version": "v1"}],
                [WORK, PROJECT, "работа", "открыто", SCOPE, "Мастер ждёт выбора стекла.",
                 "Поручение уже выдано.", "1.1.1",
                 dict(owner=MAKER, stage="waiting", display="decision", version="v1",
                      next="Автору уточнить выбор стекла.")]],
            links=[[WORK, "зависит", RULE]], review=[[STUDIO, 1, 1]], note="Исходная редакция"))


def create_copy(root, source):
    """Фиксируем исходное состояние до подключения пилота. Оригинал больше не пишется."""
    with closing(storage.connect(root / "before.sqlite", write=True, create=True)) as db:
        prepare(db, source)
    with closing(storage.connect(root / "before.sqlite")) as db:
        return storage.copy_db(db, root / "trial.sqlite")
