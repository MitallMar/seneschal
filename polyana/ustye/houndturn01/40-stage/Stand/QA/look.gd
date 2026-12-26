extends SceneTree
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
func _initialize():call_deferred("test")
func test():
    var folder=OS.get_cmdline_user_args()[0]
    var v=SubViewport.new()
    v.size=Vector2i(1056,768)
    v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(v)
    var mirror=TextureRect.new()
    mirror.texture=v.get_texture();mirror.expand_mode=TextureRect.EXPAND_IGNORE_SIZE;mirror.size=Vector2(1920,1080)
    root.add_child(mirror)
    var arena=Location.new()
    v.add_child(arena);arena.build();arena.set_cove(true);arena.set_light(false)
    var dog=Actor.new()
    arena.add_child(dog);dog.setup("M","",Actor.data());dog.contact_shade(false)
    var n=0
    for key in ["leapLeft90","leapLeft180","leapLeft360","stepLeft45"]:
        var f=dog.clips[key]
        for j in range(0,roundi(f.duration*60.)+1,2):
            dog.pose(key,j/60.)
            arena.look(dog.position+Vector3(0.,.66,0.),2.29,224.,21.)
            for x in 2:await process_frame
            await RenderingServer.frame_post_draw
            if v.get_texture().get_image().save_jpg(folder+"/%s-%02d.jpg"%[key,j],.965)!=OK:quit(1);return
            n+=1
    mirror.free();v.free()
    print("RESULT PASS samples ",n)
    quit(0)
