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


def denied(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Unexpected approval")


for mode in ("cancel", "digest", "queue", "after_commit", "normal"):
    with tempfile.TemporaryDirectory() as tmp:
        c.HOME = c.CLOSE = Path(tmp).resolve()
        c.ROOTS = [c.CLOSE]
        root = c.CLOSE / "reserve"
        root.mkdir()
        c.MANIFEST = c.CLOSE / "owner-approved.json"
        c.FORMATS = dict.fromkeys(c.FORMATS, 1)
        paths = [root / ("file" + ext) for ext in c.FORMATS]
        files = {}
        for p in paths:
            p.write_bytes(b"test")
            denied(c.stamp, p)
            st = p.stat()
            files[p.name] = [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns,
                             st.st_ctime_ns, c.hashlib.sha256(b"test").hexdigest()]
        raw = c.json.dumps(dict(root=str(root), files=files)).encode()
        c.APPROVAL = c.hashlib.sha256(raw).hexdigest()
        db = c.connect()
        args = (db, [c.MANIFEST], "test")
        c.MANIFEST.write_bytes(raw + b" ")
        denied(c.mark_humanoit, *args)
        c.MANIFEST.write_bytes(raw)
        extra = root / "new.uasset"
        extra.touch()
        denied(c.stamp, extra, c.approved_files())
        denied(c.mark_humanoit, db, paths, "test")
        with patch.object(c.time, "time", return_value=1000000):
            key = c.mark_humanoit(*args)
        with patch.object(c.time, "time", return_value=1259199):
            c.sweep(db)
        assert all(p.exists() for p in paths)
        if mode == "cancel":
            c.cancel(db, key)
            denied(c.mark_humanoit, *args)
        elif mode == "digest":
            c.MANIFEST.write_bytes(raw + b" ")
        elif mode == "queue":
            db.execute("UPDATE files SET path=? WHERE path=?", (str(extra), str(paths[0])))
        elif mode == "normal":
            paths[0].write_bytes(b"new!")
            denied(c.mark_humanoit, *args)
        original = c.event
        def hook(db, row, status, *rest):
            original(db, row, status, *rest)
            if mode == "after_commit" and status == "deleting":
                Path(row["path"]).write_bytes(b"swap")
        with patch.object(c, "event", hook), patch.object(c.time, "time", return_value=1259200):
            c.sweep(db)
        assert extra.exists() and paths[0].exists()
        assert sum(p.exists() for p in paths) == (1 if mode in ("queue", "normal") else 4)
        db.close()
print("One-shot OK")


with tempfile.TemporaryDirectory() as tmp:
    c.HOME = Path(tmp).resolve()
    c.DOLYA = root = c.HOME / "Dolya"
    c.DOLYA_QA = root / "qa"
    c.ROOTS = []
    db = c.connect()
    manifest = root / "review.csv"
    targets = ["trials/frame.jpg", "check01/test.bin", "source/__pycache__/x.abc.pyc",
               "draft/test.png", "draft/edit.png"]
    originals = ["film.mp4", "keep.bin", "source/x.py", "image.png", "image.png"]
    kinds = ["film", "duplicate", "cache", "draft", "draft"]
    for name in targets + originals:
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"test")

    def submit(names, scope=root):
        raw = ("path,bytes,type,retained\n" + "".join(
            f"{a},4,{b},{d}\n" for a,b,d in zip(names, kinds, originals))).encode()
        manifest.write_bytes(raw)
        digest = c.hashlib.sha256(raw).hexdigest()
        return c.project_csv(db, scope, manifest, digest, "test")

    denied(c.mark, db, [root / targets[0]], "deny")
    denied(submit, targets, c.HOME)
    for name in ("qa/trials/a.jpg", "trials/release/a.jpg", "trials/a.gd",
                 "trials/backup/a.jpg", "assets/trials/a.jpg", "final/a.jpg",
                 "trials/a.blend", "trials/a.db", "trials/a.uasset", "other/a.jpg"):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"test")
        denied(submit, [name])
    denied(submit, ["../frame.jpg"])
    denied(submit, [targets[0], targets[0]])
    denied(c.project_csv, db, root, manifest, "0"*64, "test")
    alias = root / "trials/link.jpg"
    alias.hardlink_to(root / "image.png")
    denied(submit, ["trials/link.jpg"])
    alias.unlink()
    (root / "keep.bin").write_bytes(b"nope")
    denied(submit, targets)
    assert db.execute("SELECT COUNT(*) FROM files").fetchone()[0] == 0
    (root / "keep.bin").write_bytes(b"test")
    c.cancel(db, submit(targets))
    with patch.object(c.time, "time", return_value=1000000):
        group = submit(targets)
    with patch.object(c.time, "time", return_value=1259199):
        c.sweep(db)
    assert all((root / p).exists() for p in targets)
    (root / "keep.bin").write_bytes(b"edit")
    (root / targets[-1]).write_bytes(b"edit")
    with patch.object(c.time, "time", return_value=1259200):
        c.sweep(db)
    assert [i for i,p in enumerate(targets) if (root / p).exists()] == [1,4]
    assert all((root / p).exists() for p in originals)
    db.close()
    print("Dolya CSV OK")


