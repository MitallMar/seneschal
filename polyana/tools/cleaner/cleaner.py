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
    check_path(p)


def check_path(p):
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


def stamp(p, approved=None, project=None):
    if project is None:
        valid(p)
    else:
        project_file(project, p)
    return checked_stamp(p, approved)


def checked_stamp(p, approved=None):
    if p.is_relative_to(RUNS) and p.suffix.lower() not in (
        ".utrace", ".csv", ".log", ".png", ".json"
    ):
        raise ValueError(f"Защищённый файл: {p}")
    return regular_stamp(p, approved)


def regular_stamp(p, approved=None):
    s = p.stat()
    if (
        not stat.S_ISREG(s.st_mode)
        or s.st_nlink != 1
        or (p.suffix.lower() == ".db" and not browser_db(p))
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
    CREATE TABLE IF NOT EXISTS project_proofs(id TEXT,path TEXT,proof TEXT,PRIMARY KEY(id,path));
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



DOLYA = Path("C:/Polyana/Dolya")



# Pin just the approved private local/ root without publishing its path.
LOCAL_ROOT_ID = "cf3804a4157a4920151b1898a13ee03b686273377b5b00e83f98ae85fd4a2aa6"


def private_local(root):
    name = root.as_posix().casefold().encode("utf-8")
    return root.name.lower() == "local" and hashlib.sha256(name).hexdigest() == LOCAL_ROOT_ID


def local_git(root):
    import subprocess
    repo = root.parent
    check_path(root)
    local_index(root)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}

    def git(*args):
        try:
            return subprocess.check_output(
                ["git", "--no-optional-locks", "-C", str(repo), *args],
                env=env, stderr=subprocess.DEVNULL, timeout=15
            ).decode("utf-8")
        except (OSError, subprocess.SubprocessError) as e:
            raise ValueError("Cannot verify ignored project data") from e

    if Path(git("rev-parse", "--show-toplevel").strip()) != repo:
        raise ValueError("Unexpected repository")
    git("check-ignore", "--no-index", "--", "local/")
    tracked = git("ls-files", "-z", "--cached", "--", "local/")
    tracked += git("ls-tree", "-r", "-z", "--name-only", "HEAD", "--", "local/")
    return {repo / name for name in tracked.split("\0") if name}


def local_index(root):
    # Only inspect metadata here. The deletion path validator still rejects .git.
    gitdir = root.parent / ".git"
    index = gitdir / "index"
    for node in (gitdir, index):
        st = node.lstat()
        if getattr(st, "st_file_attributes", 0) & 1024 or node.is_symlink():
            raise ValueError("Unexpected Git metadata link")
    if not stat.S_ISREG(st.st_mode):
        raise ValueError("Cannot verify index")
    return st


