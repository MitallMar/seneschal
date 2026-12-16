from remote import *

p, k = clients()
assert json.loads(py("editor()\ndirty()")) == []
assert pin(p, "editor.pie_status")["count"] == 0
assert pin(p, "editor.play")["pieActive"]
time.sleep(2)
pin(p, "editor.pie_status")
