extends Node3D
# A separate study viewer. Orbit, follow the proven path, or walk the sampled floors.
const VIEWS=["Vista","Threshold","Watch","Stairs","Crypt","Vault","Gate","Tablet","Reverse","Plan","LeftSocket","Wear"]
const LABELS=["Панорама","Вход","Дозор","Лестница","Провал","Галерея","Врата","Знак","Обратно","План","Гнездо","Ступени"]
const WALKS=["gate","below","wall","keep","guard"]
const PLACES=["К вратам","Вниз под своды","На верх башни","В круглый дозор","К караульной"]
var home:String
var records:Dictionary
var grid:PackedByteArray
var camera:=Camera3D.new()
var env:=Environment.new()
var lamps:Array[OmniLight3D]=[]
var hand:OmniLight3D
var party:Node3D
var end_wall:Array[Node3D]=[]
var overhead:Array[Node3D]=[]
var fire:Array[Node3D]=[]
var audit:=false
var qa_dir:String
var gui:=CanvasLayer.new()
var menu:=OptionButton.new()
var info:=Label.new()
var sub:=Label.new()
var runner:Button
var progress:=HSlider.new()
var choices:Array[Button]=[]
var view:=0
var mode:="orbit"
var tick:=0.0
var elapsed:=0.0
var running:=false
var orbit:=0.0
var rise:=0.0
var radius:=15.0
var center:=Vector3.ZERO
var floor_pos:=Vector3.ZERO
var show_team:=true
var total_tris:=0
var total_surfaces:=0
var site_tris:=0
var placed:=0
var variants:=0
func vec(a:Array)->Vector3:
    return Vector3(a[0],a[1],a[2])
func read_mesh(file:String)->Node3D:
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    var error:=doc.append_from_file(home+"/Models/"+file+".glb",state)
    if error!=OK:
        push_error("Could not read "+file)
        get_tree().quit(4)
        return Node3D.new()
    var root:=doc.generate_scene(state) as Node3D
    var cache:Dictionary={}
    var seen:Dictionary={}
    var patches:Dictionary={}
    for o:MeshInstance3D in root.find_children("*","MeshInstance3D",true,false):
        var obj:Mesh=o.mesh
        if file=="Redoubt" and o.name.contains("Q"):
            if not patches.has(obj):patches[obj]=[]
            patches[obj].append(o)
        if o.name.begins_with("24 "):end_wall.append(o)
        if o.name.begins_with("23 ") or o.name.begins_with("18 "):overhead.append(o)
        if o.name.begins_with("94 "):
            fire.append(o)
            o.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        for i in obj.get_surface_count():
            total_surfaces+=1
            total_tris+=int(obj.surface_get_array_index_len(i)/3.0)
            var shader:=obj.surface_get_material(i) as StandardMaterial3D
            if not shader or seen.has(shader):continue
            seen[shader]=true
            shader.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            if o.name.contains("water"):
                shader.metallic=.32
                shader.roughness=.37
            for key in ["albedo_texture","normal_texture","roughness_texture"]:
                var texture:Texture2D=shader.get(key)
                if texture==null:continue
                if not cache.has(texture):
                    var data:=texture.get_image()
                    if data.is_compressed():data.decompress()
                    if not data.has_mipmaps():data.generate_mipmaps()
                    cache[texture]=ImageTexture.create_from_image(data)
                shader.set(key,cache[texture])
    # Each immutable mesh/material pair is uploaded once. Placements retain the same basis.
    for model:Mesh in patches:
        var items:Array=patches[model]
        var instance:=MultiMeshInstance3D.new()
        var mm:=MultiMesh.new()
        mm.transform_format=MultiMesh.TRANSFORM_3D
        mm.mesh=model
        mm.instance_count=items.size()
        for i in items.size():
            mm.set_instance_transform(i,items[i].transform)
            items[i].free()
        instance.multimesh=mm
        root.add_child(instance)
        placed+=items.size();variants+=1
    add_child(root)
    return root
func lamp(at:Vector3,c:Color,energy:float,d:float,cast:=true,size:=.25)->OmniLight3D:
    var q:=OmniLight3D.new()
    q.position=at;q.light_color=c;q.light_energy=energy;q.omni_range=d
    q.light_size=size;q.shadow_enabled=cast;q.shadow_bias=.046;q.shadow_normal_bias=.34
    q.omni_attenuation=1.48
    q.light_specular=.46
    add_child(q)
    return q
