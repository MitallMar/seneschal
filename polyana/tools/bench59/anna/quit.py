from remote import *

p, k = clients()
assert pin(p, "editor.pie_status")["count"] == 0
assert py("editor()\ndirty()") == "[]"
try:
    py("editor()\nassert not dirty()\nu.SystemLibrary.quit_editor()")
except RuntimeError as err:
    print(str(err)[:160])
for _ in range(90):
    if (r / "exit.txt").exists():
        break
    time.sleep(1)
assert (r / "exit.txt").read_text() == "0"
assert (
    "Log file closed"
    in (r / "ue.log").read_text(encoding="utf-8-sig", errors="replace")[-1200:]
)
from launch import snapshot

snapshot("verify")
