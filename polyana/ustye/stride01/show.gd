extends SceneTree
# Movie and stills of the actual Godot imports. Local x/z/yaw live on the carrier only.
var scene=Node3D.new()
var holder=Node3D.new()
var actor
var library
var sk
var player
var camera=Camera3D.new()
var ground=MeshInstance3D.new()
var env=Environment.new()
var sun=DirectionalLight3D.new()
var bounce=DirectionalLight3D.new()
var rim=DirectionalLight3D.new()
var strap=MeshInstance3D.new()
var tag=""
var clip=""
var material=""
var light=""
var mask=StandardMaterial3D.new()
var current
var hud=Control.new()
var title
var index_label
var action
var meter
var bar
var sleeve
var hint
var destination
var frames=0
var recorded=[]
var stamp=0

func _initialize():
    go.call_deferred()

func rect(x,y,w,h,c):
    var r=ColorRect.new()
    r.position=Vector2(x,y)
    r.size=Vector2(w,h)
    r.color=Color(c)
    hud.add_child(r)
    return r

func text(x,y,w,h,sz,tint,right=false):
    var n=Label.new()
    hud.add_child(n)
    n.position=Vector2(x,y)
    n.size=Vector2(w,h)
    n.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    n.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT if right else HORIZONTAL_ALIGNMENT_LEFT
    n.add_theme_font_size_override("font_size",sz)
    n.add_theme_color_override("font_color",Color(tint))
    return n

func setup():
    root.content_scale_mode=Window.CONTENT_SCALE_MODE_DISABLED
    root.msaa_3d=Viewport.MSAA_4X
    root.add_child(scene)
    scene.add_child(holder)
    scene.add_child(camera)
    camera.current=true
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.far=80.
    camera.near=.04
    camera.environment=env
    env.background_mode=Environment.BG_COLOR
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
    env.tonemap_white=5.
    for l in [sun,bounce,rim]:scene.add_child(l)
    sun.position=Vector3(-4.65,4.7,2.52)
    bounce.position=Vector3(3.,1.4,3.6)
    rim.position=Vector3(1.3,2.,-3.)
    for l in [sun,bounce,rim]:l.look_at(Vector3.ZERO)
    sun.shadow_enabled=true
    sun.shadow_bias=.015
    sun.shadow_normal_bias=.55
    sun.shadow_opacity=.78
    sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    sun.directional_shadow_max_distance=36.
    sun.shadow_blur=1.5
    scene.add_child(ground)
    ground.mesh=PlaneMesh.new()
    ground.mesh.size=Vector2(120,120)
    ground.position.y=-.0002
    var g=ShaderMaterial.new()
    g.shader=preload("res://stone.gdshader")
    ground.material_override=g
    ground.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    mask.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    mask.albedo_color=Color.WHITE
    scene.add_child(strap)
    var box=BoxMesh.new()
    box.size=Vector3(.036,.008,.20)
    strap.mesh=box
    var leather=ShaderMaterial.new()
    leather.shader=preload("res://strap.gdshader")
    strap.material_override=leather
    root.add_child(hud)
    rect(0,0,1920,106,"0d1a1ff7")
    rect(0,106,1920,1,"486068")
    rect(0,974,1920,106,"0d1a1ff7")
    rect(0,973,1920,1,"486068")
    rect(52,26,4,54,"e4ac6a")
    title=text(81,11,1010,80,40,"f5efdf")
    index_label=text(1120,12,744,80,23,"f0bf80",true)
    action=text(53,982,660,84,31,"ffd092")
    hint=text(730,986,880,76,23,"c2d8d6",true)
    meter=text(1635,986,230,76,22,"99cebd",true)
    bar=rect(0,1074,1,6,"e5ac65")

func load_form(key):
    if tag==key:return
    if actor:actor.free()
    current=library[key]
    tag=key
    holder.scale=Vector3.ONE*float(current.scale)
    actor=load("res://"+key+".glb").instantiate()
    holder.add_child(actor)
    sk=actor.find_children("*","MeshInstance3D",true,false)[0]
    sk.extra_cull_margin=6.
    player=actor.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    clip=""
    light=""
    title.text=current.title+"    /    "+current.tag
    index_label.text="ДОЛЯ ИСКАТЕЛЯ      •      КОСОХОДЫ     /     0"+key.right(1)