func prepare():
    add_child(camera);camera.current=true;camera.near=.042;camera.far=170
    camera.keep_aspect=Camera3D.KEEP_WIDTH
    var world:=WorldEnvironment.new()
    world.environment=env
    add_child(world)
    env.background_mode=Environment.BG_COLOR;env.background_color=Color("111820")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("a5b7d1");env.ambient_light_energy=.29
    env.tonemap_mode=Environment.TONE_MAPPER_ACES;env.tonemap_exposure=1.15
    env.ssao_enabled=true;env.ssao_radius=.77;env.ssao_intensity=3.1
    env.ssao_detail=.72
    env.fog_enabled=true;env.fog_mode=Environment.FOG_MODE_EXPONENTIAL
    env.fog_sky_affect=.015
    env.fog_light_color=Color("657e98");env.fog_light_energy=.55;env.fog_density=.0044
    env.glow_enabled=true;env.glow_intensity=.62;env.glow_hdr_threshold=1.29
    lamp(Vector3(-7,15.2,-16),Color("dae7ff"),56,29,true,1.05)
    lamp(Vector3(7,11.3,-29),Color("b1d6ff"),37,22,true,.81)
    lamp(Vector3(3.2,10.5,-4.1),Color("bacfe4"),24,17,true,.9)
    lamp(Vector3(-10.2,8.1,-13.7),Color("e8f4ff"),9.4,11.2,true,.44)
    lamp(Vector3(1.7,3.8,-19.5),Color("c4d2ec"),5.9,10,true,.35)
    lamp(Vector3(-3.1,10.1,-28.3),Color("cae3ff"),11,12,true,.71)
    lamp(Vector3(-1.6,-1.2,-25.1),Color("9fb9d8"),.72,6,false)
    for pos in records.pitch:
        lamps.append(lamp(vec(pos),Color("ff903a"),4.3,5.3,true,.072))
    hand=lamp(Vector3.ZERO,Color("ffac60"),1.73,6,true,.13)
func _ready():
    home=ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir() if OS.has_feature("editor") else OS.get_executable_path().get_base_dir()
    var args:=OS.get_cmdline_user_args()
    if args.has('--assets'):home=args[args.find('--assets')+1]
    audit=args.has("--audit")
    if audit:
        qa_dir=args[args.find("--audit")+1]
    records=JSON.parse_string(FileAccess.get_file_as_string(home+"/Models/site.json"))
    grid=FileAccess.get_file_as_bytes(home+"/Models/support.bin")
    if records.is_empty() or grid.size()!=241*321*6:
        push_error("Missing companion files");get_tree().quit(5);return
    prepare()
    read_mesh("Redoubt");site_tris=total_tris
    party=read_mesh("Expedition")
    print("GEOMETRY ",site_tris," party ",total_tris-site_tris," surfaces ",total_surfaces," roof ",overhead.size()," end ",end_wall.size())
    print('INSTANCES ',placed,' batches ',variants)
    if placed!=2621 or variants>48 or not end_wall.size() or not overhead.size() or not fire.size() or site_tris<800000:
        push_error("Incomplete transfer");get_tree().quit(7);return
    ui()
    preset(0)
    if audit:
        call_deferred("verify")
func skin(bg:Color,stroke:Color)->StyleBoxFlat:
    var x:=StyleBoxFlat.new();x.bg_color=bg
    x.set_border_width_all(1);x.border_color=stroke;x.set_corner_radius_all(7)
    x.content_margin_left=12;x.content_margin_right=12;x.content_margin_top=8;x.content_margin_bottom=8
    return x
func decorate(b:Button):
    b.focus_mode=Control.FOCUS_NONE
    b.add_theme_stylebox_override("normal",skin(Color("172126eb"),Color("43545a")))
    b.add_theme_stylebox_override("hover",skin(Color("33404a"),Color("bba275")))
    b.add_theme_stylebox_override("pressed",skin(Color("815626"),Color("e9c790")))
    b.add_theme_color_override("font_color",Color("eadbc1"))
    b.add_theme_font_size_override("font_size",16)
func btn(p:Node,t:String,cb:Callable)->Button:
    var b:=Button.new();b.text=t;b.pressed.connect(cb);decorate(b);p.add_child(b);return b
