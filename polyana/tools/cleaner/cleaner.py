"""Очередь «Сенешаля». Только явные снимки временных файлов."""

import argparse, datetime, hashlib, json, os, sqlite3, stat, time, uuid
from pathlib import Path


PROJECT = Path.home() / "Documents/ChatGPT/Сенешаль"
HOME = PROJECT / ".cleaner-local"
ROOTS = [PROJECT / "outputs", PROJECT / "work", Path("C:/Polyana/_work")]
DOLYA_QA = Path("C:/Polyana/Dolya/qa")
RUNS = Path("C:/Polyana/Tools/Bench59/runs")
ROUTE_RUN = Path("Route01/run-0f18b773c60a47acb3cb7e483467218b")
ROUTE_COPIES = {
    parent / filename
    for parent in (Path("Route01/runner"), ROUTE_RUN)
    for filename in (
        "cases.mjs", "clearance.mjs", "finish.mjs", "oracle.mjs",
        "probe.mjs", "smoke.mjs", "solver.mjs", "test.mjs", "blocked.bin",
    )
} | {ROUTE_RUN / "results.json"}
PROFILES = (
    Path("C:/Polyana/_work/Grove59_1612/profile"),
)
DELAY = 72 * 3600


BROWSER_TEMP = Path("C:/Polyana/_work/browser-temp")


def browser_db(p):
    roots = PROFILES
    if p.is_relative_to(BROWSER_TEMP):
        parts = p.relative_to(BROWSER_TEMP).parts
        if parts:
            roots += (BROWSER_TEMP / parts[0] / "profile",)
    for root in roots:
        if p.is_relative_to(root):
            rel = p.relative_to(root)
            return rel == Path("Default/declarative_performance_observer.db") or (
                len(rel.parts) == 4
                and rel.match("GPUPersistentCache/DawnGraphiteCache/*/cache.db")
            )
    return False


def valid(p):
    if not p.is_absolute() or ":" in str(p)[2:] or ".." in p.parts:
        raise ValueError(p)
    allowed = ROOTS + [
        a / "Saved" / b
        for a in Path("C:/Polyana/Unreal").glob("*")
        for b in ("Profiling", "Screenshots", "MovieRenders", "Logs")
    ]
    if p.is_relative_to(DOLYA_QA):
        rel = p.relative_to(DOLYA_QA)
        if (
            len(rel.parts) < 2
            or any(part.endswith((" ", ".")) or part.lower() in (
                "release", "src", "source", "assets", "scripts"
            ) for part in rel.parts)
            or (p.suffix.lower() not in (".png", ".log", ".csv")
                and rel != Path("Cavern01/pre-overlay-fix.exe")
                and rel not in ROUTE_COPIES)
        ):
            raise ValueError(f"Выберите отдельный расходный файл QA: {p}")
        allowed.append(DOLYA_QA)
    if p.is_relative_to(RUNS):
        if len(p.relative_to(RUNS).parts) < 2:
            raise ValueError(f"Нужно выбрать материалы внутри прогона: {p}")
        allowed.append(RUNS)
    if not any(p != r and p.is_relative_to(r) for r in allowed):
        raise ValueError(f"Вне временных каталогов: {p}")
    for node in [*reversed(p.parents), p]:
        if (
            node.name.lower() in (".git", ".codex", ".agents")
            or getattr(node.lstat(), "st_file_attributes", 0) & 1024
            or node.is_symlink()
        ):
            raise ValueError(f"Защищённый путь или ссылка: {node}")
    if p.is_relative_to(DOLYA_QA) and not stat.S_ISREG(p.lstat().st_mode):
        raise ValueError(f"Папки QA защищены: {p}")
    if p.resolve(strict=True) != p:
        raise ValueError(p)


CLOSE = Path("C:/Polyana/_work/Humanoit02-20261219-close")
MANIFEST = CLOSE / "review/owner-approved.json"
APPROVAL = "3c518717aa30ec71ec163607b7803722c03fd597d052e74429c18aa2e61fe652"
FORMATS = {".uasset": 884, ".umap": 25, ".blend": 20, ".uproject": 1}


def verified_bytes():
    try:
        valid(MANIFEST)
        if MANIFEST.stat().st_nlink != 1 or not MANIFEST.is_file():
            raise ValueError("Invalid manifest")
        raw = MANIFEST.read_bytes()
    except FileNotFoundError as e:
        raise ValueError("Missing approval") from e
    if hashlib.sha256(raw).hexdigest() != APPROVAL:
        raise ValueError("Manifest digest mismatch")
    return raw