def local_untracked(root, p, cache):
    # Re-read Git on index replacement or modification, also between sweep passes.
    st = local_index(root)
    key = ("tracked", root, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
    if key not in cache:
        cache[key] = local_git(root)
    if p in cache[key]:
        raise ValueError("Tracked file")
    for parent in p.parents:
        if parent == root.parent:
            break
        if os.path.lexists(parent / ".git"):
            raise ValueError("Nested repository")


def local_policy(root, p, kind, keep):
    import re
    rel = p.relative_to(root)
    tokens = set(re.split(r"[\W_]+", rel.as_posix().casefold()))
    if p == keep or tokens & {
        "final", "finals", "approved", "original", "originals", "source", "sources",
        "src", "input", "inputs", "user", "assets", "reference", "references",
        "refs", "backup", "backups", "archive", "recovery", "gallery", "evidence",
        "private", "release", "exports", "export", "weights", "models", "textures",
        "photos", "photo", "node", "secret", "tokens", "credentials", "чистовик",
        "исходники", "резерв", "архив", "эталон"
    }:
        raise ValueError("Protected local material")
    ext = p.suffix.lower()
    if (kind == "cache" and ext == ".pyc" and p.parent.name == "__pycache__"
            and keep == p.parent.parent / (p.name.split(".")[0] + ".py")):
        return
    if not any(re.fullmatch(
        r"(?:drafts?|scratch|temp|tmp|trials?|checks?|intermediate|черновики|пробы)\d*"
        r"|[\w-]+-check-[0-9a-f]{8}", part.casefold()) for part in rel.parts[:-1]):
        raise ValueError("Expected disposable subdirectory")
    images = {".png", ".jpg", ".jpeg", ".webp"}
    drafts = images | {".csv", ".log", ".txt"}
    if kind == "draft" and ext in drafts:
        return
    if kind == "film" and ext in images and keep.suffix.lower() == ".mp4":
        return
    if (kind == "duplicate" and keep.suffix.lower() == ext
            and ext in drafts | {".json", ".npy", ".npz"}):
        return
    raise ValueError("Unsupported local material")


def project_scope(root):
    if private_local(root):
        return
    if (not root.is_relative_to(DOLYA) or ".." in root.parts
            or root.is_relative_to(DOLYA_QA)):
        raise ValueError("Invalid project root")


def project_file(root, p):
    if (not p.is_relative_to(root) or p == root or p.is_relative_to(DOLYA_QA)
            or any(part.endswith((" ", ".")) or part.startswith(".")
                   or ":" in part for part in p.parts[1:])):
        raise ValueError(f"Outside project scope: {p}")
    check_path(p)
    st = p.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        raise ValueError(f"Expected single regular file: {p}")
    return st


def project_policy(root, p, kind, keep):
    import re
    if p == keep:
        raise ValueError("Cannot retain deletion target")
    parents = [x.lower() for x in p.relative_to(DOLYA).parts[:-1]]
    tokens = set(re.split(r"[\W_]+", "/".join(parents + [p.stem.lower()])))
    if tokens & {"final", "release", "backup", "backups", "assets", "gallery",
                 "production", "original", "originals", "clean", "reserve", "saved", "releases",
                 "чистовик", "архив", "резерв", "канон", "исходники"}:
        raise ValueError(f"Protected project material: {p}")
    ext = p.suffix.lower()
    if kind == "cache":
        if (ext == ".pyc" and p.parent.name == "__pycache__"
                and keep == p.parent.parent / (p.name.split(".")[0] + ".py")):
            return
    elif not tokens & {"src", "source", "scripts", "content", "addons"}:
        temp = any(re.fullmatch(r"(?:\d+-)?(?:trials|check|rebuild|drafts?|temp|scratch|intermediate|cache|пробы|черновики)\d*", x)
                   for x in parents)
        if temp and kind == "film" and ext in {".jpg", ".jpeg", ".png"} and keep.suffix.lower() == ".mp4":
            return
        if temp and kind == "duplicate" and ext in {
                ".jpg", ".jpeg", ".png", ".bin", ".rgb", ".json", ".log", ".csv", ".txt"
        } and keep.suffix.lower() == ext:
            return
        if temp and kind == "draft" and ext in {".jpg", ".jpeg", ".png", ".log", ".csv"}:
            return
    raise ValueError(f"Not a disposable project file: {p}")


def keep_stamp(root, keep, cache):
    try:
        st = project_file(root, keep)
    except FileNotFoundError as e:
        raise ValueError("Missing retained file") from e
    if not st.st_size:
        raise ValueError("Empty retained file")
    meta = [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]
    if keep not in cache or cache[keep][:5] != meta:
        with keep.open("rb") as f:
            cache[keep] = meta + [hashlib.file_digest(f, "sha256").hexdigest()]
    return cache[keep]


def project_snapshot(p, proof, cache):
    root, digest, kind, retained, expected = proof
    root, keep = Path(root), Path(retained)
    project_scope(root)
    if private_local(root):
        project_file(root, p)
        local_untracked(root, p, cache)
        local_policy(root, p, kind, keep)
    else:
        project_policy(root, p, kind, keep)
    if keep_stamp(root, keep, cache) != expected:
        raise ValueError("Retained file changed")
    actual = stamp(p, project=root)
    if kind == "duplicate" and json.loads(actual)[-1] != expected[-1]:
        raise ValueError("Duplicate differs from original")
    return actual


def project_csv(db, root, manifest, digest, note):
    import csv, io
    digest = digest.lower()
    project_scope(root)
    project_file(root, manifest)
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("CSV changed")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != ["path", "bytes", "type", "retained"]:
        raise ValueError("Expected path,bytes,type,retained")
    snapshot, proofs, cache = {}, {}, {}
    for row in reader:
        if None in row or not all(row.values()):
            raise ValueError("Invalid CSV row")
        for name in (row["path"], row["retained"]):
            if Path(name).anchor or ".." in Path(name).parts or ":" in name:
                raise ValueError("Expected relative path")
        p, keep = root / row["path"], root / row["retained"]
        if p in snapshot or p == manifest.absolute():
            raise ValueError("Duplicate path or manifest target")
        proof = [str(root), digest, row["type"], str(keep), keep_stamp(root, keep, cache)]
        saved = project_snapshot(p, proof, cache)
        if json.loads(saved)[2] != int(row["bytes"]):
            raise ValueError(f"Size mismatch: {p}")
        snapshot[p], proofs[p] = saved, proof
    if not snapshot or snapshot.keys() & cache.keys():
        raise ValueError("Empty group or retained file selected")
    print("Verified", len(snapshot), sum(json.loads(v)[2] for v in snapshot.values()))
    if db is not None:
        if not note or not note.strip():
            raise ValueError("Missing reason")
        return enqueue(db, snapshot, note, proofs=proofs)



# Separate frozen reviews. No caller-supplied root, path list or digest.
AUDIT_BASE = Path("C:/Polyana")
AUDIT_DIR = AUDIT_BASE / "_audit/Dolya-20261227"
AUDIT_CSV = "99ff13a0aa63100d797b52194b0bc51ebe3b60e6b1e52e27ec3ad63208124b46"
AUDIT_PROOF = "ccd11e581f626dd79fd271c3a163e952ff7c93f27e1807ebede8fb1c181204d0"
AUDIT_TOTAL = (4210, 3023956733, 528)
AUDIT_ROUTES = {"mark": 59, "csv": 62, "exception": 4089}


GROWTH_DIR = AUDIT_BASE / "_audit/Growth-20261227"
GROWTH_CSV = "b29d41edaeb4afe689a3e3a47da7f5cfebe5f775a3bef19fe1a17085e7e13440"
GROWTH_PROOF = "d958dd64bbddbfd9bd8acaffc370c1979007cd92285b4a4f2681b086cf5fdfd8"
GROWTH_GUARDS = "bde79aa3e37ddcdb00a1f0928703a83742a9e4839dc39aa2d99fa35375ffc1a8"
GROWTH_TOTAL = (3210, 41887819403, 62)
GROWTH_ROUTES = {"mark": 2757, "exception": 453}
GROWTH_COUNTS = (1393, 86)


def audit_meta(p):
    check_path(p)
    s = p.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise ValueError("Invalid review file")
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def audit_path(name, retained=False, growth=False):
    rel = Path(name)
    if growth:
        if not name.startswith(("00/03_Codex/Anna_C1/", "_work/",
                                "Tools/Bench59/", "Unreal/Forest59_1212/")):
            raise ValueError("Outside growth review")
    elif (not name.startswith(("Dolya/", "Ustye/", "_work/"))
            and not (retained and name.startswith("polyana/ustye/shift26/"))):
        raise ValueError("Outside frozen review")
    if (rel.anchor or rel.as_posix() != name or ":" in name or
            any(x.startswith(".") or x.endswith((" ", ".")) for x in rel.parts)):
        raise ValueError("Unsafe path in review")
    return (PROJECT if name.startswith("polyana/") else AUDIT_BASE) / rel


def audit_control(growth=False):
    root = GROWTH_DIR if growth else AUDIT_DIR
    names = ["review.csv", "proof.json"]
    if growth:
        names.append("guards.json")
    try:
        return [audit_meta(root / name) for name in names]
    except FileNotFoundError as e:
        raise ValueError("Missing review") from e


def audit_read(path, digest):
    before = audit_meta(path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest or before != audit_meta(path):
        raise ValueError("Frozen review changed")
    return data


def growth_guards():
    raw = json.loads(audit_read(GROWTH_DIR / "guards.json", GROWTH_GUARDS))
    guards = {audit_path(k, growth=True): v for k, v in raw.items()}
    if len(guards) != GROWTH_COUNTS[0]:
        raise ValueError("Invalid guard count")
    return guards


def verify_guards(guards):
    for p, expected in guards.items():
        try:
            audit_meta(p)
            st = p.stat()
        except FileNotFoundError as e:
            raise ValueError("Missing guard") from e
        if [st.st_size, st.st_mtime] != expected:
            raise ValueError("Changed guard")


def audit_entries(growth=False):
    import csv, io
    from collections import Counter

    root, digest, manifest, total, routes = (
        (GROWTH_DIR, GROWTH_PROOF, GROWTH_CSV, GROWTH_TOTAL, GROWTH_ROUTES)
        if growth else (AUDIT_DIR, AUDIT_PROOF, AUDIT_CSV, AUDIT_TOTAL, AUDIT_ROUTES)
    )
    proof = json.loads(audit_read(root / "proof.json", digest))
    rows = list(csv.DictReader(io.StringIO(
        audit_read(root / "review.csv", manifest).decode("utf-8-sig"), newline="")))
    targets, kept = proof["targets"], proof["retained"]
    if (proof["sha256"] != manifest or
            (len(rows), sum(v[2] for v in targets.values()), len(kept)) != total
            or Counter(r["route"] for r in rows) != routes
            or {r["path"] for r in rows} != set(targets)
            or {r["retained"] for r in rows} != set(kept)):
        raise ValueError("Wrong review scope")
    entries = {}
    originals = set()
    for row in rows:
        name, other = row["path"], row["retained"]
        p = audit_path(name, growth=growth)
        keep = audit_path(other, retained=True, growth=growth)
        if growth and (p.suffix.lower() not in {"", ".png", ".obj", ".pch", ".bin", ".utrace"}
                       or "binaries" in (x.lower() for x in p.parts)):
            raise ValueError("Protected growth target")
        a, b = targets[name], kept[other]
        if (int(row["bytes"]) != a[2] or row["sha256"] != a[-1]
                or row["keep_sha256"] != b[-1] or not b[2]
                or (row["type"] == "duplicate" and a[-1] != b[-1])
                or p.suffix.lower() in {".exe", ".lnk", ".mp4", ".db"}):
            raise ValueError("Invalid review pair")
        originals.add(keep)
        entries[p] = (json.dumps(a), [row["route"], digest,
                                      row["type"], str(keep), b])
    if len(entries) != len(rows) or len(originals) != len(kept) or entries.keys() & originals:
        raise ValueError("Duplicate or overlapping review paths")
    if growth:
        bench = [v for p, (_, v) in entries.items()
                 if p.is_relative_to(RUNS) and v[0] == "exception"]
        if len(bench) != GROWTH_COUNTS[1] or any(v[2] != "cache" for v in bench):
            raise ValueError("Unexpected Bench59 exceptions")
        guards = growth_guards()
        if entries.keys() & guards.keys():
            raise ValueError("Guard selected")
        verify_guards(guards)
    return entries


def audit_snapshot(p, entry, cache):
    saved, proof = entry
    route, digest, kind, other, expected = proof
    keep = Path(other)
    if route == "csv":
        actual = project_snapshot(p, [str(DOLYA), digest, kind, other, expected], cache)
    else:
        try:
            if audit_meta(keep) != expected[:5]:
                raise ValueError("Retained file changed")
            if cache.get(keep) != expected:
                with keep.open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() != expected[-1]:
                        raise ValueError("Retained digest mismatch")
                if audit_meta(keep) != expected[:5]:
                    raise ValueError("Retained file changed during verification")
                cache[keep] = expected
        except FileNotFoundError as e:
            raise ValueError("Missing retained file") from e
        if route == "mark":
            actual = stamp(p)
        elif route == "exception":
            check_path(p)
            if digest == GROWTH_PROOF and p.is_relative_to(RUNS) and kind == "cache":
                actual = regular_stamp(p)
            else:
                actual = checked_stamp(p)
        else:
            raise ValueError("Unknown route")
    if actual != saved or audit_meta(p) != json.loads(saved)[:5]:
        raise ValueError("Review target changed")
    return actual


def mark_audit(db, note, growth=False):
    if not note.strip():
        raise ValueError("Missing reason")
    entries = audit_entries(growth)
    cache = {}
    snapshot = {p: audit_snapshot(p, entry, cache) for p, entry in entries.items()}
    if entries != audit_entries(growth):
        raise ValueError("Review changed")
    return enqueue(db, snapshot, note, GROWTH_PROOF if growth else AUDIT_PROOF,
                   {p: entry[1] for p, entry in entries.items()})



# Fixed approvals for two independent whole-copy reviews. Never accept a path
# or a manifest digest from the caller.
COPY_REVIEW = AUDIT_BASE / "_audit/UE-copies-20261227"
COPY_CSV = "c801b7011043fc75610fc5d99eab634d2a213ce5d20c13f765b0d5ca9a3a9722"
COPY_PROOF = "5b99ab23ddfc5a4d7ab42f2d45e8d4e8170a0ff38bf39d2d364b11c1b4bb98e6"
COPY_DIRS = "55d6c3f52b8b2694b2537b3319338a68b91daeb364ceade4c90d202b76097f4f"
COPY_TOTALS = {
    "anna": ("_work/AnnaForest01/Copy", 4319, 10945524683),
    "water": ("_work/WaterFlight1712/Copy", 4099, 10262764106),
}
COPY_ORIGINALS = 4347


def copy_token(label):
    return COPY_PROOF + ":" + label


def copy_path(name):
    rel = Path(name)
    if (rel.anchor or rel.as_posix() != name or ":" in name or not rel.parts
            or any(t.startswith(".") or t.endswith((" ", ".")) for t in rel.parts)):
        raise ValueError("Invalid copy path")
    return AUDIT_BASE / rel


def copy_plan(label):
    import csv, io

    folder, count, size = COPY_TOTALS[label]
    root = copy_path(folder)
    dirs = json.loads(audit_read(COPY_REVIEW / "dirs.json", COPY_DIRS))
    data = json.loads(audit_read(COPY_REVIEW / "proof.json", COPY_PROOF))
    raw = audit_read(COPY_REVIEW / "review.csv", COPY_CSV)
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    targets, kept = data["targets"], data["retained"]
    if (data["sha256"] != COPY_CSV or len(kept) != COPY_ORIGINALS
            or set(dirs) != {v[0] for v in COPY_TOTALS.values()}
            or len(rows) != len(targets) or len(rows) != sum(v[1] for v in COPY_TOTALS.values())
            or {r["path"] for r in rows} != set(targets)
            or {r["retained"] for r in rows} != set(kept)):
        raise ValueError("Copy scope mismatch")
    folders = {str(copy_path(folder + "/" + name)) for name in dirs[folder]}
    entries = {}
    for row in rows:
        name, other = row["path"], row["retained"]
        if not name.startswith(folder + "/"):
            continue
        p, keep = copy_path(name), copy_path(other)
        a, b = targets[name], kept[other]
        if (row["type"] != "duplicate" or row["route"] != "exception"
                or not other.startswith(("Unreal/Forest59_1212/", "_audit/UE-copies-20261227/recovery/"))
                or a[2] != b[2] or not a[2] or a[:2] == b[:2]
                or int(row["bytes"]) != a[2] or row["sha256"] != a[5]
                or row["keep_sha256"] != b[5] or a[5] != b[5]):
            raise ValueError("Copy pair mismatch")
        entries[p] = (a, ["whole-copy", copy_token(label), "duplicate", str(keep), b])
    if len(entries) != count or sum(a[2] for a, _ in entries.values()) != size:
        raise ValueError("Copy count or size mismatch")
    return root, folders, entries


def copy_tree(plan):
    root, folders, entries = plan
    check_path(root)
    expected = {str(p) for p in entries}
    seen, files = set(), set()
    for parent, subdirs, names in os.walk(root, onerror=raise_error, followlinks=False):
        for name in subdirs:
            child = Path(parent) / name
            if str(child) not in folders:
                raise ValueError("Unexpected copy directory")
            check_path(child)
            seen.add(str(child))
        files.update(str(Path(parent) / name) for name in names)
    if seen != folders or files != expected:
        raise ValueError("Copy tree changed")


def copy_pairs(plan):
    for p, (saved, proof) in plan[2].items():
        yield p, saved, True
        yield Path(proof[3]), proof[4], False


def copy_recheck(plan):
    copy_tree(plan)
    for p, saved, _ in copy_pairs(plan):
        if audit_meta(p) != saved[:5]:
            raise ValueError("Copy or retained file changed")


def mark_copy(db, label, note):
    if not note.strip():
        raise ValueError("Missing reason")
    plan = copy_plan(label)
    copy_tree(plan)
    for p, saved, _ in copy_pairs(plan):
        if audit_meta(p) != saved[:5]:
            raise ValueError("Copy identity mismatch")
        with p.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != saved[5]:
                raise ValueError("Copy content mismatch")
    return enqueue(db, {p: json.dumps(a) for p, (a, _) in plan[2].items()},
                   note, copy_token(label), {p: v for p, (_, v) in plan[2].items()})




def commit_copy(plan, label):
    """Lock the complete set first. Stage delete-on-close only on verified handles."""
    import ctypes as ct
    from ctypes import wintypes as w
    from contextlib import ExitStack

    api = ct.WinDLL("kernel32", use_last_error=True)
    def bind(name, result, *args):
        f = getattr(api, name)
        f.argtypes, f.restype = args, result
        return f

    def require(ok):
        if not ok:
            raise ct.WinError(ct.get_last_error())

    invalid = w.HANDLE(-1).value
    open_file = bind("CreateFileW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD,
                     w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
    close = bind("CloseHandle", w.BOOL, w.HANDLE)
    read = bind("ReadFile", w.BOOL, w.HANDLE, w.LPVOID, w.DWORD,
                ct.POINTER(w.DWORD), w.LPVOID)
    disposition = bind("SetFileInformationByHandle", w.BOOL, w.HANDLE,
                       ct.c_int, w.LPVOID, w.DWORD)
    watch = bind("FindFirstChangeNotificationW", w.HANDLE, w.LPCWSTR, w.BOOL, w.DWORD)
    stop = bind("FindCloseChangeNotification", w.BOOL, w.HANDLE)
    wait = bind("WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)

    def toggle(handle, delete):
        flag = w.BOOL(delete)
        # FileDispositionInfo. Never use a recursive or path-based fallback.
        require(disposition(handle, 4, ct.byref(flag), ct.sizeof(flag)))

    with ExitStack() as locks, ExitStack() as copies:
        root = plan[0]
        check_path(root)
        monitor = watch(str(root), True, 3)  # file and directory names
        require(monitor != invalid)
        locks.callback(stop, monitor)
        copy_tree(plan)
        handles = []
        buf, n = ct.create_string_buffer(1024 * 1024), w.DWORD()
        for p, saved, target in copy_pairs(plan):
            if audit_meta(p) != saved[:5]:
                raise ValueError("File identity changed")
            # GENERIC_READ, DELETE for copies only, share read only,
            # OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT.
            h = open_file(str(p), 0x80000000 | (0x10000 if target else 0),
                          1, None, 3, 0x00200000, None)
            require(h != invalid)
            (copies if target else locks).callback(close, h)
            if target:
                handles.append(h)
            hasher = hashlib.sha256()
            while True:
                require(read(h, buf, len(buf), ct.byref(n), None))
                if not n.value:
                    break
                hasher.update(memoryview(buf)[:n.value])
            if hasher.hexdigest() != saved[5]:
                raise ValueError("File digest changed")
        copy_recheck(plan)
        if copy_plan(label) != plan:
            raise ValueError("Approval changed")
        if wait(monitor, 0) != 258:  # WAIT_TIMEOUT
            raise ValueError("Copy changed while locking")
        staged = []
        try:
            for h in handles:
                toggle(h, True)
                staged.append(h)
            if wait(monitor, 0) != 258:
                raise ValueError("Copy changed during staging")
        except BaseException:
            failure = None
            for h in reversed(staged):
                try:
                    toggle(h, False)
                except OSError as e:
                    failure = e
            if failure:
                raise RuntimeError("Verify staged files after rollback error") from failure
            raise
    if any(os.path.lexists(p) for p in plan[2]):
        raise ValueError("Check file removal after closing handles")


def sweep_copy(db, label, key, result):
    db.execute("BEGIN IMMEDIATE")
    with db:
        rows = db.execute(
            "SELECT files.*,proof FROM files LEFT JOIN project_proofs USING(id,path) "
            "WHERE id=?", (key,)
        ).fetchall()
        pending = [r for r in rows if r["status"] == "pending"]
        if not pending or all(r["due"] > time.time() for r in pending):
            return
        try:
            plan = copy_plan(label)
            if (len(rows) != len(pending) or len({r["marked"] for r in rows}) != 1
                    or any(r["due"] != r["marked"] + DELAY or time.time() < r["due"]
                           or not r["proof"] for r in rows)
                    or {r["path"]: (json.loads(r["stamp"]), json.loads(r["proof"]))
                        for r in rows} != {str(p): entry for p, entry in plan[2].items()}):
                raise ValueError("Incomplete or changed copy batch")
            for r in rows:
                event(db, r, "deleting")
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            if copy_plan(label) != plan:
                raise ValueError("Review changed")
            commit_copy(plan, label)
            status, info = "deleted", ""
        except (ValueError, RuntimeError, OSError) as exc:
            status, info = "review", str(exc)
        for r in pending:
            event(db, r, status, info)
        result[status] = result.get(status, 0) + len(pending)

def enqueue(db, snapshot, note, digest=None, proofs=None):
    if not snapshot:
        raise ValueError("Нет файлов")
    key = uuid.uuid4().hex[:16]
    db.execute("BEGIN IMMEDIATE")
    with db:
        if digest:
            if not db.execute("INSERT OR IGNORE INTO approvals VALUES(?,?)",
                              (digest, key)).rowcount:
                raise ValueError("Approval already used")
        kept = {Path(json.loads(r[0])[3]) for r in db.execute(
            "SELECT proof FROM project_proofs JOIN files USING(id,path) "
            "WHERE status IN ('pending','deleting')")}
        if db.execute("SELECT 1 FROM approvals JOIN files ON batch=id "
                      "WHERE digest=? AND status IN ('pending','deleting') LIMIT 1",
                      (GROWTH_PROOF,)).fetchone():
            kept.update(growth_guards())
        if snapshot.keys() & kept:
            raise ValueError("Target retained by active group")
        if proofs:
            active = {Path(r[0]) for r in db.execute(
                "SELECT path FROM files WHERE status IN ('pending','deleting')")}
            if snapshot.keys() & active or any(Path(x[3]) in active for x in proofs.values()):
                raise ValueError("Conflict with active group")
            for label in COPY_TOTALS:
                if digest == copy_token(label):
                    plan = copy_plan(label)
                    if plan[2] != {p: (json.loads(v), proofs[p]) for p, v in snapshot.items()}:
                        raise ValueError("Unexpected copy selection")
                    copy_recheck(plan)
            if digest == GROWTH_PROOF:
                guards = growth_guards()
                if guards.keys() & (active | snapshot.keys()):
                    raise ValueError("Guard overlaps queue")
                verify_guards(guards)
            if digest in (AUDIT_PROOF, GROWTH_PROOF):
                for p, proof in proofs.items():
                    if (audit_meta(p) != json.loads(snapshot[p])[:5]
                            or audit_meta(Path(proof[3])) != proof[4][:5]):
                        raise ValueError("Review changed before enqueue")
            db.executemany("INSERT INTO project_proofs VALUES(?,?,?)",
                           [(key, str(p), json.dumps(v)) for p,v in proofs.items()])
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
    retained_cache = {}
    db.execute("BEGIN IMMEDIATE")
    with db:
        # После прерывания между unlink и записью результата не повторять удаление.
        for r in db.execute("SELECT * FROM files WHERE status='deleting'").fetchall():
            event(db, r, "review", "прервано")
            result["review"] = result.get("review", 0) + 1
        db.commit()
        for label in COPY_TOTALS:
            batch = db.execute("SELECT batch FROM approvals WHERE digest=?",
                               (copy_token(label),)).fetchone()
            if batch:
                sweep_copy(db, label, batch[0], result)
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute(
            "SELECT id,path FROM files WHERE status='pending' AND due<=? "
            "AND id NOT IN (SELECT batch FROM approvals WHERE digest IN (?,?))",
            (time.time(), copy_token("anna"), copy_token("water")),
        ).fetchall()
        batch = db.execute("SELECT batch FROM approvals WHERE digest=?",
                           (APPROVAL,)).fetchone()
        batches = {key: digest == GROWTH_PROOF for key, digest in db.execute(
            "SELECT batch,digest FROM approvals WHERE digest IN (?,?)",
            (AUDIT_PROOF, GROWTH_PROOF))}
        reviews = {}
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
                record = db.execute(
                    "SELECT proof FROM project_proofs WHERE id=? AND path=?", tuple(row)
                ).fetchone()
                audited = r["id"] in batches
                if audited:
                    growth = batches[r["id"]]
                    if growth not in reviews:
                        reviews[growth] = (None, {})
                        reviews[growth] = (audit_control(growth), audit_entries(growth))
                    control, entries = reviews[growth]
                    entry = entries.get(p)
                    if (not entry or not record or entry[0] != r["stamp"]
                            or entry[1] != json.loads(record[0])):
                        raise ValueError("Not in approved review")
                    actual = audit_snapshot(p, entry, retained_cache)
                elif record:
                    proof = json.loads(record[0])
                    actual = project_snapshot(p, proof, retained_cache)
                else:
                    actual = stamp(p, approved if special else None)
                if actual != r["stamp"]:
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
                    if audited:
                        if control != audit_control(growth):
                            raise ValueError("Approval files changed")
                        audit_snapshot(p, entry, retained_cache)
                    elif record:
                        if project_snapshot(p, proof, retained_cache) != r["stamp"]:
                            raise ValueError("Project file changed")
                    else:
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
    for operation in ("check-csv", "mark-csv"):
        csv_action = actions.add_parser(operation)
        csv_action.add_argument("--root", type=Path, required=True)
        csv_action.add_argument("--sha256", required=True)
        csv_action.add_argument("--reason", required=operation == "mark-csv")
        csv_action.add_argument("manifest", type=Path)
    actions.add_parser("mark-audit-20261227").add_argument("--reason", required=True)
    actions.add_parser("mark-growth-20261227").add_argument("--reason", required=True)
    copies = actions.add_parser("mark-copy-20261227")
    copies.add_argument("label", choices=tuple(COPY_TOTALS))
    copies.add_argument("--reason", required=True)
    args = parser.parse_args()
    if args.action == "check-csv":
        project_csv(None, args.root, args.manifest, args.sha256, None)
        raise SystemExit(0)
    HOME.mkdir(exist_ok=True)
    db = connect()
    if args.action == "mark-copy-20261227":
        mark_copy(db, args.label, args.reason)
    if args.action == "mark-growth-20261227":
        mark_audit(db, args.reason, growth=True)
    if args.action == "mark-audit-20261227":
        mark_audit(db, args.reason)
    if args.action == "mark-csv":
        project_csv(db, args.root, args.manifest, args.sha256, args.reason)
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
