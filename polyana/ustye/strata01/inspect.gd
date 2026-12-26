extends Node
var world
var out:String
var fails:Array=[]
var caches:Dictionary={}
var report:FileAccess

func record(s:String):
    print(s)
    report.store_line(s)
    report.flush()

func check(good:bool,what:String):
    if not good:
        record("FAIL "+what)
        fails.append(what)

func run(stage,args):
    world=stage
    out=args[0]
    report=FileAccess.open(out.path_join(args[1]+".txt"),FileAccess.WRITE)
    record("Godot "+Engine.get_version_info().string+" display "+DisplayServer.get_name()+" "+str(get_viewport().get_visible_rect().size)+" "+str(OS.has_feature("editor")))
    if args[1]=="audit":audit()
    else:
        await RenderingServer.frame_post_draw
        await input_test()
        if args[1]=="capture":await gallery()
        elif args[1]=="perf":await measure()
    record("FINISH failures="+str(fails.size()))
    get_tree().quit(0 if fails.is_empty() else 1)

func audit():
    check(world.stone_cache.size()==27,"27 profiles")
    check(world.pieces.size()==84,"crops")
    check(world.player.has_animation("K01_Ambush"),"creature")
    var points:=[]
    for i in range(-150,151):
        var x:=i*.1
        for offset in [-.42,0.,.42]:points.append(Vector2(x,world.way(x)+offset))
    for j in range(12):
        for offset in [-.35,0.,.35]:
            points.append(Vector2(4.47+offset,world.way(4.47)-j*.1))
    # Vertical sample against triangle surfaces, broad phase in world space.
    for variant in 4:
        world.select_mode(variant)
        var env:=[]
        for ob in world.find_children("*","MeshInstance3D",true,false):
            if ob.is_visible_in_tree() and ob not in world.people and not world.creature.is_ancestor_of(ob) and ob.name not in ["Ledge","Scree lake"]:
                env.append(ob)
        var bad:=0
        for ob in env:
            var bb:AABB=ob.global_transform*ob.get_aabb()
            if bb.end.y<.10 or bb.position.y>1.91:continue
            for point in points:
                if point.x<bb.position.x or point.x>bb.end.x or point.y<bb.position.z or point.y>bb.end.z:continue
                if not caches.has(ob.mesh):caches[ob.mesh]=ob.mesh.generate_triangle_mesh()
                var h:float=world.altitude(point.x,point.y)
                var low:=Vector3(point.x,h+.13,point.y)
                var high:=low+Vector3.UP*1.69
                if caches[ob.mesh].intersect_segment(ob.to_local(high),ob.to_local(low)):
                    bad+=1
                    if bad<=2:record("OCCLUSION "+str(point)+" "+str(ob.name))
        record("PROFILE "+str(variant)+" samples="+str(points.size())+" hits="+str(bad))
        check(bad==0,"approach")
    # Positive witness inside the mine matrix. A broken sampler must be caught.
    var obj:MeshInstance3D=world.treasures.find_child("matrix",true,false)
    var tri:=obj.mesh.generate_triangle_mesh()
    check(not tri.intersect_segment(Vector3(0,1.56,0),Vector3(0,-.8,0)).is_empty(),"probe control")
    for gem in 3:
        for phase in 4:
            world.mined=phase
            world.gem_type=gem
            world.refresh()
            var count:=0
            for t in world.pieces:
                if t.is_visible_in_tree() and str(t.name).begins_with("crystal"):count+=1
            check(count==[7,3,1,0][phase],"visible crystals "+str(count))
    record("MATRIX 3 forms × 4 states, counts 7/3/1/0")

func input_key(k):
    for pressed in [true,false]:
        var event:=InputEventKey.new()
        event.keycode=k
        event.pressed=pressed
        get_viewport().push_input(event,true)
        await get_tree().process_frame

func tap(target:int):
    await RenderingServer.frame_post_draw
    for hit in world.panel.hits:
        if hit[1]==target:
            for pressed in [true,false]:
                var event:=InputEventMouseButton.new()
                event.button_index=MOUSE_BUTTON_LEFT
                event.pressed=pressed
                event.position=hit[0].get_center()
                get_viewport().push_input(event,true)
                await get_tree().process_frame
            return
    check(false,"missing button "+str(target))

func input_test():
    await tap(2)
    check(world.art_mode==2,"sandstone button")
    await tap(22)
    check(world.view==2,"vein button")
    await input_key(KEY_C)
    await tap(13)
    check(world.gem_type==1 and world.mined==1,"crystal picker")
    var original_view:Transform3D=world.cam.global_transform
    await input_key(KEY_TAB)
    check(world.art_mode==0 and not world.base.visible,"reference")
    await input_key(KEY_TAB)
    check(world.art_mode==2 and world.mined==1 and original_view==world.cam.global_transform,"restore view and state")
    await input_key(KEY_G)
    check(not world.base.visible and world.old_gems[0].visible,"geology only")
    await input_key(KEY_F5)
    await input_key(KEY_SPACE)
    check(world.view==4 and world.creature.is_visible_in_tree() and world.player.is_playing(),"ambush")
    await input_key(KEY_R)
    check(world.art_mode==1 and world.view==0 and world.mined==0 and world.gem_type==0,"reset")
    record("CONTROLS clicks/key events, same camera after A/B")

func shot(label:String):
    for i in 6:await get_tree().process_frame
    await RenderingServer.frame_post_draw
    var buffer:=get_viewport().get_texture().get_image()
    var code:=buffer.save_png(out.path_join(label+".png"))
    check(code==OK,"save "+label)
    record("SHOT "+label)

func gallery():
    await shot("guide")
    await input_key(KEY_H)
    check(not world.panel.visible,"hide")
    for view in [0,1]:
        world.station(view)
        for k in 4:
            world.select_mode(k)
            await shot("shore%d_%d"%[view,k])
            if k!=0:
                world.command(11)
                await shot("stone%d_%d"%[view,k])
                world.command(11)
    world.command(16)
    world.station(2)
    for k in 3:
        world.gem_type=k
        for step in (4 if k==0 else 1):
            world.mined=step
            world.refresh()
            await shot("ore%d_%d"%[k,step])
    world.command(16)
    for index in [3,4,5,6]:
        world.station(index)
        await shot("view"+str(index))
    world.station(4)
    world.player.play("K01_Ambush")
    world.player.seek(.90,true)
    world.player.advance(0.)
    world.player.pause()
    await shot("swing")

func measure():
    world.panel.hide()
    Engine.max_fps=0
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    for view in [0,1]:
        world.station(view)
        for k in [0,1,2,3]:
            world.select_mode(k)
            var ms:=[]
            for j in 35:await RenderingServer.frame_post_draw
            var start:=Time.get_ticks_usec()
            for j in 100:
                await RenderingServer.frame_post_draw
                var stamp:=Time.get_ticks_usec()
                ms.append(float(stamp-start)/1000.)
                start=stamp
            ms.sort()
            record("span=%s mode=%s median_ms=%.2f p95_ms=%.2f primitives=%d draws=%d"%[world.span,k,ms[49],ms[94],Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
