extends SceneTree
func _initialize():call_deferred("test")
func press(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    root.push_input(e,true)
    e=e.duplicate();e.pressed=false;root.push_input(e,true)
func test():
    var panel=load("res://lab.tscn").instantiate()
    root.add_child(panel)
    for i in 12:await process_frame
    var ok=panel.units.size()==6 and panel.active==[0,1,2,3] and panel.timer>0.
    press(KEY_SPACE)
    var t=panel.timer
    for i in 6:await process_frame
    ok=ok and t==panel.timer
    press(KEY_9)
    ok=ok and panel.active==[0,3,4,5]
    for i in 6:
        press(KEY_1+i)
        ok=ok and panel.active==[i] and panel.panes[i].visible
    press(KEY_0)
    for i in 7:
        press(KEY_E)
        panel.apply(panel.total*.37)
        ok=ok and panel.scene_id==(i+1)%7
    press(KEY_9)
    for i in 25:
        press(KEY_PAGEDOWN)
        panel.apply(panel.total*.42)
        ok=ok and panel.clip_idx==i
    for i in 10:
        press(KEY_TAB)
        ok=ok and panel.active.size()==2
    press(KEY_0)
    press(KEY_N)
    var order=panel.active.duplicate()
    press(KEY_N)
    ok=ok and order==panel.active and not panel.blind
    press(KEY_F)
    ok=ok and panel.warm
    press(KEY_X)
    ok=ok and panel.sites[0].cam.size==16.
    press(KEY_C)
    ok=ok and panel.sites[0].cam.size==32.
    press(KEY_Z)
    press(KEY_H)
    ok=ok and not panel.ui.visible
    panel.free()
    print("RESULT ","PASS" if ok else "FAIL"," main ui")
    quit(0 if ok else 1)
