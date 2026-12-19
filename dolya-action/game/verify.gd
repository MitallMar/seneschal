extends Node
## Opt-in verification for the Windows executable. Runs only with -- --verify-action.
## Synthetic viewport events, a fresh in-memory campaign and captured frames.
var game
var tree
var seen=0
var faults=0
var out=""
var dummy=false
var prefix=""

func frames(n=3):
    for i in n:await tree.process_frame

func check(ok,what):
    seen+=1
    if not ok:
        print("CHECK FAILED ",what)
        faults+=1

func snap(name):
    await frames(3)
    print("FRAME ",name," fps ",Engine.get_frames_per_second()," draw ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
    if dummy:return
    await RenderingServer.frame_post_draw
    check(game.get_viewport().get_texture().get_image().save_png(out+prefix+name+".png")==OK,"png")

func key(code,pressed):
    var e=InputEventKey.new()
    e.physical_keycode=code
    e.keycode=code
    e.pressed=pressed
    Input.parse_input_event(e)

func tap(code):
    key(code,true)
    key(code,false)
    await frames()

func cursor(pixel):
    var e=InputEventMouseMotion.new()
    e.position=game.get_viewport().get_final_transform()*pixel
    e.global_position=e.position
    Input.parse_input_event(e)

func mouse(pixel,pressed=true,button=MOUSE_BUTTON_LEFT):
    cursor(pixel)
    var e=InputEventMouseButton.new()
    e.button_index=button
    e.position=game.get_viewport().get_final_transform()*pixel
    e.global_position=e.position
    e.pressed=pressed
    Input.parse_input_event(e)

func click(name):
    for hit in game.hud.targets:
        if hit.id==name:
            var point=hit.area.get_center()
            mouse(point)
            mouse(point,false)
            await frames(3)
            cursor(Vector2(24,350))
            await frames(2)
            return
    check(false,"target "+name)

func finish():
    for item in game.hud.faults:
        print("UI ",item)
        faults+=1
    print("ACTION checks ",seen," failures ",faults," draws ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
    tree.quit(1 if faults else 0)

func run(controller):
    tree=get_tree()
    game=controller
    dummy=DisplayServer.get_name()=="headless"
    var args=OS.get_cmdline_user_args()
    out="user://review/"
    if OS.has_environment("DOLYA_ACTION_REVIEW"):out=OS.get_environment("DOLYA_ACTION_REVIEW")+"/"
    DirAccess.make_dir_recursive_absolute(out)
    await frames(10)
    await snap("01-town")
    check(game.load_ok and game.town and not game.c.disk,"town")
    await click("site_home")
    check(game.hud.shop=="home","town click")
    await snap("02-home")
    await click("site_hire")
    await click("hire")
    check(game.c.state.fund==8 and game.c.state.hired,"porter")
    await click("site_smith")
    await click("site_inn")
    await click("site_lift")
    await click("go")
    await frames(18)
    check(not game.town,"launch")
    if game.town:
        finish()
        return
    var j=game.j
    var b=j.b
    var start=j.hero().pos
    await snap("03-start")
    await tap(KEY_F1)
    await snap("04-help")
    await tap(KEY_ESCAPE)
    await tap(KEY_C)
    await snap("05-hero")
    for code in [KEY_2,KEY_3,KEY_4,KEY_5,KEY_6]:await tap(code)
    await tap(KEY_I)
    await snap("06-bag")
    await tap(KEY_M)
    await snap("07-map")
    await tap(KEY_ESCAPE)
    await tap(KEY_4)
    check(b.active==3,"switch by number")
    await click("face4")
    check(b.active==4,"portrait")
    await tap(KEY_SPACE)
    var t=j.time
    await tap(KEY_Q)
    await tap(KEY_1)
    await frames(5)
    check(j.time==t and b.heroes[4].cd[0]==0.,"pause")
    await snap("08-pause")
    await tap(KEY_SPACE)
    check(b.heroes[4].cd[0]>0.,"mage cast after switch")
    key(KEY_W,true)
    await frames(26)
    key(KEY_W,false)
    check(start.y-j.hero().pos.y>2.,"forward")
    await tap(KEY_SHIFT)
    check(j.hero().cd[2]>0.,"dodge")
    await tap(KEY_HOME)
    mouse(Vector2(690,280),true,MOUSE_BUTTON_WHEEL_DOWN)
    await frames(2)
    check(game.size_m>16.,"zoom")
    await tap(KEY_HOME)
    await tap(KEY_4)
    await tap(KEY_R)
    check(j.scan>0,"analysis")
    await tap(KEY_1)
    if args.has("--brief"):
        finish()
        return
    var fighting=false
    var score=0
    var started=false
    for i in 1200:
        var target=game.g.places.fork
        var distance=999.
        var victim=-1
        for f in j.seen_actors:
            if f.id<6 or f.hp<=0:continue
            if f.pos.distance_to(j.hero().pos)<distance:
                target=f.pos
                distance=f.pos.distance_to(j.hero().pos)
                victim=f.id
        if not started and victim>=6 and distance<10.:
            started=true
            await snap("09-danger")
        var aim=game.screen(target,.7)
        var vec=target-j.hero().pos
        var advance=distance>1.8
        if j.kills>=3 and not b.danger:break
        for d in [KEY_W,KEY_S,KEY_A,KEY_D]:
            var amount=[-vec.y,vec.y,-vec.x,vec.x][[KEY_W,KEY_S,KEY_A,KEY_D].find(d)]
            var need=amount>.75 and advance
            if game.keys.has(d)!=need:key(d,need)
        if victim>=6 and distance<3.:
            score+=1
            if not fighting:mouse(aim)
            else:cursor(aim)
            fighting=true
            if j.hero().cd[0]<=0.:key(KEY_Q,true);key(KEY_Q,false)
            if j.hero().cd[1]<=0.:key(KEY_E,true);key(KEY_E,false)
            if score==9:await snap("10-fight")
        elif fighting:
            mouse(aim,false)
            fighting=false
        await frames(1)
    for d in [KEY_W,KEY_A,KEY_S,KEY_D]:key(d,false)
    mouse(Vector2(800,450),false)
    await frames()
    print("BATTLE ",j.time,"s  ",j.kills," kills  pos ",j.hero().pos," hits ",score)
    check(started and j.kills>=3,"battle")
    await snap("11-after")
    await tap(KEY_M)
    await snap("12-chart")
    await click("zoom")
    await click("records")
    await snap("12-detail")
    mouse(game.hud.plot(j.hero().pos))
    mouse(game.hud.plot(j.hero().pos),false)
    await frames()
    check(j.flag.is_finite(),"known point pin")
    await tap(KEY_ESCAPE)
    await tap(KEY_V)
    check(not j.flag.is_finite(),"clear pin")
    if not j.drops.is_empty():
        var p=game.screen(j.drops[0].pos,.32)
        mouse(p,true,MOUSE_BUTTON_RIGHT)
        mouse(p,false,MOUSE_BUTTON_RIGHT)
        await frames(110)
    check(not j.bag.is_empty(),"trophy")
    await tap(KEY_H)
    check(j.following,"automatic retreat")
    key(KEY_B,true)
    for i in 800:
        if not j.following:break
        await frames(1)
    key(KEY_B,false)
    await frames(42)
    check(j.hero().pos.distance_to(start)<4.8,"follow back")
    await tap(KEY_F)
    await frames(15)
    check(game.town,"home")
    if game.town:
        await snap("13-weights")
        await click("sell")
        await snap("14-receipt")
        check(game.c.state.cargo.is_empty(),"sale")
        await click("site_inn")
        await click("rest")
        await tap(KEY_ENTER)
        check(game.field_count==2 and game.j!=j,"second visit")
        await frames(13)
        await snap("15-return")
    finish()
