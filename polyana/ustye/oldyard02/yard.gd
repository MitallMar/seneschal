extends Node3D
const TITLES = ["Кузница", "Постоялый двор", "Весовая", "Все три здания"]
const MODELS = [
 ["states/forge_foot","states/forge_posts","states/forge_rafters","states/forge_building","states/forge_start","states/forge_repair","forge","states/forge_ruin"],
 ["states/inn_start","inn"],["scales"],["all"]]
const NOTES = [
 ["Основание","Каркас","Стропила","Кровля","Один горн","Точильня","Закалка","Запустение"],
 ["Трактир","Комнаты наверху"],["Аркада и звонница"],["Улица"]]
var selected := 0
var choices := [6,1,0,0]
var home:String
var orbit := -.48
var height_angle := .32
var distance := 25.0
var focus := Vector3.ZERO
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var render_env:=Environment.new()
var pool:Dictionary={}
var shared:Dictionary={}
var original:=false
var compare:Button
var available:=false
var sets:Array[Node3D]=[]
var person:Node3D
var ui:=CanvasLayer.new()
var count_label:=Label.new()
var tabs:=HBoxContainer.new()
var options:=HBoxContainer.new()
var all_buttons:Array[Button]=[]
var stats:Dictionary={}
var active_model:Node3D
var selected_path:String
var day:=true
var inspection:=false
var path_label:=Label.new()

