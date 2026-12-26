extends SceneTree
var errors=[]
var samples=0
var max_paw=0.
var max_fang=0.
func _initialize():call_deferred("test")
func test():
    var args=OS.get_cmdline_user_args()
    var folder=args[0]
    var movie=args[1]=="movie"
    var app=load("res://lab.tscn").instantiate()
    app.control=false
    app.supersample=2
    var buffer=SubViewport.new()
    buffer.size=Vector2i(3840,2160)
    buffer.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(buffer)
    buffer.add_child(app)
    buffer.canvas_transform=Transform2D.IDENTITY.scaled(Vector2(2,2))
    app.ui.scale=Vector2(2,2)
    app.help.text="В+     /     Шерсть В       ·       оплечья Д       ·       акцент Б на щеке и шее"
    var mirror=TextureRect.new()
    mirror.texture=buffer.get_texture()
    mirror.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    mirror.size=Vector2(1920,1080)
    root.add_child(mirror)
    if movie:DirAccess.make_dir_absolute(folder+"/frames")
    var shots=[]
    var frames=0
    var master=app.actors[0]
    for id in app.SHOTS.size():
        var sh=app.SHOTS[id]
        var n=roundi(sh[3]*60.)
        app.select(id)
        shots.append([id,frames,n,sh[0],sh[4]])
        var min_px=9999.
        if (n-1)*sh[4]/60.+sh[5]>app.route.length:errors.append("duration "+str(id))
        for i in n:
            if not movie and i not in [0,int(.4*n),int(.62*n),n-1]:continue
            app.apply(i/60.)
            var cam=app.sites[0].cam
            var bounds=cam.get_viewport().size
            for b in master.skeleton.get_bone_count():
                var q=cam.unproject_position(master.skeleton.global_transform*master.skeleton.get_bone_global_pose(b).origin)
                min_px=minf(min_px,minf(minf(q.x,bounds.x-q.x),minf(q.y,bounds.y-q.y)))
            for j in 6:
                var actor=app.actors[j]
                var lens=app.sites[j].cam
                var ref=app.sites[0 if j<3 else 3].cam
                if actor.phase!=master.phase or absf(actor.local_sec-master.local_sec)>.00001 or not actor.transform.is_equal_approx(master.transform):errors.append("time")
                if not lens.transform.is_equal_approx(ref.transform) or not is_equal_approx(lens.size,ref.size):errors.append("camera")
                for k in 4:max_paw=maxf(max_paw,master.paw(k).distance_to(actor.paw(k)))
                max_fang=maxf(max_fang,master.fang().distance_to(actor.fang()))
                samples+=1
            if i==0:
                for tick in 5:await process_frame
            await process_frame
            await RenderingServer.frame_post_draw
            var img=buffer.get_texture().get_image()
            if img.get_size()!=Vector2i(3840,2160):errors.append("resolution")
            if movie:
                if img.save_jpg(folder+"/frames/%05d.jpg"%frames,.97)!=OK:errors.append("save")
                if i==int(n*.4) or (id==2 and i in [115,int(n*.62)]):
                    if img.save_png(folder+"/%d-%03d.png"%[id,i])!=OK:errors.append("still")
            else:
                img.resize(1600,900,Image.INTERPOLATE_LANCZOS)
                if img.save_png(folder+"/%d-%03d.png"%[id,i])!=OK:errors.append("proof")
            frames+=1
        print("QA take ",id," ",frames," margin ",roundi(min_px))
        if min_px<0:errors.append("framing "+str(id))
    if max_paw>.00001 or max_fang>.00001:errors.append("pose")
    var fp=FileAccess.open(folder+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"proof":not movie,"frames":frames,"shots":shots,"errors":errors,"samples":samples,"paw_m":max_paw,"fang_m":max_fang},"  "))
    fp.close()
    mirror.free();buffer.free()
    print("RESULT ","PASS" if not errors else "FAIL"," viewport ",errors.slice(0,8))
    quit(0 if not errors else 1)