def test_frozen_review(mode, home):
    import csv
    c.HOME = c.AUDIT_BASE = home
    c.AUDIT_DIR = home / "audit"
    c.AUDIT_DIR.mkdir()
    c.DOLYA = home / "Dolya"
    c.DOLYA_QA = c.DOLYA / "qa"
    c.ROOTS = [home / "_work"]
    pairs = [("Ustye/a.gd", "_work/a.gd", "exception"),
             ("_work/b.csv", "_work/b2.csv", "mark"),
             ("Dolya/check01/a.bin", "Dolya/keep.bin", "csv")]
    proof = {"targets": {}, "retained": {}}
    csv_path = c.AUDIT_DIR / "review.csv"
    proof_path = c.AUDIT_DIR / "proof.json"
    with csv_path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("path bytes type retained sha256 keep_sha256 route".split())
        for name, keep, route in pairs:
            for label, rel in (("targets", name), ("retained", keep)):
                p = home / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"abcd")
                proof[label][rel] = c.json.loads(c.checked_stamp(p))
            sha = proof["targets"][name][-1]
            writer.writerow([name, 4, "duplicate", keep, sha, sha, route])
    proof["sha256"] = c.AUDIT_CSV = c.hashlib.sha256(csv_path.read_bytes()).hexdigest()
    proof_path.write_text(c.json.dumps(proof))
    c.AUDIT_PROOF = c.hashlib.sha256(proof_path.read_bytes()).hexdigest()
    c.AUDIT_TOTAL = (3, 12, 3)
    c.AUDIT_ROUTES = {pair[2]: 1 for pair in pairs}
    target, original = [home / name for name in pairs[0][:2]]
    extra = target.with_name("new.gd")
    extra.touch()
    db = c.connect()
    try:
        denied(c.mark, db, [target], "normal")
        denied(c.mark, db, [extra], "normal")
        if mode == "conflict":
            c.mark(db, [original], "other")
            denied(c.mark_audit, db, "blocked")
            assert not db.execute("SELECT * FROM approvals").fetchone()
            return
        if mode == "before":
            target.write_bytes(b"swap")
            denied(c.mark_audit, db, "changed")
            assert not db.execute("SELECT * FROM files").fetchone()
            return
        with patch.object(c.time, "time", return_value=1000000):
            key = c.mark_audit(db, "test")
        denied(c.mark, db, [original], "retained")
        with patch.object(c.time, "time", return_value=1259199):
            c.sweep(db)
        assert all((home / n).exists() for n, _, _ in pairs)
        if mode == "cancel":
            c.cancel(db, key)
            denied(c.mark_audit, db, "replay")
        if mode == "csv":
            csv_path.write_bytes(b"bad")
        if mode == "proof":
            proof_path.write_bytes(b"bad")
        if mode == "retained":
            original.write_bytes(b"swap")
        if mode == "target":
            target.write_bytes(b"swap")
        if mode == "queue":
            db.execute("UPDATE files SET path=? WHERE path=?", (str(extra), str(target)))
        original_event = c.event

        def replace_at_commit(db, row, status, *rest):
            original_event(db, row, status, *rest)
            if mode == "race" and row["path"] == str(target) and status == "deleting":
                original.write_bytes(b"swap")

        with patch.object(c.time, "time", return_value=1259200), patch.object(
            c, "event", replace_at_commit
        ):
            c.sweep(db)
        assert extra.exists() and all((home / k).exists() for _, k, _ in pairs)
        assert target.exists() == (mode != "normal")
        assert sum((home / n).exists() for n, _, _ in pairs) == (
            3 if mode in ("csv", "proof", "cancel") else int(mode != "normal")
        )
    finally:
        db.close()


for mode in ("normal", "before", "conflict", "cancel", "target", "retained",
             "race", "queue", "proof", "csv"):
    with tempfile.TemporaryDirectory() as tmp:
        test_frozen_review(mode, Path(tmp).resolve())
print("Frozen review OK")
