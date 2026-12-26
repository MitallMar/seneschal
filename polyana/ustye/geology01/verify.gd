extends Node
var world
var out:String
var log_file:FileAccess
var failures:=0
var images:=0

func note(txt:String):
    print(txt)
    log_file.store_line(txt)
    log_file.flush()

func valid(ok:bool,what:String):
    if not ok:
        failures+=1
        note("FAIL "+what)

func run(stage,args):
    world=stage
    out=args[0]
    var job:String=args[1]
    log_file=FileAccess.open(out.path_join(job+".txt"),FileAccess.WRITE)
    note("Godot "+Engine.get_version_info().string+" "+DisplayServer.get_name()+" editor="+str(OS.has_feature("editor")))
    world.paused_wave=true
    world.water_mat.set_shader_parameter("clock",1.)
    if job=="audit":
        audit()
    else:
        await RenderingServer.frame_post_draw
        await controls()
        if job in ["capture","preview"]:await gallery()
        elif job=="perf":await live()
    note("FINISH failures=%d images=%d"%[failures,images])
    get_tree().quit(0 if failures==0 else 1)

func audit():
    valid(world.rocks.size()==27 and world.falling.size()==36,"geology source")
    valid(world.spray.size()==1180 and world.gravel.instance_count==1180,"talus")
    var mesh:TriangleMesh=world.get_node("Basin").mesh.generate_triangle_mesh()
    var error:=0.
    var minimum:=1e6
    # An independent probe of the same low crossing, against the floor triangles.
    for i in range(121):
        var point:Vector3=world.ford_point(5.+i/12.)
        var ray:=mesh.intersect_segment(point+Vector3.UP*8.,point-Vector3.UP*8.)
        if ray.is_empty():valid(false,"missed shore");continue
        var actual:Vector3=ray.position
        if point.x<=11.7:
            minimum=minf(minimum,actual.y)
            error=maxf(error,absf(actual.y-point.y))
    note("Sill %.5f, ray min %.5f, terrain error %.6f m"%[world.sill,minimum,error])
    valid(absf(world.sill-minimum)<.002 and error<.002,"sill ray")
    var arch:TriangleMesh=world.deck.mesh.generate_triangle_mesh()
    var low_top:=100.
    # Sample inside the cap, not along its vertical closing plane.
    for i in 49:
        var t:float=(i/24.-1.)*(6.99/7.)
        var z:=.99*(1.-t*t)+.18*sin(5.*t)
        var a:=Vector3(t*7.,4.,z)
        var h:=arch.intersect_segment(a,a-Vector3.UP*10.)
        if h.is_empty():valid(false,"missing deck");continue
        var expected:=.24*(1.-t*t)+.026*cos(12*t)
        valid(absf(h.position.y-expected)<.024,"top profile %.3f"%t)
        low_top=minf(low_top,world.deck.position.y+h.position.y)
    note("Sculta centreline 49 sections, lowest top %.3f m"%low_top)
    valid(low_top>1.3,"deck under maximum water")
    var saved:Transform3D=world.layers[13][0].transform
    var fall:Transform3D=world.falling[14][0].transform
    var pile:Transform3D=world.red_blocks[5][0].transform
    var count:=0
    var last:=-1
    for i in range(51):
        world.set_value(1,i*.02)
        world.apply_values()
        var n:int=world.fallen_count()
        valid(n>=last and (i>0 or n==0) and n<=36,"monotone blocks")
        last=n
    valid(last==36,"all down")
    for level in [-1.95,-.94,-.92,1.3]:
        for slide in [0.,1.]:
            for dip in [-38.,0.,38.]:
                for turn in [-120.,100.]:
                    for width in [.86,2.95]:
                        var heap:=0. if width<1. else 2.65
                        world.values=[level,slide,dip,turn,width,heap]
                        world.apply_values()
                        valid(absf(world.water_mesh.position.y-level)<.0005,"water transform")
                        valid(world.fallen_count()==roundi(slide*36),"collapse count")
                        valid(world.dry_diff()>1.1 and world.soil.get_shader_parameter("heap")==heap,"dry ground")
                        valid((world.sill>level)==(level<-.93),"shore")
                        valid(absf(world.arch_mat.get_shader_parameter("breadth")*1.66012-width)<.0001,"bridge")
                        valid(absf(world.palette[2].get_shader_parameter("course")-deg_to_rad(turn))<.001,"direction")
                        valid(world.layers[13][0].transform.is_finite() and world.falling[14][0].transform.is_finite(),"finite")
                        count+=1
    world.command(44)
    valid(world.layers[13][0].transform.is_equal_approx(saved),"reset strata")
    valid(world.falling[14][0].transform.is_equal_approx(fall),"reset collapse")
    valid(world.red_blocks[5][0].transform.is_equal_approx(pile),"reset spoil")
    note("%d combinations, 51 collapse samples and reset"%count)

func click(p:Vector2,pressed:bool,which:=MOUSE_BUTTON_LEFT):
    var e:=InputEventMouseButton.new()
    e.position=p
    e.pressed=pressed
    e.button_index=which
    get_viewport().push_input(e,true)
    await get_tree().process_frame