func _ready():
    home=ProjectSettings.globalize_path("res://").get_base_dir() if OS.has_feature("editor") else OS.get_executable_path().get_base_dir()
    if OS.has_feature("editor"):
        home=ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir()
    available=FileAccess.file_exists(home+"/../OldYard01/models/forge.glb")
    inspection="--audit" in OS.get_cmdline_user_args()
    camera.fov=36.5
    camera.near=.04
    camera.far=240
    add_child(camera)
    camera.current=true
    var world:=WorldEnvironment.new()
    world.environment=render_env
    add_child(world)
    render_env.background_mode=Environment.BG_COLOR
    render_env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    render_env.tonemap_mode=Environment.TONE_MAPPER_ACES
    render_env.ssao_enabled=true
    render_env.ssao_radius=1.2
    render_env.ssao_intensity=2.2
    render_env.fog_enabled=true
    render_env.fog_light_color=Color("abb2b5")
    render_env.fog_depth_curve=1.36
    render_env.fog_depth_begin=29.0
    render_env.fog_depth_end=93.0
    render_env.fog_mode=Environment.FOG_MODE_DEPTH
    render_env.fog_density=.81
    render_env.fog_sky_affect=.8
    add_child(sun)
    sun.rotation_degrees=Vector3(-52,-34,0)
    sun.shadow_enabled=true
    sun.directional_shadow_max_distance=114
    sun.shadow_bias=.065
    sun.shadow_normal_bias=.63
    sun.light_angular_distance=.0
    var plane:=PlaneMesh.new()
    plane.size=Vector2(320,320)
    var ground:=MeshInstance3D.new()
    ground.mesh=plane
    var soil:=StandardMaterial3D.new()
    var soil_image:=Image.load_from_file(home+"/source/mud.jpg")
    soil_image.generate_mipmaps()
    soil.albedo_texture=ImageTexture.create_from_image(soil_image)
    soil.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    soil.albedo_color=Color("5d5549")
    soil.uv1_scale=Vector3(70,70,70)
    soil.roughness=.85
    ground.material_override=soil
    ground.position.y=-.008
    add_child(ground)
    var rng:=RandomNumberGenerator.new()
    rng.seed=1771
    var rockmat:=StandardMaterial3D.new()
    rockmat.albedo_color=Color("4a4640")
    rockmat.roughness=.93
    for i in 8:
        var rock:=load_glb("source/rim"+str(i))
        for mesh in rock.find_children("*","MeshInstance3D",true,false):mesh.material_override=rockmat
        for j in 9:
            var other:=rock.duplicate() as Node3D
            var a:float=TAU*(i+j*8)/72.
            var size:=rng.randf_range(.66,2.7)
            add_child(other)
            other.position=Vector3(sin(a)*rng.randf_range(42,59),-.64,cos(a)*rng.randf_range(32,45))
            other.rotation.y=rng.randf_range(0,6.28)
            other.scale=Vector3(size,size*.85,size)
        rock.free()
    var leaves:=StandardMaterial3D.new()
    leaves.albedo_color=Color("2e3934")
    leaves.cull_mode=BaseMaterial3D.CULL_DISABLED
    var bark:=StandardMaterial3D.new()
    bark.albedo_color=Color("413631")
    for i in [0,2]:
        var prefab:=load_glb("source/tree"+str(i))
        var source:MeshInstance3D=prefab.find_children("*","MeshInstance3D",true,false)[0]
        var forest:=MultiMesh.new()
        forest.transform_format=MultiMesh.TRANSFORM_3D
        forest.mesh=source.mesh
        for j in source.mesh.get_surface_count():
            forest.mesh.surface_set_material(j,bark if j==0 else leaves)
        forest.instance_count=46 if i==0 else 24
        for j in forest.instance_count:
            var a:float=TAU*(j+rng.randf_range(-.41,.4))/forest.instance_count
            var point:=Vector3(sin(a)*rng.randf_range(45,76),-.3,cos(a)*rng.randf_range(41,63))
            var basis:=Basis(Vector3.UP,rng.randf_range(0,6.28)).scaled(Vector3(.81,1.19,.81)*rng.randf_range(.62,1.44))
            forest.set_instance_transform(j,Transform3D(basis,point))
        var grove:=MultiMeshInstance3D.new()
        grove.multimesh=forest
        add_child(grove)
        prefab.free()
    var debris:=MultiMesh.new()
    debris.transform_format=MultiMesh.TRANSFORM_3D
    var pebble:=SphereMesh.new()
    pebble.radial_segments=5
    pebble.rings=2
    pebble.material=rockmat
    debris.mesh=pebble
    debris.instance_count=2208
    for i in debris.instance_count:
        var a:=rng.randf_range(0,6.28)
        var rad:=rng.randf_range(6,39)
        var size:=rng.randf_range(.039,.282)
        debris.set_instance_transform(i,Transform3D(Basis(Vector3.UP,a).scaled(Vector3(size,size*.68,size*.82)),Vector3(sin(a)*rad,-.021,cos(a)*rad)))
    var flint:=MultiMeshInstance3D.new()
    flint.multimesh=debris
    add_child(flint)
    person=load_glb("source/walker")
    add_child(person)
    person.rotation.y=3.0
    add_child(ui)
    create_ui()
    lighting()
    choose(0)
    if inspection:call_deferred("audit")

func load_glb(path:String)->Node3D:
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    var filename:=home+"/"+path+".glb"
    if path.begins_with("models/") and not "--individual" in OS.get_cmdline_user_args():
        var packed:=home+"/shared/"+path.get_file()+".gltf"
        if FileAccess.file_exists(packed):filename=packed
    var err:=doc.append_from_file(filename,state)
    if err!=OK:
        push_error(path+" "+error_string(err))
        get_tree().quit(2)
        return Node3D.new()
    var generated:=doc.generate_scene(state) as Node3D
    var cache:Dictionary={}
    for o in generated.find_children("*","MeshInstance3D",true,false):
        var obj:Mesh=o.mesh
        for i in obj.get_surface_count():
            var shader:=obj.surface_get_material(i) as StandardMaterial3D
            if not shader:continue
            if path.contains("models/") and shader.resource_name!="":
                var id:=("old:" if original else "new:")+shader.resource_name
                if shared.has(id):
                    obj.surface_set_material(i,shared[id])
                    continue
                shared[id]=shader
            shader.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            for key in ["albedo_texture","normal_texture","roughness_texture","metallic_texture"]:
                var texture:Texture2D=shader.get(key)
                if texture==null:continue
                if not cache.has(texture):
                    var data:=texture.get_image()
                    if data.is_compressed():data.decompress()
                    if not data.has_mipmaps():data.generate_mipmaps()
                    cache[texture]=ImageTexture.create_from_image(data)
                shader.set(key,cache[texture])
    return generated

