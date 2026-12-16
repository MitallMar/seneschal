from remote import *

p, k = clients()
assert pin(p, "editor.pie_status")["count"] == 1
assert not pin(p, "editor.stop")["pieActive"]
time.sleep(1)
assert pin(p, "editor.pie_status")["count"] == 0
print(py("editor()\ndirty()"))
