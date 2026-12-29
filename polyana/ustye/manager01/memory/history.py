"""Read-only local Codex adapter. Never opens private session files or executes history."""
import json
import re
import shutil
import subprocess
import threading
from collections import Counter

from storage import encode, now, observe, require, sha, unbound


class Codex:
    def __init__(self):
        self.counter = 0
        self.proc = None

    def __enter__(self):
        self.proc = subprocess.Popen([shutil.which("codex") or "codex", "app-server", "--stdio"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL)
        try:
            self.call("initialize", {"clientInfo": {"name": "project_memory_reader",
                      "title": "Local reader", "version": "0.1"}})
            self.send({"method": "initialized", "params": {}})
        except BaseException:
            self.close()
            raise
        return self

    def send(self, data):
        self.proc.stdin.write((encode(data) + "\n").encode())
        self.proc.stdin.flush()

    def call(self, method, params):
        require(method in ("initialize", "thread/list", "thread/turns/list", "thread/items/list"),
                "Запрещённый метод")
        self.counter += 1
        timer = threading.Timer(90, self.proc.kill)
        timer.start()
        try:
            self.send({"id": self.counter, "method": method, "params": params})
            for raw in self.proc.stdout:
                obj = json.loads(raw)
                if obj.get("id") != self.counter:
                    continue
                if "error" in obj:
                    raise ValueError(f"{method} отказ {obj['error']['code']}")
                return obj["result"]
            raise OSError("Codex не вернул страницу")
        finally:
            timer.cancel()

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc.stdout.close()

    def __exit__(self, *exc):
        self.close()


def pages(api, method, **params):
    cursor, used = None, set()
    for _ in range(10000):
        page = api.call(method, dict(params, cursor=cursor))
        require("nextCursor" in page and isinstance(page.get("data"), list), "Неполная страница")
        cursor = page["nextCursor"]
        require(cursor is None or (page["data"] and cursor and cursor not in used),
                "Повтор или пропуск страницы")
        yield page
        if cursor is None:
            return
        used.add(cursor)
    raise ValueError("Исчерпан лимит страниц")


def directory(api):
    listing = {}
    for archived in (False, True):
        for page in pages(api, "thread/list", limit=50, archived=archived, useStateDbOnly=True):
            for item in page["data"]:
                key = item["id"]
                require(key not in listing, "Пересечение страниц или смена архива")
                listing[key] = {k: item.get(k) for k in ("cwd", "name", "updatedAt", "createdAt",
                                "parentThreadId", "forkedFromId", "threadSource", "section")}
                listing[key]["archived"] = archived
    return listing


def timeline(api, uuid):
    turns = []
    revisions = set()
    for p in pages(api, "thread/turns/list", threadId=uuid, itemsView="notLoaded",
                   limit=100, sortDirection="asc"):
        revisions.add(p.get("itemsRevision"))
        for t in p["data"]:
            require(t["itemsView"] == "notLoaded" and not t["items"], "Ожидались метаданные")
            turns.append((t["id"], t["startedAt"], t["completedAt"], t["status"]))
    require(len(revisions) == 1, "Изменение во время обхода")
    require(len(set(t[0] for t in turns)) == len(turns), "Дубль хода")
    return turns, revisions.pop()


def sync_one(c, api, row, meta):
    t = row["alias"]
    require(row["role"] == "review" and row["source"] == "codex" and row["host"] == "local",
            "Нет разрешения на переписку")
    require(meta, "Нет в доступных перечнях")
    require(meta["cwd"] == row["root"], "Изменился корень")
    turns, revision = timeline(api, row["uuid"])
    old = list(c.execute("SELECT * FROM turns WHERE t=? ORDER BY n", (t,)))
    require(len(turns) >= len(old), "Пропала часть истории")
    for previous, current in zip(old, turns):
        require(previous["uid"] == current[0], "Граница сместилась")
        if tuple(previous[k] for k in ("started", "ended", "state")) != current[1:]:
            require(not previous["digest"], "Изменён открытый ход")
            c.execute("UPDATE turns SET started=?,ended=?,state=? WHERE t=? AND n=?",
                      (*current[1:], t, previous["n"]))
    open_tail = old and not old[-1]["ended"] and not old[-1]["digest"]
    if row["revision"] and revision != row["revision"] and len(turns) == len(old) and not open_tail:
        require(not any(x["digest"] for x in old), "Изменилась редакция при том же числе ходов")
    for n, data in enumerate(turns[len(old):], len(old) + 1):
        c.execute("INSERT INTO turns(t,n,uid,started,ended,state,seen) VALUES(?,?,?,?,?,?,?)",
                  (t, n, *data, now()))
    title = meta.get("name") or row["title"]
    if (len(turns) != len(old) or title != row["title"] or row["archived"] != meta["archived"]
            or row["error"] or row["updated"] != meta["updatedAt"]):
        observe(c, t, "metadata", dict(meta, count=len(turns), revision=revision))
    c.execute("UPDATE threads SET title=?,archived=?,updated=?,revision=?,checked=?,error=NULL WHERE alias=?",
              (title, meta["archived"], meta["updatedAt"], revision, now(), t))
    return len(turns) - len(old)


def sync(c, api, aliases=None):
    listing = directory(api)
    rows = list(c.execute("SELECT * FROM threads WHERE role='review' ORDER BY alias"))
    known = {r[0] for r in c.execute("SELECT uuid FROM threads")}
    stats = {"active": sum(not x["archived"] for x in listing.values()),
             "archived": sum(x["archived"] for x in listing.values()), "new": {}, "problems": {}}
    roots = {r["root"] for r in rows}
    stats["unclassified"] = [uid for uid, x in listing.items() if uid not in known and x["cwd"] in roots]
    for row in rows:
        t = row["alias"]
        if aliases is not None and t not in aliases:
            continue
        try:
            with c:
                delta = sync_one(c, api, row, listing.get(row["uuid"]))
            if delta:
                stats["new"][t] = delta
        except (ValueError, KeyError, OSError, TypeError) as e:
            stats["problems"][t] = str(e)[:120]
            with c:
                c.execute("UPDATE threads SET error=? WHERE alias=?", (stats["problems"][t], t))
                observe(c, t, "gap", stats["problems"][t])
    return stats


def extract(item):
    """Only conversation payloads. Treat delegation prompts as a distinct role."""
    kind = item["type"]
    flags = []
    role, body = None, ""
    if kind == "userMessage":
        role = "U"
        body = "\n".join(x["text"] for x in item["content"] if x["type"] == "text")
        flags.extend(x["type"] for x in item["content"] if x["type"] != "text")
    elif kind == "agentMessage":
        role = "A" if item.get("phase") == "final_answer" else "C"
        body = item["text"]
        if item.get("questions"):
            body += "\n" + encode(item["questions"])
        if item.get("moderation"):
            flags.append("moderation")
    elif kind == "plan":
        role, body = "P", item["text"]
    elif kind == "functionCallOutput" and (item.get("kind") == "delegation" or (
            item.get("namespace") == "codex_app" and item.get("name") in (
                "create_thread", "send_message_to_thread")
            and isinstance(item.get("output"), str)
            and item["output"].lstrip().startswith("<codex_delegation>"))):
        role, body = "D", item["output"]
    elif (kind == "functionCallOutput" and item.get("namespace") == "agent"
          and item.get("name") == "automation_run" and isinstance(item.get("output"), str)
          and item["output"].lstrip().startswith("<heartbeat>")):
        role, body = "H", item["output"]
    elif kind == "functionCallOutput" and item.get("name") in (
            "request_user_input_async", "request_user_input", "send_message_to_user_async"):
        role, body = "Q", encode(item.get("output"))
    elif kind in ("enteredReviewMode", "exitedReviewMode"):
        role, body = "R", item.get("review") or ""
    if role:
        require(isinstance(body, str), "Неподдерживаемый тип сообщения")
        if any(v for k, v in item.items() if k.lower().endswith("truncated")) or re.search(
                r"(?:\d+ tokens truncated|<truncated[^>]*>|…\s*truncated)", body, re.I):
            flags.append("truncated")
        if not body.strip():
            flags.append("empty")
    return role, body, flags


def turn_content(api, tid, uid):
    counts, ids, out = Counter(), set(), []
    page_count = 0
    for p in pages(api, "thread/items/list", threadId=tid, turnId=uid, sortDirection="asc",
                   limit=64, deferOutput={}):
        page_count += 1
        for row in p["data"]:
            require(row["turnId"] == uid, "Чужой ход")
            item = row["item"]
            counts[item["type"]] += 1
            role, body, flags = extract(item)
            if role:
                require(item["id"] not in ids, "Повтор сообщения")
                ids.add(item["id"])
                moment = row.get("startedAtMs") or row.get("completedAtMs")
                out.append((item["id"], role, moment, body, flags))
    return page_count, counts, out


def supplement(c, api, t, n, retry=False):
    """Read only a flagged legacy turn. Keep old locators, supply new messages separately."""
    row = c.execute("""SELECT h.*,v.uid,v.digest FROM threads h JOIN turns v ON h.alias=v.t
                       WHERE v.t=? AND v.n=?""", (t, n)).fetchone()
    require(row and row["role"] == "review" and row["source"] == "codex" and row["host"] == "local"
            and not row["error"] and row["checked"], "Нет проверенного доступа к ходу")
    missing = unbound(c).get((t, n))
    require(missing, "Нет пропущенных входов")
    previous = c.execute("""SELECT seq,value FROM observations WHERE t=? AND what='extra_delivery'
                            AND json_extract(value,'$.n')=? ORDER BY seq DESC LIMIT 1""", (t, n)).fetchone()
    require(not previous or retry, "Дополнение выдано, проверьте разбор до повтора")
    meta = directory(api).get(row["uuid"])
    require(meta and meta["cwd"] == row["root"] and meta["updatedAt"] == row["updated"],
            "Сначала повторите сверку метаданных")
    old = list(c.execute("SELECT * FROM items WHERE t=? AND n=? ORDER BY k", (t, n)))
    known = {x["uid"] for x in old}
    try:
        pages_count, counts, messages = turn_content(api, row["uuid"], row["uid"])
        original = [m for m in messages if m[0] in known]
        require(len(original) == len(old) and sha(encode(original)) == row["digest"],
                "Изменились прежние реплики")
        for before, (uid, role, moment, body, flags) in zip(old, original):
            require((before["uid"], before["role"], before["digest"], before["flags"]) ==
                    (uid, role, sha(body), encode(flags)), "Изменился адрес")
        new, view = [], []
        for pos, (uid, role, moment, body, flags) in enumerate(messages, 1):
            if uid in known:
                continue
            require(role in ("D", "H") and not flags, "Неизвестный или неполный вход")
            k = len(old) + len(new) + 1
            new.append([k, uid, role, moment, len(body), sha(body), pos])
            view.append([f"{t}.{n}.{k}", pos, role, body])
        require(len(new) == missing, "Не все пропуски объяснены")
        payload = encode(dict(n=n, base=row["digest"], entries=new))
        require(not previous or previous["value"] == payload, "Изменилось дополнение")
    except Exception:
        with c:
            c.execute("INSERT INTO reads(t,n,at,again,outcome) VALUES(?,?,?,1,'extra_partial')",
                      (t, n, now()))
        raise
    with c:
        c.execute("""INSERT INTO reads(t,n,at,pages,items,chars,bytes,again,outcome)
                     VALUES(?,?,?,?,?,?,?,1,'extra')""",
                  (t, n, now(), pages_count, sum(counts.values()), sum(len(m[3]) for m in messages),
                   sum(len(m[3].encode()) for m in messages)))
        seq = previous["seq"] if previous else c.execute(
            "INSERT INTO observations(t,at,what,value) VALUES(?,?,'extra_delivery',?)",
            (t, now(), payload)).lastrowid
    return {"messages": view, "supplement": [t, n, seq, sha(payload)]}


def resume_review(c, api, t):
    """Make an earlier reviewer's completed history eligible for its first full read."""
    row = c.execute("SELECT * FROM threads WHERE alias=?", (t,)).fetchone()
    require(row and row["role"] == "in_progress" and row["source"] == "codex" and
            row["host"] == "local", "Нужна прежняя привязка ревизии")
    require(c.execute("""SELECT count(*) FROM turns WHERE t=? AND gap='только начало'
                       AND digest IS NULL AND n IN (1,2)""", (t,)).fetchone()[0] == 2,
            "Начало не привязано")
    meta = directory(api).get(row["uuid"])
    with c:
        require(c.execute("UPDATE threads SET role='review' WHERE alias=? AND role='in_progress'",
                          (t,)).rowcount, "Изменился доступ")
        current = c.execute("SELECT * FROM threads WHERE alias=?", (t,)).fetchone()
        sync_one(c, api, current, meta)
        last = c.execute("SELECT * FROM turns WHERE t=? ORDER BY n DESC LIMIT 1", (t,)).fetchone()
        require(last["ended"] and last["state"] in ("completed", "interrupted", "failed"),
                "Сначала дождитесь окончания хода")
        observe(c, t, "resume_review", {"previous": row["role"], "turns": last["n"]})
    return {"pending": last["n"]}


def collect(c, api, t, maximum=8, budget=22000, retry=False, *, only=None):
    require(1 <= maximum <= 100 and budget > 0, "Порция 1–100 ходов")
    require(only is None or type(only) is int and 0 < only < 2**63, "Номер хода")
    row = c.execute("SELECT * FROM threads WHERE alias=?", (t,)).fetchone()
    require(row and row["role"] == "review" and not row["error"] and row["checked"],
            "Тред не сверён или недоступен")
    require(row["source"] == "codex" and row["host"] == "local", "Неверный источник")
    query = "SELECT * FROM turns WHERE t=? AND read_at IS NULL"
    args = [t]
    if only is not None:
        query += " AND n=?"
        args.append(only)
    query += " ORDER BY n LIMIT ?"
    args.append(maximum)
    pending = list(c.execute(query, args))
    if not pending:
        return [], None
    meta = directory(api).get(row["uuid"])
    require(meta and meta["cwd"] == row["root"], "Сначала повторите сверку метаданных")
    if meta["updatedAt"] != row["updated"]:
        with c:
            sync_one(c, api, row, meta)
        pending = list(c.execute(query, args))
    batch, size = [], 0
    for v in pending:
        n, uid = v["n"], v["uid"]
        if (not v["ended"] and not row["archived"] and
                not c.execute("SELECT 1 FROM turns WHERE t=? AND n>?", (t, n)).fetchone()):
            require(batch, "Последний ход без времени окончания требует проверки активности")
            break
        if v["digest"] and not retry:
            require(batch, "Есть выданная порция без отметки чтения")
            break
        require(v["state"] in ("completed", "interrupted", "failed"), "Ход продолжается")
        again = int(c.execute("SELECT 1 FROM reads WHERE t=? AND n=?", (t, n)).fetchone() is not None)
        try:
            num, counts, messages = turn_content(api, row["uuid"], uid)
            missing = unbound(c).get((t, n)) if retry and v["digest"] else None
            if missing:
                # Re-issue exactly the old batch after an interruption. Only
                # supplement may assign new addresses to the additional inputs.
                known = {r[0] for r in c.execute("SELECT uid FROM items WHERE t=? AND n=?", (t, n))}
                require(all(role in ("D", "H") and not flags for iid, role, _, _, flags in messages
                            if iid not in known), "Проверьте состав прежней порции")
                require(counts["functionCallOutput"] == missing + sum(
                    m[0] in known and m[1] in ("D", "H", "Q") for m in messages),
                    "Изменилось число входов")
                messages = [m for m in messages if m[0] in known]
            signature = sha(encode(messages))
            require(not v["digest"] or v["digest"] == signature, "Выданный ход изменился")
            for item in c.execute("SELECT * FROM items WHERE t=? AND n=?", (t, n)):
                k = item["k"]
                require(1 <= k <= len(messages), "Нет ранее привязанной реплики")
                iid, role, _, body, flags = messages[k-1]
                require((iid, role, sha(body), encode(flags)) ==
                        (item["uid"], item["role"], item["digest"], item["flags"]),
                        "Ранее привязанная реплика изменилась")
        except Exception:
            with c:
                c.execute("INSERT INTO reads(t,n,at,again,outcome) VALUES(?,?,?,?,?)",
                          (t, n, now(), again, "partial"))
                c.execute("UPDATE turns SET gap=coalesce(gap,'страница') WHERE t=? AND n=?", (t, n))
            raise
        chars = sum(len(m[3]) for m in messages)
        b = sum(len(m[3].encode()) for m in messages)
        gaps, view = [], []
        with c:
            c.execute("INSERT INTO reads(t,n,at,pages,items,chars,bytes,again,outcome)"
                      " VALUES(?,?,?,?,?,?,?,?,?)", (t, n, now(), num, sum(counts.values()), chars,
                                                   b, again, encode(counts)))
            for k, (iid, role, moment, body, flags) in enumerate(messages, 1):
                if "truncated" in flags or ("empty" in flags and role != "U"):
                    gaps.append([k, flags])
                c.execute("INSERT OR IGNORE INTO items VALUES(?,?,?,?,?,?,?,?,?)",
                          (t, n, k, iid, role, moment, len(body), sha(body), encode(flags)))
                view.append([role, flags, body])
            if not messages:
                gaps.append("нет реплик")
            c.execute("UPDATE turns SET digest=?,gap=? WHERE t=? AND n=?",
                      (signature, encode(gaps) if gaps else None, t, n))
        batch.append([t, n, v["started"], v["state"], view, signature])
        size += chars
        if size >= budget:
            break
    receipt = sha(encode([(t, v[1], v[-1]) for v in batch]))
    with c:
        for record in batch:
            c.execute("UPDATE turns SET receipt=? WHERE t=? AND n=? AND read_at IS NULL",
                      (receipt, t, record[1]))
    return batch, receipt


def acknowledge(c, receipt):
    turns = list(c.execute("SELECT t,n,digest FROM turns WHERE receipt=? ORDER BY t,n", (receipt,)))
    require(turns and sha(encode([tuple(r) for r in turns])) == receipt, "Порция неполна")
    c.execute("UPDATE turns SET read_at=? WHERE receipt=? AND read_at IS NULL", (now(), receipt))
    return len(turns)


def opening(c, api, t):
    """Anchor a manager's own handoff and start without claiming review of the live turn."""
    row = c.execute("SELECT * FROM threads WHERE alias=?", (t,)).fetchone()
    require(row and row["role"] == "in_progress" and row["host"] == "local" and
            row["source"] == "codex", "Только собственная передача")
    if c.execute("SELECT 1 FROM turns WHERE t=?", (t,)).fetchone():
        return "уже привязано"
    meta = directory(api).get(row["uuid"])
    require(meta and meta["cwd"] == row["root"], "Иная рабочая папка")
    turns, revision = timeline(api, row["uuid"])
    require(len(turns) >= 2, "Нет команды")
    proofs = []
    for n, data in enumerate(turns[:2], 1):
        page = api.call("thread/items/list", dict(threadId=row["uuid"], turnId=data[0],
                        limit=2, sortDirection="asc", deferOutput={}))
        require(len(page["data"]) == 2, "Неполное начало")
        c.execute("INSERT INTO turns(t,n,uid,started,ended,state,seen,gap) VALUES(?,?,?,?,?,?,?,?)",
                  (t, n, *data, now(), "только начало"))
        size = chars = 0
        for k, item in enumerate(page["data"], 1):
            role, text, flags = extract(item["item"])
            require(item["turnId"] == data[0] and not flags and role == ("DA", "UC")[n-1][k-1],
                    "Нужно проверить границы передачи")
            proofs.append([n, k, role, text[:120]])
            chars += len(text)
            size += len(text.encode())
            c.execute("INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?)", (t, n, k, item["item"]["id"],
                      role, item.get("startedAtMs"), len(text), sha(text), "[]"))
        c.execute("INSERT INTO reads(t,n,at,pages,items,chars,bytes,again,outcome)"
                  " VALUES(?,?,?,1,2,?,?,0,'opening')", (t, n, now(), chars, size))
    c.execute("UPDATE threads SET checked=?,revision=? WHERE alias=?", (now(), revision, t))
    return proofs
