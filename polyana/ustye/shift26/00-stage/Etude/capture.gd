extends SceneTree
var stage
var destination:String
var orders:PackedStringArray
var counter:=0
var headless:=false

func _initialize():
    shoot.call_deferred()

func frame(label:String,warmup:=6):
    if headless:return
    for i in warmup:await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    var path:=destination.path_join(label+".png")
    if buffer.get_size()!=Vector2i(1920,1080) or buffer.save_png(path)!=OK:
        push_error("Failed capture "+path)
        quit(1)
        return
    counter+=1
    print("SHOT ",label," ",buffer.get_size())

func shoot():
    orders=OS.get_cmdline_user_args()
    headless=DisplayServer.get_name()=="headless"
    destination=orders[0]
    stage=preload("res://fork.gd").new()
    root.add_child(stage)
    stage.build(false)
    for arg in orders.slice(1):
        if arg.begins_with("F0") and "_v" in arg:stage.add_beast(arg)
    if orders.has("camp"):
        stage.locate("dry")
        stage.state("empty")
        stage.company.visible=false
        stage.ground_mat.set_shader_parameter("feet",PackedVector3Array([Vector3.ONE*99.,Vector3.ONE*99.,Vector3.ONE*99.,Vector3.ONE*99.]))
        var kit=preload("res://camp.gd").new()
        stage.add_child(kit)
        kit.setup(stage)
        stage.camera_at(stage.center+Vector3(.74,0,0),6.87,18.,52.)
        for stone in stage.geology["G03"]:stone.visible=false
        for wall in stage.skirting:
            if wall:wall.visible=false
        for k in ["bivouac","service","open","neglect","empty","restored"]:
            kit.set_stage(k)
            await frame("post_"+k)
        for tag in ["C01","C02","C03","C04"]:
            var obj=kit.base[tag]
            stage.camera_at(obj.position+Vector3(0,.63,0),2.27,obj.rotation_degrees.y+28.,27.)
            for stone in stage.geology["G03"]:stone.visible=false
            await frame(tag)
            if tag=="C01" or tag=="C04":
                kit.set_stage("open" if tag=="C01" else "neglect")
                await frame(tag+"_after")
                kit.set_stage("service")
    if orders.has("study"):
        stage.locate("dry")
        var owl=stage.beasts.F04
        var here=owl.origin+owl.basis*Vector3(0.,.09,.61)
        for t in [0.,2.8,3.3,3.6]:
            owl.play_take(t)
            var slot=str(roundi(t*60.))
            for v in [[32.,11.],[-22.,8.],[52.,24.]]:
                stage.camera_at(here,1.93,v[0],v[1])
                await frame("flight_"+str(int(v[0]))+"_"+slot)
    if orders.has("wing"):
        stage.locate("dry")
        var owl=stage.beasts.F04
        var here=owl.origin+owl.basis*Vector3(0.,.21,.2)
        for t in [0.,1.1,2.1,2.8,3.,3.2,3.3,3.6]:
            owl.play_take(t)
            var slot=str(roundi(t*60.))
            stage.camera_at(here,2.18,7.,12.)
            await frame("nest_"+slot)
            stage.camera_at(here,2.88,-49.,15.)
            await frame("wing_"+slot)
        stage.camera_at(here,16.,0.,49.)
        await frame("landing")
    if orders.has("matrix"):
        stage.locate("dry")
        for light in ["camp","studio"]:
            stage.lighting(light=="studio")
            for span in [16,32]:
                for angle in [0,90,180,270]:
                    var key="%s_%s_%03d" % [light,span,angle]
                    stage.camera_at(stage.center,span,angle,49. if span==16 else 54.)
                    for exposure in [["walk",.65,.25],["coil",3.4+.633333,1.8+.266667+.77],["strike",3.4+1.066667,1.8+.266667+1.57]]:
                        stage.beasts.F01.play_take(exposure[1])
                        stage.beasts.F02.play_take(exposure[2])
                        stage.update_floor()
                        await frame(key+"_"+exposure[0],3)
    if orders.has("pigment"):
        stage.locate("dry")
        for code in stage.beasts:
            var critter=stage.beasts[code]
            var here=critter.origin+Vector3(0,.27,0)
            for lighting in ["camp","studio"]:
                stage.lighting(lighting=="studio")
                for step in [0.,.63333333,1.06666666]:
                    critter.act_at(step,false)
                    stage.camera_at(here,1.56,22.,35.)
                    await frame(code+"_"+lighting+"_"+str(roundi(step*30.)))
                stage.camera_at(stage.center,16.,0.,49.)
                await frame(code+"_"+lighting+"_far")
    if orders.has("reel"):
        await film()
    if orders.has("snatch"):
        stage.locate("shore")
        stage.state("hook")
        var crab=stage.beasts.F03
        var mid=crab.origin+crab.basis*Vector3(-1.22,.51,.28)
        var worst=0.
        var start=Vector3.ZERO
        var travel=0.
        for j in 97:
            crab.act_at(j/60.)
            worst=maxf(worst,stage.strip.fit(j/60.))
            if j==42:start=stage.strip.last_origin
            if j==70:travel=start.distance_to(stage.strip.last_origin)
            if j in [0,42,55,70,83,96]:
                stage.update_floor()
                stage.camera_at(mid,1.48,-18.,23.)
                await frame("hook_"+str(j))
                if j==55:
                    stage.camera_at(mid,1.53,79.,26.)
                    await frame("other")
                    stage.camera_at(mid,16.,0.,49.)
                    await frame("at_water")
        print("QA 29 grip poses, worst hand gap in mm ",worst*1000.," carry ",travel)
        if worst>.002 or absf(travel-.428)>.003:push_error("Socket drift")
    if orders.has("sequence"):
        stage.locate("dry")
        for t in [0.,1.22,2.1,3.55,4.03,4.48,5.,6.85]:
            stage.place_take(t)
            var number=str(roundi(t*60.))
            stage.camera_at(stage.center+Vector3(.35,.07,0.),8.5,-18.,39.)
            await frame("pair_"+number)
            if stage.beasts.has("F02"):
                var f02=stage.beasts.F02
                stage.camera_at(f02.position+Vector3(0,.15,0),1.41,23.,22.)
                await frame("vole_"+number)
    if orders.has("tour"):
        for zone in ["dry","fork","shore"]:
            stage.locate(zone)
            if zone=="dry":
                for animal in stage.beasts.values():animal.act_at(.633)
                stage.update_floor()
            if zone=="fork":stage.state("tracks")
            await frame(zone+"_16",12)
            stage.camera_at(stage.center,32.,0,54.)
            await frame(zone+"_32")
            stage.camera_at(stage.center,16.,180.,49.)
            await frame(zone+"_back")
            if zone=="dry":
                stage.camera_at(stage.meal+Vector3(0,.35,.64),5.45,-14,34.)
                await frame("den")
            if zone=="fork":
                stage.camera_at(stage.center+Vector3(2.,0,1.8),16.,-21.,49.)
                for state in ["tracks","empty","jetty"]:
                    stage.state(state)
                    await frame("trial_"+state)
    if orders.has("model"):
        stage.locate("dry")
        for code in stage.beasts:
            var a=stage.beasts[code]
            a.act_at(.63)
            stage.update_floor()
            var focus=a.position+Vector3(0,.27,0)
            for view in [[0.,20.],[30.,46.],[160.,32.],[90.,5.]]:
                stage.camera_at(focus,1.56,view[0],view[1])
                await frame(code+"_"+str(int(view[0])))
    print("SUMMARY images ",counter," actors ",stage.beasts.size())
    quit()

