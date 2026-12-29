"""Store only the project index and a reviewed, replayable journal."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
HOME = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local/share")) / "Seneschal/UstyeMemory"
DB = HOME / "v1/memory.sqlite"
MSK = timezone(timedelta(hours=3))

# Selection metadata survives the same SQLite snapshot as registration and
# coverage. Keep the unfiltered tables available for integrity checks and replay.
DOMAINS = """(SELECT * FROM domains WHERE id NOT IN
    (SELECT json_extract(value,'$.name') FROM observations WHERE what='exclude_domain'))"""
ALL_SELECTED = f"(SELECT * FROM facts WHERE domain IN (SELECT id FROM {DOMAINS}))"
SELECTED = f"(SELECT * FROM current_facts WHERE domain IN (SELECT id FROM {DOMAINS}))"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def when(ts):
    return datetime.fromtimestamp(ts, MSK).isoformat(timespec="seconds") if ts else None


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha(s):
    return hashlib.sha256(s if isinstance(s, bytes) else s.encode("utf-8")).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def secure_path(path):
    resolved = path.resolve()
    require(not resolved.is_relative_to(REPO) and resolved.is_relative_to(HOME.resolve()),
            "Для базы нужна отдельная локальная папка")
    require(not any((p / ".git").exists() for p in resolved.parents), "Хранилище попало в Git")
    require(all(not p.is_symlink() and not (hasattr(p, "is_junction") and p.is_junction())
                for p in (path, *path.parents) if p.exists()), "Переадресованный путь")
    return resolved


def connect(path=DB, write=False, create=False):
    path = secure_path(path)
    if create:
        require(write and not path.exists(), "База уже существует")
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.touch(exist_ok=False, mode=0o600)
    mode = "rw" if write else "ro"
    c = sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA temp_store=MEMORY")
    c.execute("PRAGMA trusted_schema=OFF")
    if create:
        c.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    require(c.execute("PRAGMA user_version").fetchone()[0] == 1, "Неизвестный формат")
    if not write:
        c.execute("PRAGMA query_only=ON")
    return c


def observe(c, alias, what, value):
    c.execute("INSERT INTO observations(t,at,what,value) VALUES(?,?,?,?)",
              (alias, now(), what, encode(value)))


def excluded_branches(c):
    return {json.loads(r[0])["name"] for r in c.execute(
        "SELECT value FROM observations WHERE what='exclude_branch'")}


def register(c, selected):
    for alias, item in selected.items():
        require(re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", item["id"]),
                "Требуется полный ID")
        require(item["role"] in ("review", "reports", "in_progress", "excluded"), "Неизвестный доступ")
        c.execute("INSERT INTO threads(alias,source,host,uuid,title,role,root,section,archived,"
                  "registered,updated) VALUES(?,'codex','local',?,?,?,?,?,?,?,?)",
                  (int(alias), item["id"], item["title"], item["role"], item["cwd"],
                   item["section"], item["archived"], item["registered"], item["updated"]))
        observe(c, int(alias), "register", item)


def integrity(c):
    require([r[0] for r in c.execute("PRAGMA integrity_check")] == ["ok"], "Ошибка целостности")
    require(not list(c.execute("PRAGMA foreign_key_check")), "Потеряна связь")
    for r in c.execute("SELECT stamp,payload FROM changes"):
        require(r["stamp"] == sha(r["payload"]), "Нарушена целостность журнала")
    for table, index in (("sections", "paragraphs"), ("facts", "words")):
        require(not c.execute(f"SELECT rowid FROM {table} EXCEPT SELECT rowid FROM {index}").fetchone()
                and not c.execute(f"SELECT rowid FROM {index} EXCEPT SELECT rowid FROM {table}").fetchone(),
                "Неполный поисковый индекс")
    return {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in
            ("threads", "turns", "items", "facts", "changes", "links", "reviews", "docs", "sections")}


def copy_db(c, target):
    target = secure_path(target)
    target.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
    target.touch(mode=0o600, exist_ok=False)
    with sqlite3.connect(target) as dst:
        c.backup(dst)
    dst.close()
    dst = connect(target)
    try:
        counts = integrity(dst)
        return {"copy": target.name, "counts": counts, "sha256": sha(target.read_bytes())}
    finally:
        dst.close()


def check_backup(name):
    require(re.fullmatch(r"[A-Za-z0-9_-]+", name), "Неверное имя копии")
    return HOME / "backups" / (name + ".sqlite")


def spans(numbers):
    out = []
    for n in numbers:
        if out and out[-1][1] == n - 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ",".join(str(a) if a == b else f"{a}–{b}" for a, b in out) or "—"


def unbound(c):
    """Reconcile the latest full page counts with attributed message IDs, without fetching text."""
    rows = c.execute("""WITH totals AS (
        SELECT t,n,max(id) AS last FROM reads WHERE outcome LIKE '{%' GROUP BY t,n
    ), bound AS (
        SELECT t,n,count(*) AS assigned FROM items WHERE role IN ('D','H','Q') GROUP BY t,n
    )
    SELECT v.t,v.n,json_extract(r.outcome,'$.functionCallOutput') - coalesce(b.assigned,0) AS missing
    FROM totals a JOIN reads r ON r.id=a.last JOIN turns v ON v.t=a.t AND v.n=a.n
    JOIN threads h ON h.alias=v.t LEFT JOIN bound b ON b.t=v.t AND b.n=v.n
    WHERE h.role='review' AND missing>0 ORDER BY v.t,v.n""")
    return {(r["t"], r["n"]): r["missing"] for r in rows}


def progress(c, alias=None):
    missing = unbound(c)
    if alias is not None:
        row = c.execute("SELECT * FROM threads WHERE alias=?", (alias,)).fetchone()
        require(row, "Нет такого источника")
        turns = list(c.execute("SELECT * FROM turns WHERE t=? ORDER BY n", (alias,)))
        items = {"тред": row["title"], "доступ": row["role"], "сверка": row["checked"],
                 "ошибка": row["error"], "увидены": spans(r["n"] for r in turns)}
        for label, field in (("прочитаны", "read_at"), ("разобраны", "reviewed"), ("пробелы", "gap")):
            items[label] = spans(r["n"] for r in turns if r[field])
        items["сверить входы"] = spans(n for t,n in missing if t == alias)
        items["продолжить"] = next((r["n"] for r in turns if not r["reviewed"] or r["gap"]
                                    or (alias, r["n"]) in missing), None) if row["role"] == "review" else None
        return items
    summary = dict(c.execute("SELECT role,count(*) FROM threads GROUP BY role"))
    summary.update(dict(c.execute("""SELECT count(*) AS seen, count(read_at) AS read,
        count(reviewed) AS reviewed,count(gap) AS gaps FROM turns
        JOIN threads ON t=alias WHERE role='review'""").fetchone()))
    summary["issues"] = c.execute(
        "SELECT count(*) FROM threads WHERE role!='excluded' AND error IS NOT NULL").fetchone()[0]
    summary["unbound"] = len(missing)
    summary["checked"] = c.execute("SELECT min(checked) FROM threads WHERE role='review'").fetchone()[0]
    summary["reads"] = dict(c.execute("""SELECT count(*) AS opened,sum(again) AS reopened,
        sum(pages) AS pages, sum(chars) AS chars,sum(bytes) AS bytes FROM reads""").fetchone())
    summary["docs"] = c.execute("SELECT count(*) FROM docs WHERE active").fetchone()[0]
    summary["warnings"] = c.execute("SELECT count(*) FROM branches WHERE warning IS NOT NULL").fetchone()[0]
    summary["facts"] = c.execute(f"SELECT count(*) FROM {ALL_SELECTED}").fetchone()[0]
    return summary


def inventory(c):
    """Local status of the selected snapshot, including threads with no known turns."""
    summary = progress(c)
    summary["coverage"] = {}
    missing = {t for t, n in unbound(c)} if summary["unbound"] else set()
    for archived, key in enumerate(("active", "archived")):
        counts = c.execute("""
            WITH per_thread AS (
                SELECT alias, error, checked, count(n) AS seen, count(read_at) AS read,
                       count(reviewed) AS reviewed, count(gap) AS gaps
                FROM threads LEFT JOIN turns ON t=alias
                WHERE role='review' AND archived=? GROUP BY alias
            )
            SELECT count(*) AS threads, sum(seen) AS seen, sum(read) AS read,
                   sum(reviewed) AS reviewed, sum(gaps) AS gaps,
                   count(CASE WHEN seen>0 AND seen=reviewed AND gaps=0
                         AND alias NOT IN (SELECT value FROM json_each(?))
                         AND error IS NULL AND checked IS NOT NULL THEN 1 END) AS complete
            FROM per_thread""", (archived, encode(sorted(missing)))).fetchone()
        summary["coverage"][key] = {field: counts[field] or 0 for field in counts.keys()}
    summary["links"] = c.execute(f"""SELECT count(*) FROM links l
        JOIN {ALL_SELECTED} a ON a.id=l.fact JOIN {ALL_SELECTED} b ON b.id=l.target""").fetchone()[0]
    summary["current"] = c.execute(f"SELECT count(*) FROM {SELECTED}").fetchone()[0]
    return summary