func ui():
    add_child(gui)
    var top:=HBoxContainer.new();gui.add_child(top);top.position=Vector2(24,22)
    top.add_theme_constant_override("separation",6)
    for i in VIEWS.size():choices.append(btn(top,LABELS[i],preset.bind(i)))
    var pad:=PanelContainer.new();gui.add_child(pad)
    pad.add_theme_stylebox_override("panel",skin(Color("0c151bdc"),Color("55524892")))
    pad.set_anchors_preset(Control.PRESET_BOTTOM_LEFT);pad.offset_left=24;pad.offset_top=-152
    var box:=VBoxContainer.new();pad.add_child(box);box.add_theme_constant_override("separation",5)
    info.add_theme_color_override("font_color",Color("f7ce8c"));info.add_theme_font_size_override("font_size",19);box.add_child(info)
    var row:=HBoxContainer.new();box.add_child(row);row.add_theme_constant_override("separation",6)
    for a in PLACES:menu.add_item(a)
    menu.custom_minimum_size.x=204;decorate(menu);row.add_child(menu)
    menu.item_selected.connect(func(_i): start_trip())
    runner=btn(row,"Пройти",toggle_trip)
    progress.custom_minimum_size=Vector2(212,22);progress.max_value=1;progress.step=.001;progress.focus_mode=Control.FOCUS_NONE
    row.add_child(progress);progress.value_changed.connect(scrub)
    btn(row,"Пешком",walk)
    btn(row,"Отряд",toggle_team)
    btn(row,"Обзор",preset.bind(0))
    sub.add_theme_font_size_override("font_size",15);box.add_child(sub)
func preset(i:int):
    view=i;mode="orbit";running=false
    var p:Array=records.shots[VIEWS[view]]
    center=vec(p[1]);var delta:=vec(p[0])-center
    radius=delta.length();rise=asin(delta.y/radius);orbit=atan2(delta.x,delta.z)
    camera.fov=float(p[2])
    if i==0:camera.fov=52
    if view==9:camera.fov=64
    for j in choices.size():choices[j].modulate=Color("fff1b1") if i==j else Color("c2d0db")
    update_view()
func current_path()->Array:
    return records.roads[WALKS[menu.selected]]
func start_trip():
    elapsed=0;mode="trip";running=true;update_view()
func toggle_trip():
    if mode!="trip" or elapsed>=current_path()[-1][0]:
        start_trip()
    else:
        running=not running;update_view()
func toggle_team():
    show_team=not show_team;update_view()
func scrub(v:float):
    mode="trip";running=false;elapsed=v*current_path()[-1][0];update_view()
func along(t:float)->Array:
    var q:=current_path()
    var j:=1
    while j<q.size()-1 and q[j][0]<t:j+=1
    var a:Array=q[j-1];var b:Array=q[j]
    var u:=clampf((t-a[0])/(b[0]-a[0]),0,1)
    return [vec(a.slice(1,4)).lerp(vec(b.slice(1,4)),u),vec(a.slice(4,7)).lerp(vec(b.slice(4,7)),u)]
func walk():
    if mode=="trip":
        var sp:=along(elapsed)
        floor_pos=sp[0]-Vector3.UP*1.61
        var forward:Vector3=(sp[1]-sp[0]).normalized()
        orbit=atan2(forward.x,-forward.z);rise=asin(forward.y)
    else:
        floor_pos=Vector3(-.75,-.69,-1);orbit=.065;rise=.095
    mode="walk";running=false;update_view()
func update_view():
    if not party:return
    var inside:=mode!="orbit"
    if mode=="orbit":
        camera.position=center+Vector3(sin(orbit)*cos(rise),sin(rise),cos(orbit)*cos(rise))*radius
        camera.look_at(center,Vector3.FORWARD if rise>1.564 else Vector3.UP)
        info.text="XV    /    НЕМАЯ ЗАСТАВА     ·     "+LABELS[view]
        sub.text="ЛКМ  поворот     ПКМ  сдвиг     Колесо  масштаб     H  скрыть меню     R  исходный вид"
    elif mode=="trip":
        camera.fov=80
        var sp:=along(elapsed);camera.position=sp[0];camera.look_at(sp[1])
        progress.set_value_no_signal(elapsed/current_path()[-1][0])
        info.text="XV    /    "+PLACES[menu.selected].to_upper()+"     ·     %.1f м"%elapsed
        sub.text="Пробел  пауза     Ползунок  путь     Пешком  продолжить вручную     H  меню     Esc  обзор"
    else:
        camera.fov=81;camera.position=floor_pos+Vector3.UP*1.61
        camera.look_at(camera.position+Vector3(sin(orbit)*cos(rise),sin(rise),-cos(orbit)*cos(rise)))
        info.text="XV    /    ПЕШКОМ     ·     %+.1f м"%floor_pos.y
        sub.text="WASD  движение     ЛКМ  осмотр     Shift  быстрый шаг     Esc  обзор     H  меню"
    runner.text="Пауза" if running else ("Дальше" if mode=="trip" and elapsed<current_path()[-1][0] else "Пройти")
    hand.visible=inside;hand.position=camera.position-camera.global_basis.z*.21+Vector3.DOWN*.21
    party.visible=show_team and not inside
    for q in lamps:q.visible=party.visible
    for o in end_wall:o.visible=camera.position.z<4.4
    for o in overhead:o.visible=camera.position.y<16.8 or (mode=="orbit" and view in [0,8] and camera.position.z>6)
