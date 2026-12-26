extends SceneTree
## The field view stays 1920x1080. Small files are exact, centred pixel regions.
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
var world
var dog
var folder
var manifest=[]
var index={}
var subject=""
var mask:StandardMaterial3D
var painted=true
var verbose=false
var all_ok=true
var material_by_id={}
var tr=0

func _initialize():
    call_deferred("test")

func switch(lod,atlas):
    if dog:dog.free()
    dog=Actor.new()
    world.add_child(dog)
    if not material_by_id.has(atlas):material_by_id[atlas]=Actor.paint(atlas)
    dog.setup(lod,atlas,Actor.data(),material_by_id[atlas])
    dog.contact_shade(true)
    subject=lod+atlas.left(1)
    dog.pose("alert",0.)
    for i in 7:await process_frame
    var a=dog.palette
    index[subject]={"tris":dog.triangles,"maps":[]}
    for tex in [a.albedo_texture,a.normal_texture,a.orm_texture]:
        var im=tex.get_image()
        all_ok=all_ok and im.get_width()==int(atlas.left(1))*1024 and im.has_mipmaps()
        index[subject].maps.append([tex.resource_path,im.get_width(),im.get_mipmap_count(),im.get_format(),im.get_data_size()])
    print("QA ",subject," ",dog.triangles," ",index[subject].maps)

func visibility(silhouette):
    if painted==not silhouette:return
    painted=not silhouette
    dog.override_paint(mask if silhouette else dog.palette)
    dog.contact_shade(painted)
    for n in world.get_children():
        if n is MeshInstance3D:n.visible=painted
    world.env.background_color=Color.WHITE if silhouette else Color("1f272e")
    world.env.background_energy_multiplier=3. if silhouette else 1.
    world.env.ssao_enabled=painted

func take(nm,clip,tick,span,heading,torch,silhouette,full,face=false):
    visibility(silhouette)
    var stand=span<5.
    world.set_cove(stand or silhouette)
    world.set_light(torch)
    dog.pose(clip,tick/60.,Transform3D.IDENTITY,false)
    var aim=Vector3(0.,.52,0.)
    if face:aim=dog.marker("Head",Vector3(0.,.755,-.886))
    var pitch=(19. if face else 31.) if stand else -1.
    world.look(aim,span,heading,pitch)
    for k in 3:await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    var name=subject+"_"+nm
    var path=folder+"/"+name+".png"
    var all=im.get_size()
    all_ok=all_ok and all==Vector2i(1920,1080)
    if full:all_ok=all_ok and im.save_png(folder+"/full_"+name+".png")==OK
    var sz=Vector2i(1576,1060) if stand else Vector2i(230,194)
    if face:sz=Vector2i(1420,1040)
    var region=Rect2((all-sz)/2,sz)
    var crop=im.get_region(region)
    all_ok=all_ok and crop.save_png(path)==OK
    manifest.append({"id":name,"asset":subject,"pose":clip,"tick":tick,"span":span,"yaw":heading,"pitch":world.tilt,"torch":torch,"silhouette":silhouette,"full":full,"triangles":dog.triangles,"metre":world.projected_height()/1.75,"crop":[region.position.x,region.position.y,sz.x,sz.y]})

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    world=Location.new()
    root.add_child(world)
    world.build()
    mask=StandardMaterial3D.new()
    mask.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    mask.albedo_color=Color.BLACK
    for slug in args.slice(1):
        await switch(slug.left(1),slug.substr(1,1)+"k")
        var reference=slug=="M2"
        if slug.ends_with("r"):subject+="r"
        for span in [16.,32.]:
            for heading in [224.,314.,44.,134.]:
                for light in ["day","fire","shape"]:
                    if light=="shape" and slug not in ["H2","M2","L2"]:continue
                    for pose in [["start",14],["prepare",30],["stop",14],["strike",13]]:
                        if light=="shape" and pose[0]=="strike" and not reference:continue
                        if not reference and light!="day" and pose[0]=="start" and light=="fire":continue
                        var nm="%02d_%03d_%s_%s"%[int(span),int(heading),light,pose[0]]
                        var full=reference and light!="shape" and pose[0]=="strike"
                        await take(nm,pose[0],pose[1],span,heading,light=="fire",light=="shape",full)
        for k in [["strike",13,224.],["run",8,270.],["prepare",30,139.],["miss",28,309.]]:
            await take("close_"+k[0],k[0],k[1],2.35,k[2],false,false,false)
        await take("face","strike",13,.76,240.,false,false,false,true)
        await take("warm","run",0,2.38,224.,true,false,false)
    var f=FileAccess.open(folder+"/matrix.json",FileAccess.WRITE)
    f.store_string(JSON.stringify({"variants":index,"frames":manifest},"\t"))
    f.close()
    world.free()
    print("RESULT ","PASS" if all_ok else "FAIL"," matrix ",manifest.size())
    quit(0 if all_ok else 1)