func lights(mode):
    if mode==light:return
    light=mode
    var warm=mode=="fire"
    sun.visible=mode!="mask"
    rim.visible=sun.visible
    bounce.visible=sun.visible
    ground.visible=sun.visible
    sk.material_override=mask if not sun.visible else null
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC if sun.visible else Environment.TONE_MAPPER_LINEAR
    env.background_color=Color("15222b") if sun.visible else Color.BLACK
    env.ambient_light_color=Color("d4e4fb") if not warm else Color("b9cced")
    env.ambient_light_energy=.29 if not warm else .25
    sun.light_color=Color("fff0da") if not warm else Color("ffb664")
    sun.light_energy=1.47 if not warm else 1.91
    bounce.light_color=Color("d5e0ff") if not warm else Color("ffd8a8")
    bounce.light_energy=.29 if not warm else .25
    rim.light_color=Color("fff0cd") if not warm else Color("a6cafe")
    rim.light_energy=.73 if not warm else .74

func pose(role,tick,origin):
    var m=current.moves[role]
    var f=clampi(tick,0,int(m.ticks))
    if clip!=m.name:
        clip=m.name
        assert(player.has_animation(clip))
        player.play(clip,0.)
    var p=m.root[f]
    holder.position=Vector3(origin[0],0.,origin[1])*float(current.scale)
    holder.rotation.y=origin[2]
    actor.position=Vector3(p[0],0.,p[1])
    actor.rotation.y=p[2]
    player.seek(f/120.,true)
    player.advance(0.)
    strap.visible=m.has("strap") and f>=m.visible[0] and f<=m.visible[1] and light!="mask"
    if strap.visible:
        var q=m.strap[f]
        strap.global_transform=actor.global_transform*Transform3D(Basis(Quaternion(q[3],q[4],q[5],q[6]).normalized()),Vector3(q[0],q[1],q[2]))
    ground.material_override.set_shader_parameter("sink",tag=="K03" and role in ["Bury","Strain","Free","Sink"])
    ground.material_override.set_shader_parameter("aim",actor.global_transform*Vector3(-.6,0,1.47))
    ground.material_override.set_shader_parameter("center",actor.global_position)
    action.text=m.label
    meter.text=("%.2f / %.2f с"%[f/120.,m.ticks/120.]).replace(".",",")

func look(span,az,el,focus=null):
    var v=current.view
    var target=Vector3(0,v[2],v[3]) if focus==null else Vector3(focus[0],focus[1],focus[2])
    var center=actor.global_position+target
    camera.size=span
    var a=deg_to_rad(az)
    var e=deg_to_rad(el)
    camera.position=center+Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))*12.
    camera.look_at(center)

func go():
    var args=OS.get_cmdline_user_args()
    var jobs=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    destination=args[1]
    library={}
    for model in JSON.parse_string(FileAccess.get_file_as_string("res://program.json")):library[model.key]=model
    setup()
    var movie=args.size()>2
    hud.visible=movie
    var out:FileAccess
    if movie:out=FileAccess.open(args[2],FileAccess.WRITE)
    for task in jobs:
        var change=tag!=task.key
        load_form(task.key)
        lights(task.light)
        var count=int(task.count)
        hint.text=task.get("note","")
        for i in count:
            var u=i/float(count)
            var tick=int(task.frame)+i*int(task.get("step",0))
            pose(task.role,tick,task.get("base",[0.,0.,0.]))
            look(task.span,task.az+task.get("arc",0.)*u,task.el,task.get("focus"))
            bar.size.x=1920.*u
            for j in (5 if change else (1 if movie else 2)):await RenderingServer.frame_post_draw
            var img=root.get_texture().get_image()
            if movie:
                img.convert(Image.FORMAT_RGB8)
                out.store_buffer(img.get_data())
            else:
                if task.has("crop"):
                    var s=Vector2i(task.crop[0],task.crop[1])
                    img=img.get_region(Rect2((img.get_size()-s)/2,s))
                assert(img.save_png(destination.path_join(task.file+".png"))==OK)
            frames+=1
    if movie:out.close()
    print("STRIDE VIEW ",frames)
    quit()