func film():
    var shots=orders.slice(orders.find("reel")+1)
    for role in shots:
        if role=="F03":
            stage.locate("shore")
            stage.state("hook")
        else:stage.locate("dry")
        var count=roundi((7.2 if role=="pair" else stage.beasts[role].duration()+.28)*30.)
        var folder=destination.path_join(role)
        DirAccess.make_dir_recursive_absolute(folder)
        var at=stage.center
        if role=="F01":at=stage.beasts.F01.origin+stage.beasts.F01.basis*Vector3(-.57,.225,.02)
        elif role=="F03":at=stage.beasts.F03.origin+stage.beasts.F03.basis*Vector3(-.84,.46,.12)
        for j in count:
            var t=clampf(j/30.-.11,0.,count/30.)
            stage.place_take(t)
            if role=="pair":
                if j==0:stage.camera_at(at+Vector3(.58,.0,0.),8.95,-15.,40.)
            elif role=="F01":
                if j==0:stage.camera_at(at,1.91,2.,30.)
            elif role=="F02":
                var vole=stage.beasts.F02
                var dest=vole.origin+vole.basis*Vector3(.0,.132,.78+smoothstep(.0,6.6,t)*.77)
                if j==0:stage.camera_at(dest,1.63,10.,22.)
                else:stage.look(dest,1.63,10.,22.)
            elif role=="F03":
                if j==0:stage.camera_at(at,2.06,-14.,29.)
            elif role=="F04":
                if j==0:stage.camera_at(stage.beasts.F04.origin+Vector3(0.,.07,.72),2.12,35.,14.)
            if j==0:
                for i in 12:await process_frame
            await RenderingServer.frame_post_draw
            var img=root.get_texture().get_image()
            var status=img.save_jpg(folder.path_join("%04d.jpg"%j),.975)
            if status!=OK:push_error("Failed to save film");quit(1);return
        print("PASS movie ",role," ",count)
        await frame("end_"+role,2)
