extends SceneTree
var stage
var target:String
func _initialize():
    shoot.call_deferred()

func frame(label:String):
    for i in 12: await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    var result:=buffer.save_png(target.path_join(label+".png"))
    var hh:float=buffer.get_height()
    var rise:float=hh*absf(stage.cam.global_basis.y.y)*1.75/stage.cam.size
    print("SCALE horizontal_px=",buffer.get_width()," span=",stage.cam.size," adult_axis_px=",snappedf(rise,.1))
    assert(result==OK)
    print("IMAGE ",label," ",buffer.get_size())

func shoot():
    var args:=OS.get_cmdline_user_args()
    target=args[0]
    var studio:bool=args.has("studio") or args.has("ink") or args.has("fit") or args.has("compare")
    stage=load("res://still.gd").new()
    root.add_child(stage)
    stage.build(studio)
    if DisplayServer.get_name()=="headless":
        print("PARSED")
        quit()
        return
    if args.has("fit"):
        for o in stage.people:o.visible=false
        stage.people.clear()
        for suffix in ["","_f"]:
            for o in stage.people:o.visible=false
            stage.people.clear()
            for i in 4:
                var person=stage.place(["human","saive","orc","tull"][i]+suffix,Vector3((i-1.5)*1.26,0.,0.),-161.)
                stage.people.append(person)
            stage.look(Vector3(0,1.04,0),2.86,0,9)
            await frame("fit"+suffix)
            for a in stage.people:a.rotation_degrees.y=29.
            await frame("rear"+suffix)
            stage.look(Vector3(0,1.,0),2.86,0,49)
            await frame("above"+suffix)
            for a in stage.people:a.rotation_degrees.y=253.
            stage.look(Vector3(0,1.04,0),2.86,0,9)
            await frame("profile"+suffix)
    elif args.has("compare"):
        for o in stage.people:o.visible=false
        for prefix in ["old_",""]:
            stage.people.clear()
            for i in 3:
                var person=stage.place(prefix+["guard","scout","mage"][i],Vector3((i-1)*1.21,0.,0.),[-152.,-155.,-161.][i])
                stage.people.append(person)
            stage.look(Vector3(0,1.04,0),2.36,0,8)
            await frame(prefix+"menu")
            for j in 3:stage.people[j].rotation_degrees.y=[28.,32.,-13.][j]
            stage.look(Vector3(0,1.11,0),2.49,0,23)
            await frame(prefix+"kit")
            for j in 3:
                for i in 3:stage.people[i].visible=i==j
                stage.people[j].rotation_degrees.y=[-152.,-154.,-161.][j]
                stage.look(Vector3((j-1)*1.21,1.51,0),.84,0,3)
                await frame(prefix+"detail"+str(j))
            for o in stage.people:o.visible=false
    elif args.has("ink"):
        for o in stage.get_children():
            if o is MeshInstance3D and o.mesh is PlaneMesh:o.visible=false
        stage.people.append(stage.place("guard",Vector3.ZERO,-112.))
        for i in 4:
            stage.people[i].position=Vector3((i-1.5)*2.27556,0,0)
            stage.people[i].rotation.y=deg_to_rad([40.,57.,34.,-121.][i])
        stage.look(Vector3(0,1.016,0),5.12,0,38.)
        stage.air.glow_enabled=false
        stage.air.background_mode=Environment.BG_CLEAR_COLOR
        root.transparent_bg=true
        for i in 12:await process_frame
        await RenderingServer.frame_post_draw
        var tex:=ImageTexture.create_from_image(root.get_texture().get_image())
        root.transparent_bg=false
        stage.visible=false
        var print_plate=load("res://silhouettes.gd").new()
        root.add_child(print_plate)
        print_plate.set_plate(tex)
        await frame("ink")
    elif studio:
        await frame("backs")
        for j in 3:stage.people[j].rotation.y+=PI
        await frame("faces")
        stage.look(Vector3(0,.95,0),3.7,0,49)
        await frame("scale")
    elif args.has("ui"):
        if args.has("far"):stage.look(Vector3(0,.64,0),32.,0,54.)
        var sheet=load("res://lettering.gd").new()
        var layer:=CanvasLayer.new()
        root.add_child(layer)
        layer.add_child(sheet)
        sheet.place=stage.cam.unproject_position(Vector3(4.47,.76,stage.toe(4.47)+1.15))*1920./root.get_visible_rect().size.x
        var tags:=[]
        for i in 3:
            var person:MeshInstance3D=stage.people[i]
            var tint:Color=sheet.colors[i]
            var cloth:=StandardMaterial3D.new()
            cloth.albedo_color=Color(tint,.81)
            cloth.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
            cloth.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
            var rim:=TorusMesh.new()
            rim.inner_radius=.595
            rim.outer_radius=.629
            rim.rings=60
            rim.ring_segments=5
            var hoop:MeshInstance3D=stage.show_mesh(rim,person.position+Vector3.UP*.044,cloth)
            hoop.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            tags.append(hoop)
        await frame("road")
        if args.has("far"):
            quit()
            return
        for t in tags:t.visible=false
        sheet.folio=true
        sheet.queue_redraw()
        await frame("inventory")
    else:
        if args.has("views"):
            for j in 3:
                var o=stage.people[j]
                var old=stage.place("old_"+["guard","scout","mage"][j],o.position,o.rotation_degrees.y)
                old.visible=false
                var current=o.mesh
                o.mesh=old.mesh
                old.mesh=current
                stage.people[j].set_meta("other",old)
            await frame("old_shore")
            for o in stage.people:o.mesh=o.get_meta("other").mesh
        await frame("shore")
        if args.has("views"):
            stage.look(Vector3(.75,.875,.05),8.65,-8,38)
            await frame("near")
            stage.look(Vector3(0,.88,.4),14.0,-7,42)
            await frame("middle")
            stage.look(Vector3(0,.64,0),32.0,0,54)
            await frame("high")
            stage.look(Vector3(1.6,1.05,.5),10.,22,27)
            await frame("side")
            stage.look(Vector3(0,.56,0),16,0,49)
            stage.air.ambient_light_color=Color("89a6b0")
            stage.air.ambient_light_energy=.21
            stage.key_light.light_energy=.345
            stage.key_light.light_color=Color("98b5ce")
            stage.back_light.light_color=Color("92afca")
            stage.back_light.light_energy=.31
            stage.lamp.light_color=Color("ffaf61")
            stage.lamp.light_energy=2.28
            stage.air.adjustment_enabled=true
            stage.air.adjustment_saturation=.88
            stage.air.adjustment_contrast=1.05
            await frame("silver")
    print("CAPTURE_OK")
    quit()
