extends Node
## Opt-in window and release smoke. Screens and log only in this project's user folder.
var scene
var sim
var h
var failures=0
var checks=0
var dir=""

func wait(n=3):
    for k in n:await get_tree().process_frame

func expect(ok,label):
    checks+=1
    if not ok:
        print("WICK_FAIL ",label)
        failures+=1

func snap(key):
    await wait(3)
    await RenderingServer.frame_post_draw
    var image=get_viewport().get_texture().get_image()
    var error=image.save_png(dir+"/"+key+".png")
    expect(error==OK,key)
    print("WICK_FRAME ",key," ",image.get_size())

func run(root):
    scene=root
    sim=root.sim
    h=root.hud
    h.audit=true
    dir=ProjectSettings.globalize_path("user://proof")
    DirAccess.make_dir_recursive_absolute(dir)
    await wait(14)
    await snap("01-shore")
    await play_test()
    if "--brief" not in OS.get_cmdline_user_args():await edge_cases()
    for fault in h.faults:print("WICK_UI ",fault)
    expect(h.faults.is_empty(),"layout")
    print("WICK_WINDOW checks=",checks," failures=",failures)
    get_tree().quit(1 if failures>0 else 0)

func mouse_to(p):
    var m=InputEventMouseMotion.new()
    m.position=p
    get_viewport().push_input(m,true)
    await wait(2)

func click(p,index=MOUSE_BUTTON_LEFT):
    await mouse_to(p)
    for pressed in [true,false]:
        var e=InputEventMouseButton.new()
        e.position=p
        e.button_index=index
        e.pressed=pressed
        get_viewport().push_input(e,true)
    await wait(3)

func tap(key):
    var e=InputEventKey.new()
    e.physical_keycode=key
    e.pressed=true
    get_viewport().push_input(e,true)
    e=InputEventKey.new()
    e.physical_keycode=key
    e.pressed=false
    get_viewport().push_input(e,true)
    await wait(3)

func button(which,index=MOUSE_BUTTON_LEFT):
    await wait(2)
    for item in h.targets:
        if item.id==which:
            expect(item.enabled,"button disabled "+which)
            await click(item.area.get_center(),index)
            return
    expect(false,"button missing "+which)

func settle():
    for k in 600:
        if not scene.locked() or sim.prompt:return
        await wait(1)
    expect(false,"orders timeout")

func play_test():
    expect(sim.active==0 and sim.phase=="setup","start")
    await button("help")
    expect(scene.modal=="help","help")
    await snap("03-guide")
    await button("next_help")
    await snap("04-guide")
    await tap(KEY_ESCAPE)
    await button("layout")
    expect(sim.formation==1,"ambush")
    await button("wounded")
    expect(sim.fatigued and sim.units[4].hp<sim.units[4].max_hp,"wounded team")
    await button("wounded")
    await button("layout")
    expect(sim.formation==0,"formation")
    await button("other")
    expect(sim.seed_no==1,"next position")
    scene.reset(0,0,false)
    await wait(5)
    var old=sim.units[0].pos
    var dest=sim.map.at(2.4,2.1)
    await click(scene.screen(dest,0.))
    await settle()
    expect(sim.units[0].pos.distance_to(dest)<.06 and old!=dest,"setup move")
    await button("retry")
    await button("start")
    expect(sim.active==2 and sim.turn==1,"start fight")
    await mouse_to(scene.screen(sim.map.at(.2,8.),0.))
    await snap("02-round")
    await button("unit_2",MOUSE_BUTTON_RIGHT)
    expect(scene.modal=="unit","inspect")
    await snap("05-info")
    await button("close")
    await button("unit_0")
    expect(sim.active==0,"adjacent switch")
    await button("face")
    await click(scene.screen(sim.units[6].pos,.2))
    await settle()
    expect(sim.units[0].guard_dir.dot(sim.map.across)>.8,"facing")
    await button("all")
    await settle()
    expect(sim.units[0].rp==3 and sim.units[0].ap==0,"three reactions")
    await mouse_to(Vector2(1115,774))
    await snap("06-guard")
    await button("unit_2")
    await click(scene.screen(sim.map.at(.15,7.15),0.))
    await settle()
    var movement=sim.units[2].mp
    expect(movement>4. and movement<7.,"walk")
    await button("tech")
    await click(scene.screen(sim.units[10].pos,.76))
    await settle()
    expect(sim.units[2].ap==1 and sim.units[10].hp==sim.FOE_HP[4]-15,"knife")
    await button("ask")
    await button("delay")
    await mouse_to(Vector2(464,56))
    await snap("07-delay")
    await button("unit_6")
    expect(sim.order.find(2)==sim.order.find(6)+1,"order")
    await tap(KEY_SPACE)
    await run_until_input()
    if sim.prompt:
        await snap("08-block")
        await button("answer_save")
        await run_until_input()
    expect(sim.active==2 and sim.units[2].ap==1 and sim.units[2].mp==movement,"resume")
    await button("watch")
    await mouse_to(scene.screen(sim.units[7].pos))
    await snap("09-watch")
    await click(scene.screen(sim.units[7].pos))
    await settle()
    expect(sim.units[2].watch!=Vector2.ZERO,"prepared")
    await button("end")
    await run_until_input()
    expect(sim.active==1 and sim.units[9].wind,"bell marked")
    await mouse_to(scene.screen(sim.units[9].pos,.7))
    await snap("10-bell")
    await tap(KEY_J)
    await snap("11-log")
    await button("close")
    await button("ask")
    await button("ask")
    await tap(KEY_T)
    await tap(KEY_T)
    expect(sim.settings.speed==4,"speed")
    await tap(KEY_B)
    await auto_finish()
    await snap("12-end")
    expect(sim.finished in ["won","single"],"won")
    await button("retry")
    await wait(4)
    expect(sim.phase=="setup" and sim.mined==0 and sim.units[10].hp==sim.units[10].max_hp,"retry")
    await button("deep")
    expect(sim.veteran,"deep")
    await button("start")
    await button("borrow")
    await button("unit_11")
    expect(sim.saved_time and sim.order[0]==2 and sim.pending[-1]==2,"borrow")
    await button("withdraw_menu")
    await button("go")
    await auto_finish()
    expect(sim.tally.escaped>0 and sim.finished=="fled","withdrew")
    await snap("13-exit")
    await button("retry")
    expect(sim.phase=="setup" and not sim.retreating,"retry after retreat")

