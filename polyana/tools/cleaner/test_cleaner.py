import sys, tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import cleaner as c

with tempfile.TemporaryDirectory() as tmp:
    c.HOME = Path(tmp).resolve()
    root = c.HOME / "test"
    root.mkdir()
    c.ROOTS = [root]
    db = c.connect()
    batch = root / "batch"
    batch.mkdir()
    early = batch / "render.png"
    edited = batch / "changed.log"
    keep = root / "cancel.csv"
    for p in (early, edited, keep):
        p.write_bytes(b"test")
    with patch.object(c.time, "time", return_value=1000000):
        c.mark(db, [batch], "test")
        c.cancel(db, c.mark(db, [keep], "cancel"))
    new = batch / "new.png"
    new.touch()
    edited.write_bytes(b"next")
    with patch.object(c.time, "time", return_value=1259199):
        c.sweep(db)
        assert early.exists()
    with patch.object(c.time, "time", return_value=1259200):
        c.sweep(db)
        c.sweep(db)
    assert not early.exists() and all(p.exists() for p in (new, keep, edited))
    for p in (root, c.HOME, root / "file.umap"):
        try:
            c.mark(db, [p], "deny")
        except (ValueError, FileNotFoundError):
            pass
        else:
            raise AssertionError(p)
    c.report(db)
    assert (c.HOME / "journal.jsonl").read_text(encoding="utf-8").count(
        '"deleted"'
    ) == 1
    db.close()
    print("OK")

with tempfile.TemporaryDirectory() as tmp:
    c.HOME = Path(tmp).resolve()
    work = c.HOME / "work"
    c.ROOTS = [work]
    c.RUNS = c.HOME / "Bench59/runs"
    profile = work / "profile"
    c.PROFILES = (profile,)
    c.BROWSER_TEMP = work / 'browser-temp'
    run = c.RUNS / "example"
    db = c.connect()
    good = [
        c.BROWSER_TEMP / "job/profile/Default/declarative_performance_observer.db",
        run / "run.utrace", run / "pilot/frame.png",
        profile / "Default/declarative_performance_observer.db",
        profile / "GPUPersistentCache/DawnGraphiteCache/id/cache.db",
    ]
    bad = [
        run / "source.py", run / "scene.umap", run / "private.db",
        run.parent.parent / "other/log.csv",
        profile / "Default/other.db", profile / "Default/cache.db",
        work / "other/Default/declarative_performance_observer.db",
        profile / "Default/other.sqlite", profile / "Default/key.pem",
    ]
    for p in good + bad:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    for p in bad + [run, c.RUNS, profile]:
        try:
            c.mark(db, [good[0], p], "deny")
        except ValueError:
            pass
        else:
            raise AssertionError(p)
    assert db.execute("SELECT COUNT(*) FROM files").fetchone()[0] == 0
    c.mark(db, good, "allowed")
    assert db.execute("SELECT COUNT(*) FROM files").fetchone()[0] == len(good)
    db.close()
    print("Boundaries OK")


with tempfile.TemporaryDirectory() as tmp:
    c.HOME = Path(tmp).resolve()
    c.DOLYA_QA = qa = c.HOME / "Dolya/qa"
    run = qa / "Cavern01"
    good = [run / "ratio43/shot.png", run / "release.log",
            run / "pre-overlay-fix.exe", qa / "Lab01/data.csv"]
    bad = [qa / "root.png", qa.parent / "release/shot.png",
           qa / "release/log.csv", run / "source/a.png", run / "code.gd",
           run / "other.exe", run / "test.db", run / "release/file.png"]
    for p in good + bad:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    link = run / "alias.png"
    link.hardlink_to(bad[0])
    fake = run / "folder.png"
    fake.mkdir()
    db = c.connect()
    for p in bad + [qa, run, run / "ratio43", fake, link]:
        try:
            c.mark(db, [good[0], p], "deny")
        except ValueError:
            pass
        else:
            raise AssertionError(p)
    assert db.execute("SELECT COUNT(*) FROM files").fetchone()[0] == 0
    c.mark(db, good, "allow")
    assert db.execute("SELECT COUNT(*) FROM files").fetchone()[0] == len(good)
    db.close()
    print("Dolya QA OK")


with tempfile.TemporaryDirectory() as tmp:
    c.DOLYA_QA = Path(tmp).resolve()
    route = c.DOLYA_QA / "Route01"
    runner = route / "runner"
    repeat = route / "run-0f18b773c60a47acb3cb7e483467218b"
    for parent in (runner, repeat):
        parent.mkdir(parents=True)
        for name in "cases clearance finish oracle probe smoke solver test".split():
            path = parent / (name + ".mjs")
            path.touch()
            c.stamp(path)
        (parent / "blocked.bin").touch()
        c.stamp(parent / "blocked.bin")
    (repeat / "results.json").touch()
    c.stamp(repeat / "results.json")
    assert len(c.ROUTE_COPIES) == 19
    for path in (runner / "results.json", route / "result/repeat.json",
                 repeat / "extra.mjs", runner / "nested/test.mjs",
                 route / "run-other/test.mjs", runner / "other.bin"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        try:
            c.stamp(path)
        except ValueError:
            continue
        raise AssertionError(path)
    print("Route01 OK")
