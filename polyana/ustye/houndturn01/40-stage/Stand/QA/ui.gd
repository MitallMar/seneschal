extends SceneTree
var app
var faults=[]
func _initialize():call_deferred("test")
func press(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    root.push_input(e,true)
    e=e.duplicate();e.pressed=false;root.push_input(e,true)
func test():
    app=load("res://lab.tscn").instantiate()
    root.add_child(app)
    for i in 12:await process_frame
    if app.timer<=0.:faults.append("no playback")
    var report={}
    for mode in 4:
        press(KEY_1+mode);press(KEY_SPACE)
        for hand in 2:
            if hand:press(KEY_R)
            for i in 2:
                var actor=app.actors[i]
                var n=roundi(app.routes[i].length*240)
                var angle=0.
                var before=Vector3.FORWARD
                var peak=0.
                var pause=false
                for j in n+1:
                    app.apply(j/240.)
                    var forward=-actor.basis.z
                    var delta=before.signed_angle_to(forward,Vector3.UP)
                    angle+=delta
                    peak=maxf(peak,absf(delta))
                    before=forward
                    if j==int(n/2.):
                        var held=actor.paw(1)
                        for tick in 3:await process_frame
                        pause=held==actor.paw(1)
                var expected=app.ANGLES[mode]*app.direction*(-1 if i and mode==0 else 1)
                if absf(rad_to_deg(angle)-expected)>.01 or rad_to_deg(peak)>6 or not pause:faults.append("turn "+actor.phase)
                report["%d_%d_%d"%[mode,hand,i]]=[expected,rad_to_deg(angle),rad_to_deg(peak),pause]
            if hand:press(KEY_R)
        if mode:
            press(KEY_TAB)
            if app.views[0].visible:faults.append("solo")
            press(KEY_TAB)
    press(KEY_5);press(KEY_SPACE)
    var t=app.data.contact;app.apply(t)
    var point=app.target.ball.position
    for i in 8:await process_frame
    if point!=app.target.ball.position or not app.target.halo.visible:faults.append("hit")
    press(KEY_LEFT)
    if absf(app.timer-(t-1./60.))>.00001:faults.append("time")
    press(KEY_RIGHT)
    if not point.is_equal_approx(app.target.ball.position):faults.append("absolute")
    for k in [KEY_X,KEY_V,KEY_F,KEY_G,KEY_H]:press(k)
    if app.view!=1 or app.speed!=.4 or not app.hot or app.labels or app.ui.visible:faults.append("controls")
    var fp=FileAccess.open(OS.get_cmdline_user_args()[0]+"/angles.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify(report,"  "));fp.close()
    app.free()
    print("RESULT ","PASS" if not faults else "FAIL"," angles=",report.size()," ",faults.slice(0,6))
    quit(0 if not faults else 1)
