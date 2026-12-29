"""Локальная память Устья. Без аргументов показывает покрытие и направления."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history
import journal
import lookup
import sources
from storage import (DB, HOME, DOMAINS, SELECTED, check_backup, connect, copy_db, encode,
                     excluded_branches, integrity, inventory, observe, progress, register, require, secure_path,
                     sha, unbound, when)


def parse():
    cli = argparse.ArgumentParser(description=__doc__)
    act = cli.add_subparsers(dest="action")
    for choice in ("map", "check", "init", "add", "queue", "record", "pending", "recheck", "unbound"):
        act.add_parser(choice)
    act.add_parser("narrow", help="сузить местную опись по проверенному списку из stdin")
    extra = act.add_parser("supplement")
    extra.add_argument("t", type=int)
    extra.add_argument("n", type=int)
    extra.add_argument("--retry", action="store_true")
    act.add_parser("index").add_argument("--rescan", action="store_true")
    act.add_parser("status").add_argument("t", nargs="?", type=int)
    act.add_parser("sync").add_argument("aliases", nargs="*", type=int)
    for key in ("opening", "resume-review"):
        act.add_parser(key).add_argument("t", type=int)
    act.add_parser("ack").add_argument("receipt")
    p = act.add_parser("read")
    p.add_argument("t", type=int)
    p.add_argument("--max", type=int, default=8)
    p.add_argument("--budget", type=int, default=18000)
    p.add_argument("--retry", action="store_true")
    p.add_argument("--text", action="store_true", help="компактный вывод для разбора")
    for key in ("backup", "restore-test"):
        act.add_parser(key).add_argument("name")
    for key in ("show", "source", "topic", "trail"):
        act.add_parser(key).add_argument("key")
    p = act.add_parser("related")
    p.add_argument("key")
    p.add_argument("--depth", type=int, default=2)
    for key in ("ask", "docs", "find"):
        p = act.add_parser(key)
        p.add_argument("query", nargs="+")
        p.add_argument("--limit", type=int, default=5)
    return cli.parse_args()


def local_json(path):
    return json.loads(secure_path(HOME / path).read_text(encoding="utf-8-sig"))


def transcript(batch, receipt):
    rows = []
    for t, n, started, state, items, _ in batch:
        rows.append(f"Ход {t}.{n} · {when(started)} · {state}")
        for k, (role, flags, body) in enumerate(items, 1):
            rows.append(f"{t}.{n}.{k} {role} {' '.join(flags)}\n{body}")
    rows.append("receipt " + (receipt or "нет остатка"))
    return "\n".join(rows)


def record(c, inputs):
    data = dict(inputs)
    require("move" not in data, "Перенос между направлениями возможен только при проверке области")
    receipt = data.pop("receipt", None)
    with c:
        if receipt is not None:
            history.acknowledge(c, receipt)
            expected = set(tuple(r) for r in c.execute("SELECT t,n FROM turns WHERE receipt=?", (receipt,)))
            intervals = data.get("review", [])
            require(all(0 <= b-a < 100 for t,a,b in intervals), "Слишком большой интервал")
            actual = {(t,n) for t,a,b in intervals for n in range(a,b+1)}
            require(expected == actual, "Состав порции отличается от квитанции")
        change = journal.apply(c, data)
        if data.get("review"):
            missing = unbound(c)
            require(not any((t,n) in missing for t,a,b in data["review"] for n in range(a,b+1)),
                    "Проверьте входящие сообщения через unbound")
        return change


def narrow(c, data):
    """Reduce the local selection, never broaden access or overwrite history."""
    require(isinstance(data, dict) and set(data) == {"threads", "branches", "domains", "move", "note"} and
            isinstance(data["note"], str) and data["note"].strip() and
            isinstance(data["branches"], dict) and isinstance(data["domains"], dict) and
            isinstance(data["threads"], list) and isinstance(data["move"], list) and
            any(data[k] for k in ("domains", "branches", "threads")), "Проверьте опись и основание")
    require(all(isinstance(pair, list) and len(pair) == 2 and isinstance(pair[1], str)
                for pair in data["threads"]) and
            all(isinstance(row, list) and len(row) == 3 and all(isinstance(x, str) for x in row)
                for row in data["move"]) and
            all(isinstance(ids, list) and all(isinstance(x, str) for x in ids)
                for ids in data["domains"].values()) and
            all(isinstance(tip, str) for tip in data["branches"].values()), "Неверный формат описи")
    with c:
        if data["move"]:
            for key, old, new in data["move"]:
                require(old in data["domains"] and new not in data["domains"] and
                        c.execute(f"SELECT 1 FROM {DOMAINS} WHERE id=?", (new,)).fetchone(),
                        "Проверьте сохраняемое направление")
            journal.apply(c, {"move": data["move"], "note": data["note"]})
        for alias, uid in data["threads"]:
            require(type(alias) is int and c.execute(
                "SELECT 1 FROM threads WHERE role='review' AND alias=? AND uuid=?", (alias, uid)).fetchone(),
                "Сверьте ID и режим доступа")
            require(not c.execute("""SELECT 1 FROM turns WHERE t=? AND reviewed IS NULL
                    AND (receipt IS NOT NULL OR read_at IS NOT NULL)""", (alias,)).fetchone(),
                    "Сначала закончите выданную порцию")
            c.execute("UPDATE threads SET role='excluded' WHERE alias=?", (alias,))
            observe(c, alias, "exclude_thread", {"id": uid, "note": data["note"]})
        for name, tip in data["branches"].items():
            require(name in sources.HISTORY and name not in excluded_branches(c) and
                    c.execute("SELECT 1 FROM branches WHERE name=? AND tip=?", (name, tip)).fetchone(),
                    "Сверьте ветку и её редакцию")
            c.execute("UPDATE docs SET active=0 WHERE branch=?", (name,))
            c.execute("UPDATE branches SET warning=NULL WHERE name=?", (name,))
            observe(c, None, "exclude_branch", {"name": name, "tip": tip, "note": data["note"]})
        for name, expected in data["domains"].items():
            require(c.execute(f"SELECT 1 FROM {DOMAINS} WHERE id=?", (name,)).fetchone() and
                    sorted(expected) == [r[0] for r in c.execute(
                        "SELECT id FROM facts WHERE domain=? ORDER BY id", (name,))],
                    "Изменился состав направления")
            observe(c, None, "exclude_domain", {"name": name, "ids": expected, "note": data["note"]})
        return progress(c)


def compare_snapshot(src, dst):
    """Compare the logical contents, not SQLite page allocation or FTS internals."""
    for table in ("threads", "observations", "turns", "items", "reads", "branches", "docs",
                  "sections", "paragraphs", "facts", "domains", "links", "evidence", "reviews",
                  "words", "changes"):
        q = f"SELECT rowid,* FROM {table} ORDER BY rowid"
        require(all(a == b for a, b in zip(src.execute(q), dst.execute(q), strict=True)),
                f"Различия {table}")


def run(c, a):
    op = a.action
    if op in ("init", "add"):
        with c:
            register(c, local_json("selection-initial.json" if op == "init" else "selection-add.json"))
        return progress(c)
    if op == "check":
        return integrity(c)
    if op == "unbound":
        return [[t, n, diff] for (t,n),diff in unbound(c).items()]
    if op == "supplement":
        with history.Codex() as api:
            return history.supplement(c, api, a.t, a.n, a.retry)
    if op == "sync":
        with history.Codex() as api:
            return history.sync(c, api, a.aliases or None)
    if op in ("opening", "resume-review"):
        with history.Codex() as api, c:
            if op == "opening":
                return history.opening(c, api, a.t)
            return history.resume_review(c, api, a.t)
    if op == "index":
        result = sources.index(c, rescan=a.rescan)
        if (HOME / "reports.json").exists():
            cfg = local_json("reports.json")
            result.update(sources.index(c, Path(cfg["root"]), cfg["branches"], rescan=a.rescan))
        return result
    if op == "read":
        with history.Codex() as api:
            batch, receipt = history.collect(c, api, a.t, a.max, a.budget, a.retry)
        if a.text:
            return transcript(batch, receipt)
        return {"turns": batch, "receipt": receipt}
    if op == "ack":
        with c:
            return history.acknowledge(c, a.receipt)
    if op == "record":
        return record(c, json.load(sys.stdin.buffer))
    if op == "narrow":
        return narrow(c, json.load(sys.stdin.buffer))
    if op == "status":
        return inventory(c) if a.t is None else progress(c, a.t)
    if op == "queue":
        return [dict(r) for r in c.execute(f"""SELECT f.id,f.status,f.title,f.follow,f.owner FROM {SELECTED} f
            WHERE f.status IN ('открыто','пауза','неясно','передано','приём','начато','отложено','продолжается')
            OR f.kind='расхождение' ORDER BY domain,at""")]
    if op == "recheck":
        return [{"id": f["id"], "warnings": w} for f in c.execute(f"SELECT id FROM {SELECTED}")
                if (w := lookup.warnings(c, f))]
    if op == "pending":
        return [dict(r) for r in c.execute("""SELECT alias,title,error,count(n) AS turns,
            count(read_at) AS seen,count(reviewed) AS done,count(gap) AS gaps,
            min(CASE WHEN reviewed IS NULL THEN n END) AS todo
            FROM threads LEFT JOIN turns ON t=alias WHERE role='review' GROUP BY alias
            HAVING count(reviewed)<count(n) OR error IS NOT NULL OR count(n)=0 ORDER BY alias""")]
    if op == "backup":
        return copy_db(c, check_backup(a.name))
    if op == "restore-test":
        target = HOME / "verification" / (a.name + "-restored.sqlite")
        src = connect(check_backup(a.name))
        try:
            result = copy_db(src, target)
            dst = connect(target, write=True)
            try:
                with dst:
                    result["replayed"] = journal.replay(dst)
                    require(integrity(dst) == integrity(src), "Разошлись счётчики")
                    compare_snapshot(src, dst)
                result["verified"] = True
            finally:
                dst.close()
            result["before_replay_sha256"] = result["sha256"]
            result["sha256"] = sha(target.read_bytes())
        finally:
            src.close()
        return result
    if op == "show":
        return lookup.detail(c, a.key)
    if op == "source":
        return lookup.ref(c, a.key)
    if op == "trail":
        return lookup.detail(c, a.key)["history"]
    if op == "related":
        return lookup.graph(c, a.key, a.depth)
    if op == "topic":
        return lookup.concise(c, a.key, domain=True)
    if op in ("find", "docs", "ask"):
        require(1 <= a.limit <= 100, "Лимит 1–100")
        q = " ".join(a.query)
        if op == "ask":
            return lookup.concise(c, q, a.limit)
        return lookup.search("words" if op == "find" else "paragraphs", c, q, a.limit, history=True)
    return {"coverage": progress(c), "map": lookup.project(c)}


def main():
    a = parse()
    if not DB.exists() and a.action not in ("init", "restore-test"):
        sys.exit("Локальная память не найдена. Откройте START.md и профильные материалы, отметьте пробел.")
    write = a.action in ("init", "add", "read", "ack", "record", "sync", "index",
                         "opening", "resume-review", "supplement", "narrow")
    c = None
    try:
        if a.action != "restore-test":
            c = connect(write=write, create=a.action == "init")
        answer = run(c, a)
        print(answer if isinstance(answer, str) else encode(answer))
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        sys.exit("Остановлено. " + str(exc)[:240])
    finally:
        if c:
            c.close()


if __name__ == "__main__":
    main()
