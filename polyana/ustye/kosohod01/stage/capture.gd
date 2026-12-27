extends SceneTree
const Bay=preload("res://bay.gd")
func _initialize():
    go.call_deferred()

func go():
    var args=OS.get_cmdline_user_args()
    var jobs=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var stage=Bay.new()
    root.add_child(stage)
    root.content_scale_mode=Window.CONTENT_SCALE_MODE_DISABLED
    await process_frame
    var folder=args[1]
    var count=0
    var seen={}
    var size=Vector2i.ZERO
    for d in jobs:
        stage.shot(d)
        if not seen.has(d.tag):
            print("MODEL ",d.tag," ",stage.base[0].get_class()," ",stage.base[0].albedo_texture.get_size()," ",stage.base[0].normal_enabled," ",stage.base[0].ao_enabled)
            seen[d.tag]=true
        for j in (5 if count==0 else 2):await RenderingServer.frame_post_draw
        var img=root.get_texture().get_image()
        if count==0:size=img.get_size()
        assert(img.get_size()==size)
        if d.has("crop"):
            img=img.get_region(Rect2(int(size.x/2.-d.crop[0]*.5),int(size.y/2.-d.crop[1]*.5),d.crop[0],d.crop[1]))
        assert(img.save_png(folder.path_join(d.file+".png"))==OK)
        count+=1
    print("SHOTS ",count," ",size)
    quit()
