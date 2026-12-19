extends SceneTree
# Staged camera and interaction checks. Independent from no-warp navigation tests.
var game
var j
var b
var g
var hud
var faults=0
var checks=0
var out=""
var dummy=false
func _initialize():
    dummy=DisplayServer.get_name()=="headless"
    out=OS.get_environment("DOLYA_ACTION_REVIEW")
    if not dummy and not out.is_empty():DirAccess.make_dir_recursive_absolute(out)
    call_deferred("_run")

func check(ok,msg):
    checks+=1
    if ok:return
    faults+=1
    print("FAIL ",msg)

func go(n=1,dt=1./30.):
    for k in n:
        game._process(dt)
        await process_frame

func shot(name):
    await process_frame
    await process_frame
    print("REVIEW ",name)
    if not dummy and not out.is_empty():
        await RenderingServer.frame_post_draw
        check(root.get_texture().get_image().save_png(out.path_join(name+".png"))==OK,"frame")
    for f in hud.faults:
        check(false,f)
    hud.faults.clear()

func move(q):
    game.center=q
    game.pan=Vector2.ZERO
    b.regroup()
    for i in 6:
        var off=Vector2((i%3-1)*1.6,(i/3)*2.1)
        b.heroes[i].pos=g.nearest(q+off,4.)
        if i==b.active or not b.heroes[i].pos.is_finite():b.heroes[i].pos=q
    j.sight()
    game.sync_camera(.02)
    game.render_field(.003)
    hud.queue_redraw()

func descent():
    game.down()
    j=game.j
    b=j.b
    b.foes.clear()
    await go(12)

func _run():
    game=load("res://main.tscn").instantiate()
    game.lab=true
    root.add_child(game)
    game.set_process(false)
    hud=game.hud
    g=game.g
    await process_frame
    for i in 3:
        hud.press("track_"+str(i))
        await shot("town"+str(i))
    hud.press("track_0")
    await descent()
    await shot("lift")
    var seam={}
    var mica={}
    var iron={}
    for f in j.nodes:
        if f.id=="seam":seam=f
        if f.id=="mirror":mica=f
        if f.id=="iron_a":iron=f
    game.yaw=-.48
    move(g.places.high)
    await go(18)
    await shot("meeting")
    game.command("f")
    check(j.met,"meeting")
    game.yaw=.35
    move(g.places.bridge)
    await go(15)
    await shot("bridge")
    move(g.places.bank)
    await go(15)
    await shot("lake")
    game.yaw=0.
    game.size_m=38.
    move(g.places.mouth)
    for k in 6:
        game.yaw=k*PI/3.
        await go(4)
        check(not seam.live and not seam.known and not game.props.mineral.seam[0].visible,"remote reveal")
    game.size_m=12.8
    game.yaw=-.15
    move(mica.at+mica.dir*1.1)
    await go(10)
    game.command("r")
    await go(6)
    check(j.prompt(mica)=="" and mica.known,"mica")
    await shot("mica")
    j.scan=0.
    game.select_member(3)
    move(seam.at+seam.dir*2.7)
    await go(15)
    await shot("trace")
    check(seam.live and not seam.known and not game.props.mineral.seam[1].visible,"trace")
    game.command("r")
    await go(6)
    await shot("inspect")
    check(seam.known and game.props.mineral.seam[1].visible,"close")
    game.command("f",seam.pos,seam)
    await go(18)
    check(b.worker==3 and b.active==0,"worker")
    game.command("g")
    await go(31)
    await shot("mine")
    game.size_m=19.8
    await go(76)
    await shot("ambush")
    check(b.foes.size()==6 and b.danger,"flanks")
    game.pause_toggle()
    var time=j.time
    var locked=b.heroes[4].cd.duplicate()
    var free=0 if locked[0]==0. else 1
    check(locked[free]==0.,"available action")
    game.command("order",j.hero().pos+Vector2.UP,{"target":-1,"ids":[0,1]})
    game.command("q")
    game.select_member(4)
    game.command("q" if free==0 else "e",j.hero().pos+Vector2(1,1))
    await go(6)
    check(time==j.time and b.heroes[4].cd==locked,"wait")
    await shot("orders")
    game.pause_toggle()
    await go(5)
    check(b.heroes[4].cd[free]>0 and b.heroes[0].cd[0]>0,"queued")
    await shot("spell")
    b.foes.clear()
    await go(280,.05)
    check(j.bag.get("rare")==2,"harvest")
    for k in ["iron","chip","core","tusk"]:j.collect(k,1)
    hud.open("bag")
    await shot("bag")
    hud.open("map")
    await shot("map")
    hud.open("")
    game.back(false)
    await shot("weigh")
    hud.press("sell")
    await shot("pay")
    hud.press("site_home")
    hud.press("home")
    await shot("pier")
    hud.press("site_inn")
    await shot("inn")
    hud.press("rest")
    hud.press("site_hire")
    await shot("hire")
    hud.press("site_lift")
    hud.press("track_1")
    await descent()
    move(g.places.pit+Vector2(0,2.7))
    await go(25)
    await shot("injured")
    game.command("f")
    check(j.errands.helped,"aid")
    await go(31)
    await shot("survivor")
    move(g.places.mouth)
    j.errands.follower.pos=g.places.mouth
    game.back(false)
    await shot("reward")
    hud.press("site_lift")
    hud.press("track_2")
    await descent()
    move(g.places.first+Vector2(1.7,1.9))
    j.collect("iron",2)
    await go(16)
    await shot("post")
    game.command("f")
    check(j.errands.delivered,"delivery")
    await go(6)
    for h in b.heroes:h.hp=0.
    await go(3)
    await shot("defeat")
    hud.press("leave_yes")
    check(not game.c.state.forged,"no reward on defeat")
    await shot("recovery")
    hud.press("work")
    hud.press("reset")
    await shot("reset")
    hud.press("reset_yes")
    check(game.c.state.sorties==0,"reset")
    print("REVIEW checks ",checks," failures ",faults)
    game.queue_free()
    await process_frame
    quit(1 if faults else 0)
