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
    var ok=panel.actors.size()==6 and panel.timer>0.
    press(KEY_SPACE)
    var t=panel.timer
    for i in 6:await process_frame
    ok=ok and t==panel.timer
    for i in 7:
        press(KEY_1+i)
        panel.apply(1.)
        ok=ok and panel.mode==i
        var f=panel.actors[0].local_sec
        press(KEY_RIGHT)
        ok=ok and absf(panel.actors[0].local_sec-f-1./60.)<.0001
        press(KEY_LEFT)
        ok=ok and absf(panel.timer-1.)<.0001
    press(KEY_TAB)
    ok=ok and not panel.auto_next
    var light=panel.warm
    press(KEY_F)
    ok=ok and light!=panel.warm
    press(KEY_R)
    ok=ok and panel.timer==0.
    panel.free()
    print("RESULT ","PASS" if ok else "FAIL"," main ui")
    quit(0 if ok else 1)
