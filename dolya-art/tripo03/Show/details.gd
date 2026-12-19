extends SceneTree
# Standalone offline photo stage. Inputs are ordinary GLBs from plain.py.
var scene:Node3D
var cam:Camera3D
var center:Vector3
var height:float
var dest:String
var key:String
var meshes=[]
var matlist=[]
var env=Environment.new()
func _initialize():
    shoot.call_deferred()
func lamp(pos:Vector3,col:String,w:float):
    var light=DirectionalLight3D.new()
    scene.add_child(light)
    light.light_color=Color(col)
    light.light_energy=w
    light.light_specular=.14
    light.position=pos
    light.look_at(Vector3.ZERO)
    if pos.y>2.9:
        light.shadow_enabled=true
        light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
        light.directional_shadow_max_distance=7.0
        light.shadow_normal_bias=.58
        light.shadow_bias=.015
func view(label:String,angle:float,tilt:float,scale:float,up=0.0):
    var t=deg_to_rad(angle)
    var a=deg_to_rad(tilt)
    var target=center+Vector3.UP*up*height
    cam.size=height*scale
    cam.position=target+Vector3(cos(t)*cos(a),sin(a),sin(t)*cos(a))*3.4
    cam.look_at(target)
    for i in 7:await process_frame
    await RenderingServer.frame_post_draw
    var buffer=root.get_texture().get_image()
    var path=dest.path_join(key+"_"+label+".png")
    if buffer.save_png(path)!=OK:push_error("image not saved")
    print("SHOT ",path)
func shoot():
    var args=OS.get_cmdline_user_args()
    var file=args[0]
    dest=args[1]
    key=file.get_file().get_basename()
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    if doc.append_from_file(file,state)!=OK:
        quit(1)
        return
    scene=Node3D.new()
    root.add_child(scene)
    var actor=doc.generate_scene(state)
    scene.add_child(actor)
    var bbox:AABB
    for m in actor.find_children("*","MeshInstance3D",true,false):
        var box=m.global_transform*m.get_aabb()
        if meshes.is_empty():bbox=box
        else:bbox=bbox.merge(box)
        meshes.append(m)
        for j in m.mesh.get_surface_count():
            var mat=m.mesh.surface_get_material(j) as StandardMaterial3D
            if mat!=null and not mat in matlist:
                matlist.append(mat)
                if mat.albedo_texture==null:mat.albedo_color=Color("958a79")
                print("SHADER ",mat.resource_name," tex=",mat.albedo_texture!=null," normal=",mat.normal_enabled," rough=",mat.roughness_texture!=null," metal=",mat.metallic_texture!=null)
    print("TOTAL ",meshes.size()," ",bbox)
    if meshes.is_empty():
        quit(2)
        return
    center=bbox.get_center()
    height=bbox.size.y
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.far=9
    cam.near=.04
    cam.environment=env
    scene.add_child(cam)
    cam.current=true
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("222728")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("ccd9e5")
    env.ambient_light_energy=.52
    env.ssao_enabled=true
    env.ssao_radius=.088
    env.ssao_intensity=2.35
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure=.83
    lamp(Vector3(3,3.8,-3.6),"ffe8ce",1.15)
    lamp(Vector3(3.2,.73,3.9),"d7e3ff",.56)
    lamp(Vector3(-2.2,2.1,1.92),"ecedeb",1.15)
    var clay=StandardMaterial3D.new()
    clay.albedo_color=Color("c4b8a7")
    clay.roughness=.91
    clay.cull_mode=BaseMaterial3D.CULL_DISABLED
    for m in meshes:
        m.material_override=clay
    var upper=center
    env.ssao_radius=.026*height
    await view("clay",23,4,.30,.375)
    for k in [1,-1]:
        var endpoint=Vector3.ZERO
        var max_d=-1.
        for m in meshes:
            for j in m.mesh.get_surface_count():
                var v=m.mesh.surface_get_arrays(j)[Mesh.ARRAY_VERTEX]
                for point in v:
                    var p=m.global_transform*point
                    var d=(p.z-upper.z)*k
                    if p.y>upper.y-height*.23 and p.y<upper.y+height*.14 and d>max_d:
                        max_d=d
                        endpoint=p
        center=Vector3(endpoint.x,upper.y-height*.026,endpoint.z-.028*k*height)
        await view("hand_a" if k==1 else "hand_b",k*51,6,.233)
    print("STAGE_OK")
    quit()