func drag(a:Vector2,b:Vector2,which:=MOUSE_BUTTON_LEFT):
    await click(a,true,which)
    var e:=InputEventMouseMotion.new()
    e.position=b
    e.relative=b-a
    get_viewport().push_input(e,true)
    await get_tree().process_frame
    await click(b,false,which)
    await RenderingServer.frame_post_draw

func tap(index:int):
    await RenderingServer.frame_post_draw
    for r in world.panel.glyphs:
        if r[0]==index:
            var p:Vector2=r[1].get_center()
            await click(p,true)
            await click(p,false)
            return
    valid(false,"button "+str(index))

func press(code):
    for down in [true,false]:
        var e:=InputEventKey.new()
        e.keycode=code
        e.pressed=down
        get_viewport().push_input(e,true)
        await get_tree().process_frame

func controls():
    await tap(30)
    valid(world.values[0]<world.sill,"low")
    await tap(31)
    valid(world.values[0]>world.sill,"high")
    await tap(32)
    valid(world.fallen_count()==36,"collapse")
    await tap(44)
    for k in 6:
        var y:=172.+65.*k
        await drag(Vector2(1241,y),Vector2(1566,y))
        valid(is_equal_approx(world.values[k],world.SLIDERS[k][1]),"drag end "+str(k))
        await drag(Vector2(1566,y),Vector2(1230,y))
        valid(is_equal_approx(world.values[k],world.SLIDERS[k][0]),"drag start "+str(k))
    await tap(42)
    valid(not world.show_line,"ancient shore")
    var snapshot:Array=world.values.duplicate()
    await tap(40)
    await tap(32)
    await tap(42)
    await tap(14)
    var camera:Transform3D=world.cam.global_transform
    await press(KEY_TAB)
    valid(world.values==snapshot and not world.show_line and camera.is_equal_approx(world.cam.global_transform),"saved view")
    await tap(41)
    valid(world.values==world.INPUTS[2] and world.show_line,"second view")
    for j in 6:
        await tap(10+j)
        valid(world.view==j,"camera "+str(j))
    await tap(43)
    valid(world.panel.labels and world.view==0,"markers")
    await tap(45)
    valid(not world.panel.visible,"hide")
    await press(KEY_H)
    valid(world.panel.visible,"show")
    var a:Vector3=world.focus
    var yaw:float=world.yaw
    await drag(Vector2(540,422),Vector2(610,428))
    await drag(Vector2(615,418),Vector2(405,412),MOUSE_BUTTON_RIGHT)
    valid(world.focus.distance_to(a)>.1 and absf(yaw-world.yaw)>4.,"orbit/pan")
    var size:float=world.span
    await click(Vector2(500,400),true,MOUSE_BUTTON_WHEEL_UP)
    valid(world.span<size,"zoom")
    await press(KEY_R)
    valid(world.values==world.FACTORY and world.view==0 and world.show_line,"reset")
    world.panel.note_left=0.
    world.panel.hover=-1
    world.panel.queue_redraw()
    note("All six slider endpoints, presets, views, markers, swap, mouse and reset")

func shot(label:String):
    for i in 5:await get_tree().process_frame
    await RenderingServer.frame_post_draw
    var im:=get_viewport().get_texture().get_image()
    valid(im.save_png(out.path_join(label+".png"))==OK,"save "+label)
    images+=1
    note("IMAGE "+label+" "+str(im.get_size()))

func gallery():
    await shot("00-desk")
    world.command(43)
    await shot("01-overview")
    world.command(43)
    world.command(30)
    await shot("02-low")
    world.command(31)
    await shot("03-high")
    world.command(44)
    world.station(2)
    for j in [0,50,100]:
        world.set_value(1,j*.01)
        await shot("fall"+str(j))
    world.command(44)
    world.station(3)
    for j in [0.,2.65]:
        world.set_value(5,j)
        await shot("spoil"+str(int(j)))
    world.command(30)
    world.station(4)
    await shot("04-arch")
    world.station(5)
    await shot("05-ford")
    world.command(31)
    await shot("06-inlet")
    world.command(44)
    world.station(1)
    world.command(45)
    for n in [-38,38]:
        world.set_value(2,n)
        await shot("dip"+str(n))
    world.set_value(3,-106.)
    await shot("azimuth")
    world.command(44)
    world.station(1)
    for n in [.86,2.95]:
        world.set_value(4,n)
        await shot("width"+str(int(n)))
    world.command(44)
    await shot("07-clean")

func live():
    Engine.max_fps=0
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    var baseline:=Time.get_ticks_usec()
    for i in 240:
        var f:=.5+.5*sin(i*.055)
        world.set_value(1,f)
        world.set_value(0,-1.85+f*3.1)
        world.set_value(2,-37.+74.*f)
        world.set_value(3,-160.+320.*f)
        world.set_value(4,1.+1.8*f)
        world.set_value(5,f*2.6)
        await RenderingServer.frame_post_draw
        if i==39:baseline=Time.get_ticks_usec()
    note("200 changing frames, mean ms %.2f"%((Time.get_ticks_usec()-baseline)/200000.))