func ground(p:Vector3)->float:
    var x:=roundi((p.x+15)*8)
    var y:=roundi(-p.z*8)
    if x<0 or y<0 or x>=241 or y>=321:return -99
    var best:=-99.0
    for j in 3:
        var value:=grid.decode_s16(2*((j*321+y)*241+x))*.001
        if absf(value-p.y)<minf(.296,absf(best-p.y)):best=value
    return best
func move_by(d:Vector3):
    for step in [d,Vector3(d.x,0,0),Vector3(0,0,d.z)]:
        if step.length_squared()<.0000001:continue
        var pos:Vector3=floor_pos+step
        var value:=ground(pos)
        if value> -8:
            floor_pos=Vector3(pos.x,value,pos.z);return
func _unhandled_input(e):
    if audit:return
    if e is InputEventKey and e.pressed and not e.echo:
        var k:int=e.keycode
        if k>=KEY_1 and k<=KEY_9:preset(k-KEY_1)
        if k==KEY_0:preset(9)
        if k==KEY_R or k==KEY_ESCAPE:preset(0)
        if k==KEY_H:gui.visible=not gui.visible
        if k==KEY_F:walk()
        if k==KEY_SPACE:toggle_trip()
        if k==KEY_TAB:toggle_team()
    if mode=="trip":return
    if e is InputEventMouseButton and e.pressed and mode=="orbit":
        if e.button_index==MOUSE_BUTTON_WHEEL_UP:radius=maxf(.57,radius*.863)
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:radius=minf(68,radius*1.154)
        update_view()
    if e is InputEventMouseMotion:
        if e.button_mask&MOUSE_BUTTON_MASK_LEFT:
            orbit-=e.relative.x*.004
            rise=clampf(rise+e.relative.y*(.004 if mode=="orbit" else -.004),-1.42,1.57)
            update_view()
        if e.button_mask&MOUSE_BUTTON_MASK_RIGHT and mode=="orbit":
            center+=(-camera.global_basis.x*e.relative.x+camera.global_basis.y*e.relative.y)*radius*.00084
            update_view()
func _process(dt):
    if not party:return
    tick+=dt
    for i in lamps.size():
        lamps[i].light_energy=4.4+.22*sin(tick*9+i)+.16*sin(tick*17.36+i*3)
    if mode=="trip" and running:
        elapsed=minf(current_path()[-1][0],elapsed+minf(dt,.06)*1.57)
        if elapsed>=current_path()[-1][0]:running=false
        update_view()
    elif mode=="walk" and not audit:
        var d:=Vector3(float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A)),0,float(Input.is_key_pressed(KEY_S))-float(Input.is_key_pressed(KEY_W)))
        if d.length_squared():
            var speed:=3.2 if Input.is_key_pressed(KEY_SHIFT) else 1.77
            var delta:=d.normalized().rotated(Vector3.UP,-orbit)*speed*minf(dt,.043)
            for i in 3:move_by(delta/3)
            update_view()
func snap(title:String):
    for i in 5:await get_tree().process_frame
    await RenderingServer.frame_post_draw
    var image:=get_viewport().get_texture().get_image()
    var res:=image.save_png(qa_dir+"/"+title+".png")
    if res!=OK:push_error("capture");get_tree().quit(3)
    print("CAPTURE ",title," calls=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
func verify():
    await snap("UI")
    gui.visible=false
    for i in [0,1,2,3,4,5,6,7,8,9]:
        preset(i);await snap(VIEWS[i])
    var seen:=0
    for j in WALKS.size():
        menu.select(j)
        var path:=current_path()
        mode="trip";running=false
        for p in path:
            elapsed=p[0];update_view()
            if not camera.position.is_finite():push_error("camera");get_tree().quit(12);return
            seen+=1
        await snap("end_"+WALKS[j])
        if j==0 or j==1:
            elapsed=path[-1][0]*.767;update_view()
            await snap("mid_"+WALKS[j])
    preset(10);await snap("socket")
    preset(11);await snap("step")
    preset(0)
    walk()
    var a:=floor_pos
    for i in 36:move_by(Vector3(0,0,-.055))
    if floor_pos.distance_to(a)<1.5:push_error("walk");get_tree().quit(13);return
    update_view();await snap("foot")
    print("OUTPOST_COMPLETE ",seen," samples ",total_tris," triangles")
    get_tree().quit()
