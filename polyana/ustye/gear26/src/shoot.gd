extends SceneTree
# Drop this into a private copy of Concept01. Runtime GLB import disables generated LOD.
var stage
var target:String
var home:String
var names=["Base","E37","Harness","E02","E11","E21","EQ34"]

func _initialize():
    shoot.call_deferred()

func read_model(path:String)->Node3D:
    var g:=GLTFDocument.new()
    var state:=GLTFState.new()
    if g.append_from_file(home.path_join(path),state)!=OK:
        return null
    var inst:=g.generate_scene(state) as Node3D
    return inst

func frame(label:String):
    for i in 8:await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    var res:=buffer.save_png(target.path_join(label+".png"))
    if res!=OK or buffer.get_width()!=1920 or buffer.get_height()!=1080:
        push_error("Missing or unexpected frame "+label)
        quit(3)
    var rise:float=buffer.get_height()*absf(stage.cam.global_basis.y.y)*1.75/stage.cam.size
    print("IMAGE ",label," ",buffer.get_size()," span=",stage.cam.size," adult_axis_px=",snappedf(rise,.1))

func shoot():
    var args:=OS.get_cmdline_user_args()
    home=args[0]
    target=args[1]
    var trial:bool=args[2] in ["test","light"]
    stage=load("res://still.gd").new()
    root.add_child(stage)
    stage.build(false)
    var old=stage.people[0]
    old.visible=false
    var loc:Vector3=old.position
    for suf in ["_lod",""]:
        if not trial:
            for pair in [["arms","E02"],["arms","E11"],["tailor","E37"],["leather","E21"],["leather","EQ34"]]:
                var path:String=pair[0]+"/"+pair[1]+suf+".glb"
                var thing:=read_model(path)
                if thing==null or thing.find_children("*","MeshInstance3D").is_empty():
                    push_error("Model "+path)
                    quit(4)
                    return
                print("PART ",path)
                thing.free()
        var kit:=read_model("scene/team"+suf+".glb")
        if kit==null:
            quit(2)
            return
        stage.add_child(kit)
        kit.position=loc
        var nodes:Dictionary={}
        var tris:=0
        for mesh in kit.find_children("*","MeshInstance3D"):
            nodes[String(mesh.name)]=mesh
            var count:int=mesh.mesh.get_faces().size()/3
            tris+=count
            print("NODE ",mesh.name," ",count)
        for id in names:
            if not nodes.has(id):
                push_error("Missing node "+id)
                quit(6)
                return
        print("KIT ",suf," ",tris)
        if args[2]=="light":
            var steel=nodes["E02"].mesh.surface_get_material(0)
            print("original metal ",steel.metallic)
            steel.metallic=0.28
        for row in [["front",18.],["back",-143.]]:
            kit.rotation.y=deg_to_rad(row[1])
            for w in ([4,16,32] if not trial else [4,16]):
                if not trial:
                    nodes["E02"].mesh.surface_get_material(0).metallic=1.0 if w==4 else .28
                stage.look(loc+Vector3(0,.88,0),w,0,20 if w==4 else (49 if w==16 else 54))
                for pack in [true,false]:
                    nodes["Harness"].visible=pack
                    nodes["E21"].visible=pack
                    if not nodes["EQ34"].is_visible_in_tree() or nodes["Harness"].is_visible_in_tree()!=pack:
                        quit(7)
                        return
                    await frame(("light_" if args[2]=="light" else "")+row[0]+str(w)+suf+("" if pack else "_drop"))
                    if trial:break
        kit.queue_free()
        await process_frame
    print("GEAR26_OK")
    quit()