func get_house(path:String)->Node3D:
    var id:=("old:" if original else "new:")+path
    if pool.has(id):return pool[id]
    var obj:=load_glb(("../OldYard01/" if original else "")+"models/"+path)
    pool[id]=obj
    add_child(obj)
    var tris:=0
    var draws:=0
    for o in obj.find_children("*","MeshInstance3D",true,false):
        var m:Mesh=o.mesh
        for i in m.get_surface_count():
            assert(m.surface_get_material(i)!=null)
            var arr=m.surface_get_arrays(i)
            assert(arr[Mesh.ARRAY_TEX_UV]!=null and arr[Mesh.ARRAY_COLOR]!=null)
            tris+=int(arr[Mesh.ARRAY_INDEX].size()/3.0)
            draws+=1
    stats[path]=[tris,draws]
    if path.get_file()=="forge" or path.ends_with("_start") and path.contains("forge") or path.ends_with("repair"):
        glow(obj,Vector3(-2.27,1.63,1.19),2.65)
        glow(obj,Vector3(-.12,2.23,3.54),.85)
        if path=="forge":glow(obj,Vector3(-5.65,.83,.94),1.04)
    elif path.contains("inn"):
        for x in [2.41,4.87]:glow(obj,Vector3(x,2.06,5.47),1.51)
        if path=="inn":glow(obj,Vector3(-3.9,2.27,5.93),1.35)
    elif path=="scales":
        for x in [-2.34,5.27]:glow(obj,Vector3(x,2.48,4.18),1.56)
    print("MESH ",path," tris=",tris," surfaces=",draws)
    return obj

func glow(obj:Node3D,at:Vector3,strength:float):
    var l:=OmniLight3D.new()
    l.light_color=Color("ff973f")
    l.light_energy=strength*.51
    l.omni_range=3.17
    obj.add_child(l)
    l.position=at

func lighting():
    sun.light_color=Color("fff1db") if day else Color("8ba3dc")
    sun.light_energy=.84 if day else .195
    render_env.background_color=Color("687378") if day else Color("27333d")
    render_env.ambient_light_color=Color("c4d2e2") if day else Color("7a92b1")
    render_env.ambient_light_energy=.76 if day else .4
    render_env.fog_light_energy=.235 if day else .061
    render_env.tonemap_exposure=.87 if day else 1.04

func pivot():
    orbit=[-.49,-.41,.4,-.23][selected]
    height_angle=[.29,.29,.26,.56][selected]
    distance=[26.7,33.2,34.3,59.7][selected]
    focus=[Vector3(.72,3.13,0),Vector3(-1.28,4.19,.67),Vector3(-.38,5.93,.3),Vector3(0,3.75,.3)][selected]
    update_camera()

func update_camera():
    camera.position=focus+Vector3(sin(orbit)*cos(height_angle),sin(height_angle),cos(orbit)*cos(height_angle))*distance
    camera.position.y=maxf(.45,camera.position.y)
    camera.look_at(focus)

func choose(i:int):
    selected=i
    render_env.fog_depth_begin=59.0 if i==3 else 32.0
    render_env.fog_depth_end=130.0 if i==3 else 93.0
    for j in all_buttons.size():all_buttons[j].button_pressed=j==i
    for old in options.get_children():
        options.remove_child(old)
        old.queue_free()
    if NOTES[i].size()>1:
        for j in NOTES[i].size():
            var b:=btn(NOTES[i][j],options,true)
            b.pressed.connect(apply_step.bind(j))
    apply_step(choices[i])
    pivot()

