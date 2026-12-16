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
