extends SceneTree
# Original Valve01 light rig for silver. A second neutral side-light for contrast.
const Capture=preload("res://godot_capture.gd")
var cam:Camera3D
var env:Environment
var lamps=[]
var actors={}
var live=preload("res://tension.gd").new()
var name_tag=""
var player:AnimationPlayer
var data=[]
var folder:String
var sizes={}
var light_set=""
func _initialize():
    start.call_deferred()
func light(eye,power,colour):
    var l=DirectionalLight3D.new()
    root.add_child(l)
    l.light_energy=power
    l.light_color=Color(colour)
    l.position=eye
    l.look_at(Vector3.ZERO,Vector3.UP)
    lamps.append(l)
func lights(mode):
    if mode==light_set:return
    light_set=mode
    for l in lamps:l.free()
    lamps.clear()
    if mode=="sweep":
        env.ambient_light_color=Color("#d4e4eb")
        env.ambient_light_energy=.31
        light(Vector3(0,1,1),1.25,"#fff1dd")
        light(Vector3(-2,1,-2),.48,"#bbd7df")
    elif mode=="silver":
        env.ambient_light_color=Color("#efebeb")
        env.ambient_light_energy=.40
        light(Vector3(-2,4,2.4),1.38,"#ffe6d2")
        light(Vector3(2.8,1.9,-2),1.5,"#ffd6aa")
        light(Vector3(1,.2,2),.28,"#c2defd")
    else:
        env.ambient_light_color=Color("#ccd9e6")
        env.ambient_light_energy=.31
        light(Vector3(3.2,3.8,1.35),1.27,"#f8f6ea")
        light(Vector3(-1.6,1.05,-2.05),1.15,"#aed2ed")
        light(Vector3(-2.2,-.37,1.7),.19,"#ffd5ba")
        lamps[0].shadow_enabled=true
        lamps[0].directional_shadow_max_distance=12.
        lamps[0].shadow_normal_bias=.34
        lamps[0].shadow_bias=.018
func switch_actor(key):
    if name_tag==key:return
    name_tag=key
    for k in actors:actors[k].visible=k==key
    player=actors[key].find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
func pose(clip,tick):
    player.play(clip)
    player.seek(tick/60.,true)
    player.advance(0)
    if name_tag=="C":live.update()
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    return root.get_texture().get_image()
func set_camera(job):
    var focus=Vector3(job.target[0],job.target[1],job.target[2])
    var a=deg_to_rad(job.az)
    var e=deg_to_rad(job.el)
    cam.size=job.span
    cam.v_offset=0.
    cam.position=focus+6.*Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))
    cam.look_at(focus,Vector3.UP)
    if job.has("height"):
        var h=int(job.height)
        switch_actor("O")
        if not sizes.has(h):
            for i in 12:
                var img=await pose("Idle",0)
                var rect=img.get_used_rect()
                if rect.size.y==h:break
                cam.size*=lerpf(1.,float(rect.size.y)/h,1. if i<2 else .5)
                if i>=3:cam.v_offset=cam.size/root.size.y*(.25 if i%2 else -.25)
            sizes[h]=[cam.size,cam.v_offset]
        cam.size=sizes[h][0]
        cam.v_offset=sizes[h][1]
func take(job,key,tick):
    switch_actor(key)
    var sample=tick
    if job.light=="sweep":
        sample=80
        var theta=TAU*tick/240.
        var az=deg_to_rad(24.-96.*cos(theta))
        var el=deg_to_rad(29.+19.*sin(theta))
        lamps[0].position=Vector3(sin(az)*cos(el),sin(el),cos(az)*cos(el))
        lamps[0].look_at(Vector3.ZERO,Vector3.UP)
    var img=await pose(job.clip,sample)
    var file="%s-%s-%03d"%[job.id,key,tick]
    var path=folder.path_join(file+".png")
    var cond={"light":light_set,"exposure":1,"post":"off","warmup":2,"lod":0,"clip":job.clip,"msaa":4,"anisotropic":16}
    if job.light=="sweep":
        cond["key_position"]=Capture.coords(lamps[0].position)
        cond["light_frame"]=tick
    var snap=Capture.snapshot(cam,"SpitterLook01",file,sample,sample/60.,cond,["Spitter"])
    if not Capture.save(path,img,snap):
        push_error("Could not save "+file)
        quit(3)
        return
    var rect=img.get_used_rect()
    var readings=live.last.duplicate(true) if key=="C" else []
    data.append([file,[rect.position.x,rect.position.y,rect.size.x,rect.size.y],readings])
func start():
    folder=OS.get_cmdline_user_args()[0]
    var jobs=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("jobs.json")))
    root.transparent_bg=true
    root.msaa_3d=Viewport.MSAA_4X
    cam=Camera3D.new()
    cam.name='M6'
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.near=.04
    cam.far=25.
    env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color(0,0,0,0)
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    cam.environment=env
    root.add_child(cam)
    cam.current=true
    for key in ["O","A","B","C"]:
        var animal=load("res://%s/Spitter.glb"%["B" if key=="C" else key]).instantiate()
        root.add_child(animal)
        animal.visible=false
        actors[key]=animal
        for mesh in animal.find_children("*","MeshInstance3D",true,false):
            mesh.mesh.surface_get_material(0).texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    live.attach(actors.C,load("res://Wrinkle.png"))
    for job in jobs:
        lights(job.light)
        await set_camera(job)
        for key in job.keys_list:
            for tick in job.ticks:await take(job,key,int(tick))
    var file=FileAccess.open(folder.path_join('report.json'),FileAccess.WRITE)
    file.store_string(JSON.stringify({"data":data,"sizes":sizes},"  ",false,true))
    file.close()
    print("CAPTURE OK ",data.size())
    for k in actors:actors[k].free()
    quit()