func apply_step(i:int):
    choices[selected]=i
    for o in sets:o.visible=false
    sets.clear()
    selected_path=MODELS[selected][i]
    var list:Array=[selected_path] if selected!=3 else ["forge","inn","scales"]
    var triangles:int=0
    for j in list.size():
        active_model=get_house(list[j])
        active_model.position.x=(j-1)*21 if selected==3 else 0
        active_model.visible=true
        sets.append(active_model)
        triangles+=stats[list[j]][0]
    person.position=[Vector3(1.3,0,5.78),Vector3(.46,0,7.85),Vector3(2.93,0,7.22),Vector3(-9,0,8.6)][selected]
    for j in options.get_child_count():options.get_child(j).button_pressed=j==i
    path_label.text=("01   /   " if original else "02   /   ")+TITLES[selected].to_upper()
    count_label.text=String.num_int64(triangles)+" треуг.    ·    Рост 1,75 м"
    options.reset_size()

func btn(title:String,target:Control,toggle=false)->Button:
    var b:=Button.new()
    b.text=title
    b.toggle_mode=toggle
    b.focus_mode=Control.FOCUS_NONE
    b.add_theme_font_size_override("font_size",17)
    b.add_theme_color_override("font_color",Color("e7dfd1"))
    b.add_theme_color_override("font_pressed_color",Color("171f20"))
    b.add_theme_color_override("font_hover_pressed_color",Color("171f20"))
    for s in ["normal","pressed","hover","hover_pressed"]:
        var bg:=StyleBoxFlat.new()
        bg.bg_color=Color("d4b37a") if "pressed" in s else (Color("3b4341") if s=="hover" else Color("172023ed"))
        bg.set_corner_radius_all(3)
        bg.content_margin_left=15
        bg.content_margin_right=15
        bg.content_margin_top=10
        bg.content_margin_bottom=10
        b.add_theme_stylebox_override(s,bg)
    target.add_child(b)
    return b

func create_ui():
    var band:=ColorRect.new()
    band.color=Color("101a1edb")
    band.size=Vector2(1440,73)
    band.mouse_filter=Control.MOUSE_FILTER_IGNORE
    ui.add_child(band)
    ui.add_child(tabs)
    tabs.position=Vector2(17,14)
    for i in TITLES.size():
        var b:=btn(TITLES[i],tabs,true)
        all_buttons.append(b)
        b.pressed.connect(choose.bind(i))

    var cmp:=HBoxContainer.new()
    ui.add_child(cmp)
    cmp.position=Vector2(697,14)
    compare=btn("02   Новые материалы   ⇄",cmp)
    compare.disabled=!available
    compare.pressed.connect(swap_version)
    var act:=HBoxContainer.new()
    ui.add_child(act)
    act.position=Vector2(1007,14)
    var night:=btn("Сумерки",act,true)
    night.toggled.connect(func(v):day=!v;lighting())
    var walker:=btn("Искатель",act,true)
    walker.button_pressed=true
    walker.toggled.connect(func(v):person.visible=v)
    btn("Камера",act).pressed.connect(pivot)
    btn("Выход",act).pressed.connect(func():get_tree().quit())
    ui.add_child(options)
    options.position=Vector2(21,745)
    var lower:=ColorRect.new()
    lower.color=Color("101a1ee0")
    lower.position=Vector2(0,804)
    lower.size=Vector2(1440,60)
    lower.mouse_filter=Control.MOUSE_FILTER_IGNORE
    ui.add_child(lower)
    for ob in [path_label,count_label]:
        ob.add_theme_font_size_override("font_size",16)
        ob.add_theme_color_override("font_color",Color("e4c695"))
        ui.add_child(ob)
    path_label.position=Vector2(23,824)
    count_label.position=Vector2(1124,824)
    var tip:=Label.new()
    tip.text="ЛКМ  поворот     ПКМ  сдвиг     Колесо  масштаб     ← →  этап     Tab  сравнить     H  меню"
    tip.position=Vector2(358,824)
    ui.add_child(tip)

