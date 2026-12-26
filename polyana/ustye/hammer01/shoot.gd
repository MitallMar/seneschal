extends SceneTree
# Stand-alone scene in an isolated copy of the shore. Runtime GLB for both LODs.
var stage
var home:String
var out_dir:String
var samples:=0
var count:=0
var slugs=["brus","svod","svod2","barrel","ledge","fork","wave"]

func _initialize():
    shoot.call_deferred()

func model(name:String)->Node3D:
    var g:=GLTFDocument.new()
    var state:=GLTFState.new()
    if g.append_from_file(home.path_join(name+".glb"),state)!=OK:
        return null
    return g.generate_scene(state) as Node3D

func frame(label:String,w:int,angle:String):
    for i in 5:await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    var crop:=Rect2i(530,82,860,916) if w==3 else Rect2i(656,358,608,364)
    if buffer.get_size()!=Vector2i(1920,1080) or buffer.get_region(crop).save_png(out_dir.path_join(label+"_"+str(w)+"_"+angle+".png"))!=OK:
        push_error("Could not save frame "+label)
        quit(4)
    samples+=1

func shoot():
    var args:=OS.get_cmdline_user_args()
    home=args[0]
    out_dir=args[1]
    var trial:bool=args[2]!="final"
    if trial:slugs=["svod2"]
    stage=load("res://still.gd").new()
    root.add_child(stage)
    stage.build(false)
    var old=stage.people[0]
    old.visible=false
    var loc:Vector3=old.position
    for level in ["near","far"]:
        var low:bool=level=="far"
        var actor:=model("figure/"+level)
        if actor==null:
            quit(2)
            return
        stage.add_child(actor)
        actor.position=loc
        var socket=actor.find_child("SOCKET",true,false)
        if socket==null or actor.find_child("E02",true,false)!=null or actor.find_child("E11",true,false)==null:
            push_error("Check socket, shield or previous sword")
            quit(3)
            return
        var saved:Transform3D=socket.transform
        for slug in slugs:
            for paint in ["steel","special"]:
                var path:String="items/"+slug+"/"+paint+("_lod" if low else "")
                var hammer:=model(path)
                if hammer==null:
                    quit(5)
                    return
                socket.add_child(hammer)
                var meshes=hammer.find_children("*","MeshInstance3D",true,false)
                if meshes.size()!=1 or socket.transform!=saved or meshes[0].mesh.get_surface_count()!=1:
                    push_error("Check surfaces or grip "+path)
                    quit(6)
                    return
                var mat=meshes[0].mesh.surface_get_material(0)
                if mat==null or not mat.albedo_texture or not mat.normal_texture or not mat.metallic_texture:
                    push_error("Check textures "+path)
                    quit(7)
                    return
                count+=1
                print("HAND ",path," tris=",meshes[0].mesh.get_faces().size()/3," grip=",socket.position)
                var label:String=slug+"_"+paint+"_"+level
                for direction in ["front","back"]:
                    actor.rotation.y=deg_to_rad(-20.0 if direction=="front" else 161.0)
                    for w in ([3,16,32] if low else [3]):
                        stage.look(loc+Vector3(0,.91,0),w,0,15 if w==3 else (49 if w==16 else 54))
                        mat.metallic=1.0 if w==3 else .38
                        await frame(label,w,direction)
                socket.remove_child(hammer)
                hammer.free()
        actor.queue_free()
        await process_frame
    print("HAMMER_OK models=",count," frames=",samples)
    quit()
