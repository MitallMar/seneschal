"""После остановки всех серий. Включает проверку закрытия своего редактора."""

from drive import root, control, client, pin, read, init, json, time, src
from launch import manifest, dst

for tag in ("direct", "reverse", "grass"):
    assert not (root / tag / "error.txt").exists()
    assert len(json.loads(read(tag + "/rows.json"))) == (
        3520 if tag == "grass" else 4840
    )
    before, post, *_ = json.loads(read(tag + "/restore.json"))
    assert before == post
assert json.loads(control.run(init)) == before
assert pin(client(), "pie_status")["count"] == 0
try:
    control.run(init + "\nassert not dirty()\nu.SystemLibrary.quit_editor()")
except Exception as error:
    print("quit", str(error)[:200])
for _ in range(120):
    if (root / "exit.txt").exists():
        break
    time.sleep(1)
assert int(read("exit.txt")) == 0
assert "Log file closed" in read("forest.log")[-1000:]
expected = json.loads(read("original.json"))
assert manifest(src) == expected
print("sha256", len(expected))
local = manifest(dst)
changed = [p for p in expected if local.get(p) != expected[p]]
(root / "checked.json").write_text(
    json.dumps(dict(files=len(expected), source_equal=True, copy_changed=changed))
)
print("copy", changed[:10])
assert not [p for p in changed if not p.endswith(".pyc")]