func swap_version():
    if not available:return
    var prev:=stats.duplicate(true)
    original=!original
    compare.text="01   Исходные материалы   ⇄" if original else "02   Новые материалы   ⇄"
    apply_step(choices[selected])
    for key in prev:
        if stats[key][0]!=prev[key][0]:
            push_error("Geometry changed "+key)
            get_tree().quit(5)

func _unhandled_input(e):
    if e is InputEventKey and e.pressed and not e.echo:
        if e.keycode in [KEY_1,KEY_2,KEY_3,KEY_4]:choose(e.keycode-KEY_1)
        if e.keycode in [KEY_LEFT,KEY_RIGHT]:apply_step(posmod(choices[selected]+(1 if e.keycode==KEY_RIGHT else -1),MODELS[selected].size()))
        if e.keycode in [KEY_TAB,KEY_B]:swap_version()
        if e.keycode==KEY_H:ui.visible=!ui.visible
        if e.keycode==KEY_R:pivot()
        if e.keycode==KEY_ESCAPE:get_tree().quit()
    if e is InputEventMouseMotion:
        if e.button_mask & MOUSE_BUTTON_MASK_LEFT:
            orbit-=e.relative.x*.007
            height_angle=clampf(height_angle+e.relative.y*.006,.027,1.54)
        if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            focus+=(-camera.global_basis.x*e.relative.x+camera.global_basis.y*e.relative.y)*distance*.00079
        update_camera()
    if e is InputEventMouseButton and e.pressed:
        if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            distance=clampf(distance*(.88 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.136),1.7,85.)
            update_camera()

func capture(tag:String):
    for i in range(3):await get_tree().process_frame
    await RenderingServer.frame_post_draw
    var image:=get_viewport().get_texture().get_image()
    var res:=image.save_png(home+"/work/test_"+tag+".png")
    if res!=OK:push_error("capture");get_tree().quit(4)

func tap(b:Button):
    for down in [true,false]:
        var e:=InputEventMouseButton.new()
        e.position=b.get_global_rect().get_center()
        e.button_index=MOUSE_BUTTON_LEFT
        e.pressed=down
        get_viewport().push_input(e,true)
        await get_tree().process_frame
func audit():
    for k in range(6):await get_tree().process_frame
    for i in range(4):
        await tap(all_buttons[i])
        if i!=selected:
            push_error("button failed");get_tree().quit(8);return
        for j in MODELS[i].size():
            if options.get_child_count():await tap(options.get_child(j))
            if selected_path!=MODELS[i][j] or (selected_path!="all" and stats[selected_path][0]<1):
                push_error("state failed");get_tree().quit(7);return
            var cam_before:=camera.transform
            if not available:
                push_error("Missing baseline");get_tree().quit(9);return
            await tap(compare)
            if not original or not camera.transform.is_equal_approx(cam_before):
                push_error("Before state");get_tree().quit(9);return
            if selected_path in ["inn","forge","scales"]:await capture(selected_path+"01")
            await tap(compare)
            if original or not camera.transform.is_equal_approx(cam_before):
                push_error("After state");get_tree().quit(9);return
            print("STATE ",i," ",j," ",selected_path)
            if selected_path in ["inn","forge","scales","all"]:await capture(selected_path)
    choose(0)
    apply_step(6)
    ui.visible=false
    orbit=1.5
    height_angle=.79
    update_camera()
    await capture("reverse")
    day=false
    lighting()
    pivot()
    await capture("dusk")
    print("YARD_CHECK_OK ",pool.size()," files ",shared.size()," shared materials")
    get_tree().quit()
