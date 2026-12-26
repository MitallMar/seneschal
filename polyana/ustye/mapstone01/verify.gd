extends Node
var failures:=0
func note(txt:String):
    print(txt)

func valid(ok:bool,what:String):
    if not ok:
        failures+=1
        note("FAIL "+what)

var world
var output:String
var images:=0

func run(w,args):
    world=w
    output=args[0]
    note("Godot "+Engine.get_version_info().string+" display="+DisplayServer.get_name()+" editor="+str(OS.has_feature("editor"))+" audio="+AudioServer.get_driver_name())
    valid(AudioServer.get_driver_name()=="Dummy","unexpected audio")
    if args[1]=="capture":
        await frames(10)
        await controls()
        w.set_path(0)
        preload("res://audit.gd").new().run(w,self)
    if args[1]=="perf":await measure()
    if args[1]=="audit":
        preload("res://audit.gd").new().run(w,self)
    if args[1]=="preview":
        for i in [1,2,3,4,5]:
            w.view(i)
            for k in 6:await get_tree().process_frame
            await RenderingServer.frame_post_draw
            get_viewport().get_texture().get_image().save_png(args[0].path_join("scene%d.png"%i))
        w.set_mode(1)
        for k in 5:await get_tree().process_frame
        await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_png(args[0].path_join("plan.png"))
    print("FINISH failures=",failures)
    get_tree().quit(0 if failures==0 else 1)

func frames(count:int):
    for i in count:
        await RenderingServer.frame_post_draw

func snap(name:String):
    await frames(6)
    var image:=get_viewport().get_texture().get_image()
    valid(image.get_size()==Vector2i(1920,1080),"frame size: "+str(image.get_size()))
    valid(image.save_png(output.path_join(name+".png"))==OK,"save "+name)
    images+=1
    note("CAP "+name)

func press(key:int):
    for down in [true,false]:
        var event:=InputEventKey.new()
        event.physical_keycode=key
        event.pressed=down
        get_viewport().push_input(event,true)
        await frames(1)

func mouse(btn:int,down:bool,at:Vector2):
    var event:=InputEventMouseButton.new()
    event.button_index=btn
    event.pressed=down
    event.position=at
    get_viewport().push_input(event,true)
    await frames(1)

func click(i:int):
    var at:Vector2=world.hud.hits[i].get_center()
    await mouse(MOUSE_BUTTON_LEFT,true,at)
    await mouse(MOUSE_BUTTON_LEFT,false,at)

func drag(a:Vector2,b:Vector2,btn:int):
    await mouse(btn,true,a)
    var e:=InputEventMouseMotion.new()
    e.position=b
    e.relative=b-a
    e.button_mask=MOUSE_BUTTON_MASK_LEFT if btn==MOUSE_BUTTON_LEFT else MOUSE_BUTTON_MASK_RIGHT
    get_viewport().push_input(e,true)
    await frames(1)
    await mouse(btn,false,b)

