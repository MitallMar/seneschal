extends SceneTree
# Fixed camera orthographic sample of the actual imported GLB. No upsampling.
var player: AnimationPlayer
var sp: Node3D
var cam: Camera3D
var out: String
var capture=preload("res://godot_capture.gd")
var env: Environment
var skeleton: Skeleton3D
var count=0
var height_data={}
func _initialize():
    start.call_deferred()

func light(eye:Vector3,power:float,colour:Color):
    var l=DirectionalLight3D.new()
    root.add_child(l)
    l.light_energy=power
    l.light_color=colour
    l.position=eye
    l.look_at(Vector3.ZERO,Vector3.UP)

func position_cam(angle,elevation):
    var a=deg_to_rad(angle)
    var e=deg_to_rad(elevation)
    var target=Vector3(0.,.70,.03)
    cam.position=target+6.*Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))
    cam.look_at(target,Vector3.UP)

func show_pose(clip,tick):
    player.play(clip)
    player.seek(tick/60.,true)
    player.advance(0)
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    return root.get_texture().get_image()

func capture_frame(clip,tick,file,save_meta=true):
    var img=await show_pose(clip,tick)
    var path=out.path_join(file+'.png')
    if save_meta:
        var meta=capture.snapshot(cam,"M6-2",file,tick,tick/60.,
            {"light":"silver","exposure":1,"post":"off","warmup":2,"lod":0,"clip":clip},["Spitter"])
        if not capture.save(path,img,meta):push_error("Invalid capture"); quit(4)
    else:
        if img.save_png(path)!=OK:push_error("Invalid still"); quit(5)
    count+=1
    return img.get_used_rect()
func start():
    var args=OS.get_cmdline_user_args()
    out=args[0]
    root.transparent_bg=true
    root.msaa_3d=Viewport.MSAA_4X
    cam=Camera3D.new()
    cam.name='M6'
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=2.2
    cam.near=.04
    cam.far=25.
    env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color(0,0,0,0)
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#efebeb")
    env.ambient_light_energy=.40
    cam.environment=env
    root.add_child(cam)
    cam.current=true
    light(Vector3(-2,4,2.4),1.38,Color("#ffe6d2"))
    light(Vector3(2.8,1.9,-2),1.5,Color("#ffd6aa"))
    light(Vector3(1,.2,2),.28,Color("#c2defd"))
    sp=load("res://Spitter.glb").instantiate()
    root.add_child(sp)
    skeleton=sp.find_children("*","Skeleton3D",true,false)[0]
    player=sp.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    position_cam(38,19)
    for i in 4:await RenderingServer.frame_post_draw
    if args[1]=='detail':
        cam.size=1.98
        await capture_frame("Idle",0,"rest")
        await capture_frame("Spit",90,"ready")
        await capture_frame("Spit",108,"squeeze")
        position_cam(26,49)
        await capture_frame("Idle",0,"high")
        await capture_frame("SpitRight",91,"right")
    else:
        position_cam(34,49)
        for h in [150,200,250,300]:
            cam.size=2.95
            cam.v_offset=0.
            for i in range(9):
                if args[1]=='locked':
                    var values={150:3.622993230819702,200:2.7059643268585205,250:2.1636927127838135,300:1.802489161491394}
                    cam.size=values[h]
                    if h==250:cam.v_offset=-.25*cam.size/root.size.y
                    break
                var pic=await show_pose("Idle",0)
                var rect=pic.get_used_rect()
                if rect.size.y==h:break
                cam.size*=lerpf(1.,float(rect.size.y)/h,1. if i<2 else .5)
                if i>=3:cam.v_offset=cam.size/root.size.y*(.25 if i%2 else -.25)
            var idle=await capture_frame("Idle",0,str(h)+"-rest")
            height_data[h]=[cam.size,idle.size.y]
            for f in [75,90,98,105,124,159,215]:
                var r=await capture_frame("Spit",f,str(h)+"-phase-"+str(f))
                height_data[h].append(r.size.y)
            if args[1]=='movie':
                for f in 216:await capture_frame("Spit",f,"%s-%03d"%[h,f],false)
        var file=FileAccess.open(out.path_join('pixels.json'),FileAccess.WRITE)
        file.store_string(JSON.stringify(height_data,"  ",false,true))
        file.close()
    print("PLATES OK")
    sp.free()
    quit()