def approved_files():
    from collections import Counter

    raw = verified_bytes()
    data = json.loads(raw)
    root = CLOSE / "reserve"
    files = data["files"]
    if data["root"] != str(root) or Counter(Path(k).suffix for k in files) != FORMATS:
        raise ValueError("Unexpected manifest scope")
    result = {}
    for name, saved in files.items():
        rel = Path(name)
        if rel.anchor or ".." in rel.parts or str(rel) != name or ":" in name:
            raise ValueError("Invalid relative path")
        result[str(root / rel)] = json.dumps(saved)
    if len(set(map(str.casefold, result))) != len(files):
        raise ValueError("Duplicate paths")
    return result


def stamp(p, approved=None):
    valid(p)
    s = p.stat()
    if (
        not stat.S_ISREG(s.st_mode)
        or s.st_nlink != 1
        or (p.suffix.lower() == ".db" and not browser_db(p))
        or (p.is_relative_to(RUNS) and p.suffix.lower() not in (
            ".utrace", ".csv", ".log", ".png", ".json"
        ))
        or p == MANIFEST
        or (p.suffix.lower() in FORMATS and approved is None)
        or p.suffix.lower() in (
            ".blend1",
            ".sqlite",
            ".key",
            ".pem",
        )
    ):
        raise ValueError(f"Защищённый файл: {p}")
    with p.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    actual = json.dumps(
        [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, digest]
    )
    if approved is not None and approved.get(str(p)) != actual:
        raise ValueError("Unapproved path or changed snapshot")
    return actual


def date(t):
    return (
        datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
        .astimezone()
        .isoformat(timespec="seconds")
    )


