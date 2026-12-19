extends SceneTree
# Original GLBs keep the source scale. These heights apply only in this static studio.
const CAST=["human_m","human_f","saive_m","saive_f","orc_m","orc_f","tull_m","tull_f"]
const HEIGHT=[1.81,1.705,2.015,1.876,2.04,1.927,1.315,1.252]
var studio:Node3D
var taken=[]
var output:String

func _initialize():
    shoot.call_deferred()

func light(where:Vector3,colour:Color,w:float):
    var n:=DirectionalLight3D.new()
    studio.add_child(n)
    n.position=where
    n.look_at(Vector3.ZERO)
    n.light_color=colour
    n.light_energy=w
    n.light_specular=.14
    if where.y>2.9:
        n.shadow_enabled=true
        n.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
        n.directional_shadow_max_distance=19.
        n.shadow_normal_bias=.66
        n.shadow_bias=.013

func place(i:int,directory:String):
    var path:=directory.path_join(CAST[i]+"_p2.glb")
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    assert(doc.append_from_file(path,state)==OK)
    var actor:=doc.generate_scene(state)
    var mount:=Node3D.new()
    studio.add_child(mount)
    mount.add_child(actor)
    var bounds:=AABB()
    var first:=true
    for m in actor.find_children("*","MeshInstance3D",true,false):
        var box:AABB=m.global_transform*m.get_aabb()
        if first:bounds=box
        else:bounds=bounds.merge(box)
        first=false
    assert(not first)
    actor.position-=bounds.get_center()-Vector3.UP*bounds.size.y*.5
    mount.scale=Vector3.ONE*HEIGHT[i]/bounds.size.y
    mount.rotation_degrees.y=9.
    mount.position.z=(3.5-i)*1.48
    taken.append(mount)

func draw_row(key:String):
    for i in 12:await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    var status:=buffer.save_png(output.path_join("row_"+key+".png"))
    assert(status==OK)

func shoot():
    var args=OS.get_cmdline_user_args()
    output=args[1]
    studio=Node3D.new()
    root.add_child(studio)
    var env:=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("222728")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("c4d2de")
    env.ambient_light_energy=.51
    env.ssao_enabled=true
    env.ssao_radius=.22
    env.ssao_intensity=2.2
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure=.85
    var cam:=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=12.52*float(root.size.y)/root.size.x
    cam.far=75
    cam.near=.04
    cam.environment=env
    studio.add_child(cam)
    cam.position=Vector3(10,1.83,0)
    cam.look_at(Vector3(0,1.015,0))
    cam.current=true
    light(Vector3(3,3.8,-3.6),Color("ffe8ce"),1.15)
    light(Vector3(3.2,.73,3.9),Color("d7e3ff"),.56)
    light(Vector3(-2.2,2.1,1.92),Color("ecedeb"),1.15)
    var floor_node:=MeshInstance3D.new()
    var mesh:=PlaneMesh.new()
    mesh.size=Vector2(180.,46.)
    var ground:=StandardMaterial3D.new()
    ground.albedo_color=Color("202425")
    ground.roughness=1.
    ground.metallic_specular=.12
    floor_node.mesh=mesh
    floor_node.material_override=ground
    studio.add_child(floor_node)
    for i in 8:place(i,args[0])
    await draw_row("front")
    for m in taken:m.rotation_degrees.y=198.
    await draw_row("back")
    print("ROW_OK ",taken.size())
    quit()
