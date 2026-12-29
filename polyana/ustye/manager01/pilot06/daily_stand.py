"""Независимая учебная история тредов. Нет доступа к Codex и к сети."""
import sqlite3

from flow import IDS, OFFICE, PROJECT, require, sha
from receiver.store import writing

FIRST = IDS[OFFICE]
SECOND = "00000000-0000-0000-0000-000000000604"
THIRD = "00000000-0000-0000-0000-000000000605"
MANAGERS = (FIRST, SECOND, THIRD)


def database(path=None, *, create=False):
    if path is None:
        db = sqlite3.connect(":memory:")
    else:
        from stand import HOME, storage
        path = storage.secure_path(path)
        require(path.is_relative_to(HOME.resolve()) and path.parent.name.startswith("daily-")
                and path.suffix == ".sqlite", "Только копия пробы")
        if create:
            path.touch(exist_ok=False)
        db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    return db


def install(chat):
    chat.executescript("""
        CREATE TABLE channels(id TEXT PRIMARY KEY, title TEXT, project TEXT, access TEXT);
        CREATE TABLE office(id INTEGER PRIMARY KEY CHECK(id=1), current TEXT, epoch INTEGER,
            successor TEXT, transfer TEXT, waiting INTEGER);
        CREATE TABLE transitions(seq INTEGER PRIMARY KEY, event TEXT, source TEXT,
            target TEXT, token TEXT, epoch INTEGER);
        CREATE TABLE messages(id INTEGER PRIMARY KEY, target TEXT, epoch INTEGER, issue TEXT,
            token TEXT, kind TEXT, author TEXT, body TEXT, sent INTEGER, signature TEXT);
        CREATE TABLE cancelled(token TEXT PRIMARY KEY, reason TEXT);
        CREATE TABLE visibility(id INTEGER PRIMARY KEY CHECK(id=1), complete INTEGER);
        INSERT INTO visibility VALUES(1,1);
    """)
    with chat:
        chat.executemany("INSERT INTO channels VALUES(?,?,?,'available')",
                         [(uid, "Управляющий", PROJECT) for uid in MANAGERS])
        chat.execute("INSERT INTO office VALUES(1,?,1,NULL,NULL,0)", (FIRST,))


def office(chat):
    return chat.execute("SELECT * FROM office").fetchone()


def route(chat):
    row = office(chat)
    if not row:
        return None, "unavailable"
    if row["successor"]:
        return None, "handoff"
    if row["waiting"]:
        return None, "wait_start"
    target = row["current"]
    channel = chat.execute("SELECT * FROM channels WHERE id=?", (target,)).fetchone()
    if (target not in MANAGERS or not channel or channel["project"] != PROJECT
            or channel["access"] != "available"):
        return None, "unavailable"
    return (target, row["epoch"]), None


def transfer(chat, source, target, epoch):
    """Начало передачи. Токен привязан к этой паре и поколению, даже при возврате назад."""
    with writing(chat):
        row = office(chat)
        require(row["current"] == source and row["epoch"] == epoch and not row["successor"]
                and not row["waiting"] and source != target and target in MANAGERS,
                "Недопустимый переход")
        token = sha(f"{PROJECT}/{epoch}/{source}/{target}")
        chat.execute("UPDATE office SET successor=?,transfer=?", (target, token))
        chat.execute("INSERT INTO transitions VALUES(NULL,'offer',?,?,?,?)", (source, target, token, epoch))
        return token


def accept(chat, actor, token, *, persistent=False):
    """Вход стенда имитирует подтверждение получателя, проверенное у источника."""
    with writing(chat):
        row = office(chat)
        require(actor in MANAGERS and actor == row["successor"] and token == row["transfer"],
                "Нет подтверждения этой передачи")
        chat.execute("UPDATE office SET current=?,epoch=epoch+1,successor=NULL,transfer=NULL,waiting=?",
                     (actor, int(persistent)))
        chat.execute("INSERT INTO transitions VALUES(NULL,'accept',?,?,?,?)",
                     (row["current"], actor, token, row["epoch"]+1))


def started(chat, actor, epoch, *, persistent, command):
    with writing(chat):
        row = office(chat)
        require(actor == row["current"] and epoch == row["epoch"] and row["waiting"]
                and persistent is True and command is True, "Ожидается режим и команда автора")
        chat.execute("UPDATE office SET waiting=0")
        chat.execute("INSERT INTO transitions VALUES(NULL,'start',?,?,NULL,?)", (actor, actor, epoch))


def cancel_attempt(chat, token, reason):
    """Имитация окончательного отказа канала. Позднее принятие этой попытки уже невозможно."""
    with writing(chat):
        require(not chat.execute("SELECT 1 FROM messages WHERE token=?", (token,)).fetchone(),
                "Сообщение уже в истории")
        chat.execute("INSERT INTO cancelled VALUES(?,?)", (token, reason))


def post(chat, item, now):
    """В истории нет UNIQUE по выпуску. Два обычных вызова действительно создадут дубль."""
    with writing(chat):
        if chat.execute("SELECT 1 FROM cancelled WHERE token=?", (item["token"],)).fetchone():
            return
        current, reason = route(chat)
        if current != (item["target"], item["epoch"]):
            chat.execute("INSERT INTO cancelled VALUES(?,?)", (item["token"], reason or "moved"))
            return
        chat.execute("""INSERT INTO messages VALUES(NULL,?,?,?,?,'daily','manager',?,?,?)""",
                     (item["target"], item["epoch"], item["issue"], item["token"], item["body"], now,
                      signature(item)))


def signature(item):
    """По одному видимому тексту нельзя восстановить порядок ссылок после отката."""
    return sha(item["issue"] + "\n" + item["keys"] + "\n" + item["body"])


def evidence(chat, issue):
    """Искать по всем поколениям. Пересказ от автора не является доказательством доставки."""
    with chat:
        chat.execute("BEGIN")
        if not chat.execute("SELECT complete FROM visibility").fetchone()[0]:
            return None
        yyyy, mm, dd = issue.rsplit("/", 1)[-1].split("-")
        title = f"Устье · Сводка за {dd}.{mm}.{yyyy}"
        return [dict(row) for row in chat.execute("""SELECT * FROM messages
            WHERE (issue=? AND author='manager' AND kind='daily')
               OR (author='assistant' AND kind='final' AND substr(body,1,?)=?)""",
            (issue, len(title), title))]


def untagged(chat, target, now, body, *, final):
    """Модель видимой переписки без меток выпуска, поколения и попытки на принимающей стороне."""
    kind, author = ("final", "assistant") if final else ("request", "service")
    with writing(chat):
        chat.execute("INSERT INTO messages(target,kind,author,body,sent) VALUES(?,?,?,?,?)",
                     (target, kind, author, body, now))


def instructions(chat):
    """Проверка направления обмена. Приёмник поручений видит только входящие реплики автора."""
    return [dict(row) for row in chat.execute(
        "SELECT * FROM messages WHERE author='user' AND kind='instruction' ORDER BY id")]
