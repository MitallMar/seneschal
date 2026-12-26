extends SceneTree
const Animal=preload("res://hound.gd")
func _initialize():
    call_deferred("test")

func test():
    var args=OS.get_cmdline_user_args()
    var beast=Animal.new()
    root.add_child(beast)
    var book=Animal.data(args[2] if args.size()>2 else "motion")
    beast.setup(args[1],"",book)
    var sk=beast.skeleton
    var names=[]
    for i in sk.get_bone_count():names.append(sk.get_bone_name(i))
    print("QA skeleton ",names," xform ",beast.rest_origin)
    var info={"bones":names,"tris":beast.triangles,"clips":{},"meshes":[]}
    print("QA meshes=",beast.meshes.size()," tris=",beast.triangles," clips=",beast.player.get_animation_list())
    for mesh in beast.meshes:
        var skin=mesh.skin
        var item={"mesh":mesh.name,"binds":skin.get_bind_count() if skin else 0,"surfaces":[]}
        for s in mesh.mesh.get_surface_count():
            var a=mesh.mesh.surface_get_arrays(s)
            item.surfaces.append({"verts":a[0].size(),"tangents":a[2].size()/4 if a[2]!=null else 0,"uv":a[4].size() if a[4]!=null else 0,"weights":a[11].size() if a[11]!=null else 0})
        info.meshes.append(item)
    var success=true
    for key in book.clips:
        if not beast.player.has_animation(key):
            success=false
            print("QA absent ",key)
            continue
        var anim=beast.player.get_animation(key)
        var clip={"length":anim.length,"tracks":{}}
        var max_num=0
        for i in anim.get_track_count():
            var n=anim.track_get_key_count(i)
            var path=String(anim.track_get_path(i)).get_slice(":",1)
            var id=path+"|"+str(anim.track_get_type(i))
            var tick_error=0.
            for j in n:
                tick_error=maxf(tick_error,absf(anim.track_get_key_time(i,j)-j/float(book.fps)))
            clip.tracks[id]=[n,tick_error]
            max_num=maxi(n,max_num)
        beast.pose(key,0.)
        print("QA ",key," ",anim.length,"s / ",anim.get_track_count()," tracks / ",max_num," keys")
        if absf(anim.length-book.clips[key].duration)>.00003:success=false
        info.clips[key]=clip
    var f=FileAccess.open(args[0]+"/import.json",FileAccess.WRITE)
    f.store_string(JSON.stringify(info,"\t",true,true))
    f.close()
    beast.free()
    print("RESULT ","PASS" if success else "FAIL"," import")
    quit(0 if success else 1)