func controls():
    world.anim=false
    world.liquid.set_shader_parameter("clock",1.)
    valid(world.mode==0 and world.preset==1 and not world.cargo_seen,"initial setup")
    await snap("01-inlet")
    await press(KEY_H)
    await snap("inlet-clean")
    await press(KEY_H)
    await press(KEY_L)
    valid(world.scatter.simplified,"lighter rocks")
    await snap("16-light")
    await press(KEY_L)
    await click(0)
    valid(world.mode==1,"Tab click")
    await snap("02-grid")
    await press(KEY_H)
    await snap("grid-clean")
    await press(KEY_H)
    await press(KEY_TAB)
    valid(world.mode==0,"Tab keyboard")
    await press(KEY_B)
    valid(world.mode==2 and not world.scatter.visible,"base")
    await snap("03-base")
    await press(KEY_H)
    await snap("base-clean")
    await press(KEY_H)
    await press(KEY_B)
    await press(KEY_2)
    await click(2)
    valid(world.hud.guide and world.preset==2,"route button")
    await snap("04-path")
    await click(2)
    await press(KEY_5)
    await snap("05-whole")
    await press(KEY_TAB)
    await snap("06-plan")
    await press(KEY_TAB)
    await press(KEY_3)
    await snap("07-bank")
    await press(KEY_4)
    await snap("08-party")
    await press(KEY_L)
    await snap("17-light-party")
    await press(KEY_L)
    await press(KEY_F1)
    valid(world.hud.help,"help")
    await snap("09-help")
    await press(KEY_F1)
    await press(KEY_F)
    valid(not world.follow,"follow off")
    var at:Vector3=world.focus
    await drag(Vector2(722,402),Vector2(636,477),MOUSE_BUTTON_LEFT)
    valid(at.distance_to(world.focus)>.5,"pan")
    var zoom:float=world.span
    await mouse(MOUSE_BUTTON_WHEEL_UP,true,Vector2(700,300))
    await mouse(MOUSE_BUTTON_WHEEL_UP,false,Vector2(700,300))
    valid(world.span<zoom,"wheel in")
    await mouse(MOUSE_BUTTON_WHEEL_DOWN,true,Vector2(700,300))
    await mouse(MOUSE_BUTTON_WHEEL_DOWN,false,Vector2(700,300))
    valid(absf(world.span-zoom)<.001,"wheel out")
    await press(KEY_HOME)
    var from_angle:float=world.angle
    var pitch:float=world.tilt
    await drag(Vector2(840,390),Vector2(840,335),MOUSE_BUTTON_RIGHT)
    valid(world.tilt<pitch-10.,"pitch")
    var observer:Array=world.members.duplicate()
    for i in range(1,9):
        await drag(Vector2(800.,382.),Vector2(800.-45./.35,382.),MOUSE_BUTTON_RIGHT)
        valid(absf(angle_difference(deg_to_rad(from_angle+45.*i),deg_to_rad(world.angle)))<.001,"orbit "+str(i))
        valid(world.members==observer and not world.cargo_seen and not world.cargo.visible,"visibility leak")
        if i%2==0:await snap("orbit-%03d"%(45*i))
        if i==3:
            await snap("10-cut")
            await press(KEY_C)
            valid(not world.cut and not world.cargo.visible,"cut off")
            await snap("11-solid")
            await press(KEY_C)
    await press(KEY_HOME)
    await click(1)
    await frames(20)
    valid(world.walking and world.cursor>0.,"play button")
    await press(KEY_SPACE)
    var stop:float=world.cursor
    await frames(6)
    valid(not world.walking and world.cursor==stop,"pause")
    await press(KEY_4)
    world.span=14.
    world.tilt=46.
    world.cursor=world.path_max*.55
    world.update_team()
    await snap("12-turn")
    world.cursor=world.path_max
    world.advance(.02)
    valid(world.cargo_seen and world.cargo.visible and world.sign_dir==-1,"arrival")
    await snap("13-return")
    await press(KEY_R)
    valid(world.path_id==1 and not world.cargo_seen and world.follow,"change walk")
    world.cursor=world.path_max*.41
    world.update_team()
    await snap("14-bank-walk")
    await press(KEY_HOME)
    await press(KEY_H)
    valid(not world.hud.visible,"hide")
    await press(KEY_4)
    await snap("15-clean")
    await press(KEY_1)
    await press(KEY_L)
    await snap("light-clean")
    await press(KEY_L)
    await press(KEY_H)
    valid(world.hud.visible,"show")
    note("INPUT captures %d two directions, zoom, drag, HUD clicks, discovery, pause and reset"%images)

func measure():
    Engine.max_fps=0
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    world.anim=false
    world.hud.visible=false
    world.view(1)
    world.set_path(0)
    await frames(30)
    var tex:=get_viewport().get_texture().get_image()
    note("PERF viewport %dx%d vsync %d"%[tex.get_width(),tex.get_height(),DisplayServer.window_get_vsync_mode()])
    valid(tex.get_width()==1920 and tex.get_height()==1080,"measured viewport")
    var file:=FileAccess.open(output.path_join("times.csv"),FileAccess.WRITE)
    file.store_line("series,pass_id,mode,frame,ms,draws,primitives")
    for series in ["fixed","orbit"]:
        var order:=[2,0,3,3,0,2]
        for j in order.size():
            var id:int=order[j]
            world.set_mode(0 if id==3 else id)
            world.scatter.lighter(id==3)
            world.view(1)
            var tick:=0
            var times:Array[float]=[]
            var draws:Array[int]=[]
            var prim:Array[int]=[]
            var accum:=0.
            for f in range(-120,360):
                if series=="orbit":
                    world.angle=f-32.
                    world.aim()
                world.liquid.set_shader_parameter("clock",float(f)*.02)
                await RenderingServer.frame_post_draw
                var now:=Time.get_ticks_usec()
                if f>=0:
                    var dt:float=(now-tick)*.001
                    var calls:=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
                    var faces:=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
                    draws.append(calls)
                    prim.append(faces)
                    times.append(dt)
                    accum+=dt
                    file.store_line("%s,%d,%d,%d,%.4f,%d,%d"%[series,j,id,f,dt,calls,faces])
                tick=now
            var actual:=get_viewport().get_texture().get_image().get_size()
            valid(actual==Vector2i(1920,1080),"changed viewport")
            times.sort()
            draws.sort()
            prim.sort()
            valid(draws[0]>0 and times[0]>0,"empty samples")
            note("PERF %s %d mode %d median %.3f mean %.3f p95 %.3f ms calls %d [%d..%d] primitives %d"%[series,j,id,times[180],accum/360.,times[341],draws[180],draws[0],draws[-1],prim[180]])
    file.close()
