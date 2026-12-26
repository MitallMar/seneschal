extends SceneTree
const Actor=preload("res://hound.gd")
const Exchange=preload("res://exchange.gd")
var tests=0
var bad=[]
func _initialize():
    call_deferred("test")

func check(condition:bool,label:String):
    tests+=1
    if not condition:bad.append(label)

func test():
    var args=OS.get_cmdline_user_args()
    var field=preload("res://field.gd").new()
    root.add_child(field)
    var unit=Actor.new()
    field.add_child(unit)
    unit.setup(args[1],"",Actor.data())
    var trial=Exchange.new().build(field,unit)
    for hz in [24,60,144]:
        for op in ["strike","miss","interrupt","edge","edge2"]:
            trial.reset(true, .75 if op=="edge" else (-.75 if op=="edge2" else 0.))
            check(not trial.choose("strike"),op+" premature")
            var ticks=0
            var maxstep=0.
            while not trial.waiting and ticks<10*hz:
                var origin=unit.position
                trial.tick(1./hz)
                ticks+=1
                maxstep=maxf(maxstep,origin.distance_to(unit.position))
            check(maxstep<6./hz,op+" approach warp")
            check(trial.waiting and unit.position.length()<.001,op+" hold")
            var before=[unit.transform,unit.paw(0),unit.fang(),unit.player.current_animation_position,trial.clock]
            for i in 12:trial.tick(50.)
            check(before==[unit.transform,unit.paw(0),unit.fang(),unit.player.current_animation_position,trial.clock],op+" pause")
            check(trial.events.is_empty(),op+" false event during pause")
            check(trial.choose("strike" if op.begins_with("edge") else op),op+" choose")
            check(not trial.choose("strike"),op+" repeated decision")
            var impulse=unit.position
            for i in 3*hz:
                trial.tick(1./hz)
                if trial.at<trial.contact_time-.00001:check(trial.events.is_empty(),op+" early")
                maxstep=maxf(maxstep,impulse.distance_to(unit.position))
                impulse=unit.position
            var want="contact" if op=="strike" else ("cancel" if op=="interrupt" else "pass")
            check(trial.finished and trial.events==[want],op+" event")
            if op!="interrupt":
                check(trial.line_error<.0005,op+" tip marker")
                check(absf(trial.actual_gap)<.001 if op=="strike" else not is_finite(trial.actual_gap),op+" shield")
            var limit=Actor.travel(unit.clips[trial.branch].root,unit.clips[trial.branch].duration)
            check(unit.transform.is_equal_approx(limit),op+" double displacement")
            check(maxstep<7.0/hz,op+" overshoot")
            if hz==60:print("VERIFY ",op," ",trial.events," gap ",trial.actual_gap," step ",maxstep)
    var result={"checks":tests,"fail":bad,"shield_contact_sec":trial.contact_time,"target":[trial.site.x,trial.site.y,trial.site.z]}
    var fp=FileAccess.open(args[0]+"/branches.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify(result))
    fp.close()
    field.free()
    var ok=bad.is_empty()
    print("RESULT ","PASS" if ok else "FAIL"," branches ",tests," ",bad.slice(0,6))
    quit(0 if ok else 1)