func run_until_input():
    for k in 900:
        await wait(1)
        if sim.phase=="over" or sim.prompt or scene.manual():return
    expect(false,"input timeout")

func auto_finish():
    for k in 3000:
        await wait(1)
        if sim.phase=="over":
            await wait(8)
            return
        if sim.prompt:await tap(KEY_SPACE)
        if scene.manual():await tap(KEY_B)
    expect(false,"fight timeout")

func edge_cases():
    # Keep the conditions of each prompt explicit so the windows are
    # verifiable even after changing the default tactics of the hounds.
    var a=sim.map
    scene.reset(0,0,false)
    sim.start()
    sim.settings.prompt=true
    var u=sim.units
    u[0].pos=a.at(2.5,4.)
    u[4].pos=a.at(3.9,5.)
    u[6].pos=a.at(5.2,5.)
    sim.defence({"id":6,"target":4})
    expect(sim.prompt.get("blocker",-1)==0,"prompt guard")
    await snap("08-block")
    await button("answer_save")
    await settle()
    expect(u[4].hp==u[4].max_hp and u[0].rp==0,"shield impact")
    sim.veteran=true
    sim.defence({"id":6,"target":4})
    expect(sim.prompt.get("savior",-1)==0,"prompt master")
    await snap("14-master")
    await button("answer_save")
    await settle()
    expect(u[4].hp==u[4].max_hp and sim.miracle,"master impact")
    scene.reset(0,0,false)
    sim.settings.prompt=false
    sim.start()
    await wait(6)
    await button("bot")
    await run_until_input()
    expect(sim.active==0 and sim.units[2].auto,"mixed control")
    await button("unit_2",MOUSE_BUTTON_RIGHT)
    await button("switch_ai")
    expect(not sim.units[2].auto,"return pilot")
    await tap(KEY_ESCAPE)
    expect(scene.freeze,"pause")
    await button("label")
    await button("pause")
    expect(scene.show_names and not scene.freeze,"resume")
    await tap(KEY_L)
    await tap(KEY_R)
    await tap(KEY_ENTER)
    await tap(KEY_SPACE)
    await wait(4)
    for k in 6:
        while sim.active>=6 and sim.phase=="fight":
            await run_until_input()
        if sim.active==3:break
        await tap(KEY_SPACE)
        await run_until_input()
    expect(sim.active==3 and sim.units[3].work,"mining turn")
    await snap("15-miner")
    await button("break")
    await settle()
    expect(not sim.units[3].work,"take bow")
    await button("attack")
    await click(scene.screen(sim.units[6].pos,1.))
    await settle()
    expect(sim.tally.arrows==11,"shoot")
    scene.reset(1,0,false,true)
    await wait(6)
    await button("start")
    await run_until_input()
    expect(sim.active==2,"ambush order")
    for k in 2200:
        if sim.phase=="over":break
        if sim.prompt:await tap(KEY_N)
        elif scene.manual():await tap(KEY_SPACE)
        else:await wait(2)
    expect(sim.phase=="over" and sim.finished=="lost","manual skip loses")
    await snap("16-defeat")
    await button("retry")
    await wait(4)
    expect(sim.phase=="setup" and sim.formation==1 and sim.fatigued,"same start after loss")
