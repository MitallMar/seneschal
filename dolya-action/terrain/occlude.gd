extends SceneTree
var view
var ground
var room
var camera
var proxy
var tag = "clip"
func _initialize():
    call_deferred("_run")
func _run():
    DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://shots"))
    ground=load("res://ground.gd").new()
    if not ground.load_map():
        quit(1)
        return
    print("depth ",ground.info.depth)
    room=Node3D.new()
    root.add_child(room)
    camera=Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    room.add_child(camera)
    camera.near=.1
    camera.far=164
    camera.current=true
    view=load("res://terrain.gd").new()
    room.add_child(view)
    view.setup(ground)
    proxy=MeshInstance3D.new()
    var capsule=CapsuleMesh.new()
    capsule.radius=.31
    capsule.height=1.8
    proxy.mesh=capsule
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(1.,0.,1.)
    m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    proxy.material_override=m
    room.add_child(proxy)
    var ref=await test(ground.places.mouth,0.)
    var total=0
    var worst=ref[0]
    var worst_image=null
    var counts=[]
    print("ref ",ref[0])
    for f in ground.info.finds:
        var p=ground.vec(f.approach)
        var at=ground.vec(f.p)
        var normal=ground.vec(f.normal)
        var here=ground.move_body(p,-normal*.866)
        assert(ground.open(here))
        var local=1.
        for i in 12:
            var result=await test(here,i*TAU/12.)
            if result[0]<worst:
                worst=result[0]
                worst_image=result[1]
                print("worst ",worst, " ",f.id," ",here," ",i)
            counts.append(float(result[0])/ref[0])
            local=minf(local,counts[-1])
            total+=1
        print("sample ",f.id," min frac ",local)
    counts.sort()
    print("total ",total," min p10 p50 ",counts[0]," ",counts[counts.size()/10]," ",counts[counts.size()/2])
    if worst_image:
        worst_image.save_png("res://shots/"+tag+"-worst.png")
    quit(1 if counts[0]<.90 else 0)

func test(at:Vector2, angle:float):
    var target=ground.point(at,.9)
    camera.size=10.
    camera.position=target+Vector3(0,68.,51.).rotated(Vector3.UP,angle)
    camera.look_at(target)
    proxy.position=target
    view.set_observers(PackedVector2Array([at]))
    view.update_view(at,camera,.016)
    await process_frame
    await RenderingServer.frame_post_draw
    var img=root.get_texture().get_image()
    var mid=img.get_size()/2
    var pixels=0
    for y in range(mid.y-56,mid.y+56):
        for x in range(mid.x-24,mid.x+24):
            var c=img.get_pixel(x,y)
            if c.r>.65 and c.g<.35 and c.b>.65:pixels+=1
    return [pixels,img]
