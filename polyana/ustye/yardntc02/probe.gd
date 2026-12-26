extends SceneTree
const Pack=preload("res://network.gd")
func _initialize():
    call_deferred("test")
func test():
    var args=OS.get_cmdline_user_args()
    var dir=args[0]
    var mode=args[1]
    var mat:=ShaderMaterial.new()
    mat.shader=load("res://verify.gdshader")
    var rect:=ColorRect.new()
    rect.size=Vector2(576,192)
    rect.material=mat
    root.add_child(rect)
    var samples=[]
    for q in (["n8","n4"] if mode=="full" else ["n8"]):
        var groups=DirAccess.get_files_at("res://sets/"+q) if mode=="full" else ["blackiron.ntc"]
        for file in groups:
            if not file.ends_with(".ntc"):continue
            var id=file.get_basename()
            var data:=Pack.new()
            if not data.load_set(q,id):quit(4);return
            data.assign(mat)
            for level in ([0,2,5,8] if mode=="full" else [0,2]):
                mat.set_shader_parameter("layer_index",level)
                for i in 3:await process_frame
                await RenderingServer.frame_post_draw
                var image:=root.get_texture().get_image()
                var resultfile=dir+"/"+q+"_"+id+"_"+str(level)+".png"
                if image.save_png(resultfile)!=OK:quit(5);return
                samples.append(resultfile)
    print("PROBE_OK ",samples.size())
    quit()