def connect():
    db = sqlite3.connect(HOME / "queue.sqlite", timeout=60, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.executescript("""
    PRAGMA journal_mode=WAL;
    PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS files(id TEXT,path TEXT,stamp TEXT,marked REAL,due REAL,note TEXT,status TEXT,PRIMARY KEY(id,path));
    CREATE UNIQUE INDEX IF NOT EXISTS active ON files(path COLLATE NOCASE) WHERE status IN ('pending','deleting');
    CREATE TABLE IF NOT EXISTS approvals(digest TEXT PRIMARY KEY, batch TEXT UNIQUE NOT NULL);
    CREATE TABLE IF NOT EXISTS events(at REAL,id TEXT,path TEXT,action TEXT,bytes INTEGER,note TEXT);
    """)
    return db


def event(db, r, status, info=""):
    db.execute(
        "UPDATE files SET status=? WHERE id=? AND path=?", (status, r["id"], r["path"])
    )
    db.execute(
        "INSERT INTO events VALUES(?,?,?,?,?,?)",
        (
            time.time(),
            r["id"],
            r["path"],
            status,
            json.loads(r["stamp"])[2],
            r["note"] + " " + info,
        ),
    )


def mark(db, paths, note):
    snapshot = {}
    for name in paths:
        p = Path(name).absolute()
        valid(p)
        if p.is_dir():
            for folder, dirs, files in os.walk(p, onerror=raise_error):
                for sub in dirs:
                    valid(Path(folder) / sub)
                for f in files:
                    x = Path(folder) / f
                    snapshot[x] = stamp(x)
        else:
            snapshot[p] = stamp(p)
    return enqueue(db, snapshot, note)


def mark_humanoit(db, paths, note):
    if list(map(str, paths)) != [str(MANIFEST)]:
        raise ValueError("Pass only the fixed owner-approved.json path")
    approved = approved_files()
    snapshot = {Path(p): stamp(Path(p), approved) for p in approved}
    return enqueue(db, snapshot, note, APPROVAL)


def enqueue(db, snapshot, note, digest=None):
    if not snapshot:
        raise ValueError("Нет файлов")
    key = uuid.uuid4().hex[:16]
    db.execute("BEGIN IMMEDIATE")
    with db:
        if digest:
            if not db.execute("INSERT OR IGNORE INTO approvals VALUES(?,?)",
                              (digest, key)).rowcount:
                raise ValueError("Approval already used")
        now = time.time()
        for p, s in snapshot.items():
            db.execute(
                "INSERT INTO files VALUES(?,?,?,?,?,?,?)",
                (key, str(p), s, now, now + DELAY, note, "pending"),
            )
            event(
                db,
                dict(id=key, path=str(p), stamp=s, note=note),
                "pending",
                "до " + date(now + DELAY),
            )
    print(key, len(snapshot), date(now + DELAY))
    return key


def raise_error(e):
    raise e


def cancel(db, key):
    db.execute("BEGIN IMMEDIATE")
    with db:
        rows = db.execute(
            "SELECT * FROM files WHERE id=? AND status='pending'", (key,)
        ).fetchall()
        for r in rows:
            event(db, r, "cancelled")
    print("Снято", len(rows))


def sweep(db):
    result = {}
    approved = None
    db.execute("BEGIN IMMEDIATE")
    with db:
        # После прерывания между unlink и записью результата не повторять удаление.
        for r in db.execute("SELECT * FROM files WHERE status='deleting'").fetchall():
            event(db, r, "review", "прервано")
            result["review"] = result.get("review", 0) + 1
        rows = db.execute(
            "SELECT id,path FROM files WHERE status='pending' AND due<=?",
            (time.time(),),
        ).fetchall()
        batch = db.execute("SELECT batch FROM approvals WHERE digest=?",
                           (APPROVAL,)).fetchone()
        for row in rows:
            if not db.in_transaction:
                db.execute("BEGIN IMMEDIATE")
            r = db.execute(
                "SELECT * FROM files WHERE id=? AND path=? AND status='pending'",
                tuple(row),
            ).fetchone()
            if not r:
                continue
            if r["due"] != r["marked"] + DELAY or time.time() < r["due"]:
                continue
            p = Path(r["path"])
            info = ""
            try:
                special = batch is not None and r["id"] == batch[0]
                if special:
                    if approved is None:
                        approved = approved_files()
                    if approved.get(r["path"]) != r["stamp"]:
                        raise ValueError("Queue differs from approval")
                if stamp(p, approved if special else None) != r["stamp"]:
                    status = "changed"
                else:
                    event(db, r, "deleting")
                    db.commit()
                    db.execute("BEGIN IMMEDIATE")
                    if (
                        db.execute(
                            "SELECT status FROM files WHERE id=? AND path=?", tuple(row)
                        ).fetchone()[0]
                        != "deleting"
                    ):
                        continue
                    if special:
                        # Recheck the pinned bytes and the complete file after commit.
                        verified_bytes()
                        stamp(p, approved)
                    valid(p)
                    s = p.stat()
                    if [
                        s.st_dev,
                        s.st_ino,
                        s.st_size,
                        s.st_mtime_ns,
                        s.st_ctime_ns,
                    ] != json.loads(r["stamp"])[:5] or s.st_nlink != 1:
                        status = "changed"
                    else:
                        p.unlink()
                        status = "deleted"
            except FileNotFoundError:
                status = "missing"
            except (ValueError, RuntimeError) as e:
                status, info = "review", str(e)
            except OSError as e:
                status, info = "pending", str(e)
            event(db, r, status, info)
            db.commit()
            result[status] = result.get(status, 0) + 1
    print(json.dumps(result))


def report(db):
    db.execute("BEGIN IMMEDIATE")
    with db:
        for name, query in [
            ("journal", "SELECT * FROM events ORDER BY rowid"),
            (
                "pending",
                "SELECT * FROM files WHERE status IN ('pending','deleting') ORDER BY due",
            ),
        ]:
            tmp = HOME / (name + ".tmp")
            with tmp.open("w", encoding="utf-8") as out:
                for r in db.execute(query):
                    item = dict(r)
                    if "stamp" in item:
                        item["bytes"] = json.loads(item.pop("stamp"))[2]
                    for k in ("at", "marked", "due"):
                        if k in item:
                            item[k] = date(item[k])
                    print(json.dumps(item, ensure_ascii=False), file=out)
            tmp.replace(HOME / (name + ".jsonl"))
        for r in db.execute(
            "SELECT id,due,note,count(*) FROM files WHERE status='pending' GROUP BY id"
        ):
            print(r[0], date(r[1]), r[3], r[2])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    add = actions.add_parser("mark")
    add.add_argument("--reason", required=True)
    add.add_argument("--humanoit-20261219", action="store_true")
    add.add_argument("paths", nargs="+")
    actions.add_parser("cancel").add_argument("id")
    actions.add_parser("list")
    actions.add_parser("run")
    args = parser.parse_args()
    HOME.mkdir(exist_ok=True)
    db = connect()
    if args.action == "mark":
        action = mark_humanoit if args.humanoit_20261219 else mark
        action(db, [Path(x) for x in args.paths], args.reason)
    if args.action == "cancel":
        cancel(db, args.id)
    if args.action == "run":
        import msvcrt

        with (HOME / "run.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            sweep(db)
    report(db)
    db.close()
