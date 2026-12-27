extends SceneTree
# ShieldHook is the calibrated grip in the Outfit01 figures. The travelling animation is separate.
const PERSONS = ["Орк  ·  мужчина","Человек  ·  мужчина","Человек  ·  женщина","Орк  ·  женщина","Сайвэ  ·  мужчина","Сайвэ  ·  женщина"]
const MODES = ["Дозор","Кисть","Лицо щита","Изнанка","Поле 16 м","Поле 32 м","Вид сверху"]
const TITLES = ["Омут","Спуск","Глубокий спуск","Теснина"]
const IDS = ["E35","E11","E12","E36"]
const MID = [0.,-.089,-.108,-.234]
const RANGES = [.53,.86,.93,1.26]
var cfg
var rig
var avatar
var animator
var hook
var shield
var shown
var camera
var deck
var canvas
var name_line
var detail_line
var light
var clay=StandardMaterial3D.new()
var contrast=StandardMaterial3D.new()
var base=0
var item=2
var mode=0
var path=""
var user=false
var held_frame=false
var lod=false
var gray=false
var alt=false
var warm=false
var pack=true
var pin=1
var az=0.
var el=0.
var zoom=1.
var t=.28
var clip="Watch"
var reports={}
var source=""

class InputRelay extends Node:
    func _input(e):
        get_tree().handle(e)

func _initialize():
    launch.call_deferred()

func add_text(pos,pt,col,content=""):
    var text=Label.new()
    text.position=pos
    text.add_theme_font_size_override("font_size",pt)
    text.add_theme_color_override("font_color",Color(col))
    text.text=content
    canvas.add_child(text)
    return text

func panel(y,h):
    var bar=ColorRect.new()
    bar.color=Color("0c1a20e8")
    bar.position=Vector2(0,y)
    bar.size=Vector2(1440,h)
    canvas.add_child(bar)
    var line=ColorRect.new()
    line.color=Color("ad8451")
    line.position=Vector2(0,y+h-1 if y==0 else y)
    line.size=Vector2(1440,1)
    canvas.add_child(line)

func setup():
    root.title="Доля искателя   /   Щиты Устья"
    root.add_child(InputRelay.new())
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("202e34")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("d4dff5")
    env.ambient_light_energy=.41
    env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
    env.sky=Sky.new()
    var sky=ProceduralSkyMaterial.new()
    sky.sky_top_color=Color("a7c7da")
    sky.sky_horizon_color=Color("d8d1c4")
    sky.ground_horizon_color=Color("b3a68d")
    sky.ground_bottom_color=Color("372f2a")
    env.sky.sky_material=sky
    var lab=WorldEnvironment.new()
    lab.environment=env
    root.add_child(lab)
    for it in [[Vector3(-38,-31,0),1.01,"ffe8ca"],[Vector3(-28,135,0),.88,"ffe5c0"],[Vector3(-21,51,0),.32,"bddeff"]]:
        var l=DirectionalLight3D.new()
        l.rotation_degrees=it[0]
        l.light_color=Color(it[2])
        l.light_energy=it[1]*.79
        l.shadow_enabled=not light
        if not light:
            light=l
            light.directional_shadow_max_distance=14
            light.shadow_bias=.075
            light.shadow_normal_bias=1.5
        root.add_child(l)
    camera=Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    root.add_child(camera)
    camera.current=true
    deck=MeshInstance3D.new()
    deck.mesh=PlaneMesh.new()
    deck.mesh.size=Vector2(110,110)
    var material=ShaderMaterial.new()
    material.shader=Shader.new()
    material.shader.code="""shader_type spatial;
        render_mode cull_disabled;
        void fragment(){
            float d=distance(UV,vec2(.5))*110.;
            float line=abs(d-1.11);
            float ring=(1.-smoothstep(.003,.005+fwidth(d),line));
            ALBEDO=mix(vec3(.194,.264,.272),vec3(.116,.17,.19),smoothstep(.1,2.65,d));
            ALBEDO+=vec3(.067,.042,.016)*ring;
            ROUGHNESS=.97; SPECULAR=0.;
        }"""
    deck.material_override=material
    deck.position.y=-.008
    deck.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    root.add_child(deck)
    clay.albedo_color=Color("747979")
    clay.roughness=.85
    contrast.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    canvas=CanvasLayer.new()
    root.add_child(canvas)
    panel(0,81)
    panel(831,69)
    add_text(Vector2(28,16),16,"e2b875","ДОЛЯ ИСКАТЕЛЯ     /     ЩИТЫ УСТЬЯ")
    name_line=add_text(Vector2(28,40),22,"f5e8ca")
    detail_line=add_text(Vector2(705,33),17,"dae3de")
    add_text(Vector2(28,842),15,"f3ddae","1–4   щит             ← →   фигура             Tab   вид              F   обхват              Пробел   пауза              ↑ ↓   полкадра              B   ранец              L   сетка              M   отделка              C   без цвета")
    add_text(Vector2(28,868),15,"c2d0d0","Мышь   вращать и приближать             P   запомнить             V   поменять местами             T   свет              H   скрыть подписи             0   вернуть камеру             Esc   выход")

func model(file):
    var state=GLTFState.new()
    var loader=GLTFDocument.new()
    if loader.append_from_file(file,state)!=OK:
        push_error("Could not read "+file)
        quit(3)
        return null
    var result=loader.generate_scene(state,60,false,false)
    root.add_child(result)
    return result

func refresh():
    var key="lod" if lod else "detail"
    var file=cfg.actors[base][key]
    if source!=file:
        if avatar:avatar.free()
        avatar=model(file)
        source=file
        rig=avatar.find_children("*","Skeleton3D",true,false)[0]
        animator=avatar.find_children("*","AnimationPlayer",true,false)[0]
        animator.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
        hook=rig.find_bone("ShieldHook")
        assert(hook>=0 and animator.has_animation("Watch") and animator.has_animation("Grasp"))
        for n in avatar.find_children("*","MeshInstance3D",true,false):
            n.extra_cull_margin=6
    var k=("special" if alt and item!=1 else "steel")+("_lod" if lod else "")
    file=cfg.pieces[IDS[item]][k]
    if path!=file:
        if shield:shield.free()
        shield=model(file)
        path=file
        var arr=shield.find_children("*","MeshInstance3D",true,false)
        assert(arr.size()==1)
        shown=arr[0]
        assert(shown.mesh.get_surface_count()==1)
        assert(shown.get_active_material(0).albedo_texture and shown.get_active_material(0).normal_texture)
        if lod:shown.get_active_material(0).metallic*=.46
    pose()

func joint(bone):
    return rig.global_transform*rig.get_bone_global_pose(rig.find_bone(bone))

func pose(row={}):
    if animator.current_animation!=clip:animator.play(clip)
    t=clampf(t,0.,animator.get_animation(clip).length)
    animator.seek(t,true)
    animator.advance(0)
    rig.force_update_all_bone_transforms()
    var seat=rig.global_transform*rig.get_bone_global_pose(hook)
    assert(abs(seat.basis.determinant()-1.)<.001)
    var free=mode in [2,3]
    deck.visible=not free and mode!=1
    avatar.visible=not free
    for node in avatar.find_children("*","MeshInstance3D",true,false):
        var id=str(node.name)
        node.visible=not (id.begins_with("EQ18") or id=="E11" or (not pack and (id=="E21" or id.begins_with("Harness"))))
    var fixing=Transform3D(Basis(Vector3.FORWARD,deg_to_rad(cfg.tilt[IDS[item]])),Vector3.ZERO)
    shield.global_transform=Transform3D.IDENTITY if free else seat*fixing
    # Keep the original white silhouette controls reproducible. Live inspection uses grey.
    clay.albedo_color=Color("c7c5bc" if row.get("gray",false) and not row.get("matte",false) else "747979")
    shown.material_override=clay if gray else null
    if row.has("mask"):
        contrast.albedo_color=Color.WHITE if row.mask else Color.BLACK
        shown.material_override=contrast
    light.light_color=Color("ffb66c" if warm else "ffe8ca")
    var aim=joint("Pelvis").origin+Vector3(0,.01,0)
    if mode==1:aim=seat.origin
    if free:aim=Vector3(0,MID[item],.102)
    var sizes=[2.80,.51,RANGES[item],RANGES[item],16.,32.,2.52]
    var theta=deg_to_rad(az+float(row.get("az",[12.,132.,18.,150.,-38.,-38.,35.][mode])))
    var phi=deg_to_rad(clampf(el+float(row.get("el",[6.,11.,8.,12.,49.,54.,54.][mode])),-85.,85.))
    camera.size=row.get("size",sizes[mode])*zoom
    camera.position=aim+Vector3(sin(theta)*cos(phi),sin(phi),cos(theta)*cos(phi))*7
    camera.look_at(aim)
    name_line.text=IDS[item]+"    "+TITLES[item]+"     /     "+PERSONS[base]
    var label="Эталон" if item==1 else cfg.labels[IDS[item]][int(alt)]
    detail_line.text="   ·   ".join([MODES[mode],"Походная" if lod else "Подробная","Глина" if gray else label,"Обхват" if clip=="Grasp" else "Стойка","Кадр %5.1f"%(t*60.),"В памяти "+IDS[pin]])
    return seat

func reset_camera():
    az=0.
    el=0.
    zoom=1.

func handle(e):
    if not user:return
    if e is InputEventKey and e.pressed and not e.echo:
        var k=e.keycode
        if k>=KEY_1 and k<=KEY_4:item=k-KEY_1
        match k:
            KEY_ESCAPE:quit()
            KEY_LEFT,KEY_RIGHT:base=posmod(base+(1 if k==KEY_RIGHT else -1),6)
            KEY_TAB:
                mode=posmod(mode+(-1 if e.shift_pressed else 1),7)
                if mode in [4,5]:lod=true
                if mode in [1,2,3]:lod=false
                reset_camera()
            KEY_F:
                mode=1
                clip="Grasp" if clip=="Watch" else "Watch"
                held_frame=false
                t=0.
                lod=false
                reset_camera()
            KEY_SPACE:held_frame=not held_frame
            KEY_UP,KEY_DOWN:
                held_frame=true
                t+=(.5 if k==KEY_UP else -.5)/60
            KEY_B:pack=not pack
            KEY_M:alt=not alt
            KEY_L:lod=not lod
            KEY_C:gray=not gray
            KEY_T:warm=not warm
            KEY_P:pin=item
            KEY_V:
                var tmp=pin
                pin=item
                item=tmp
            KEY_H:canvas.visible=not canvas.visible
            KEY_0:
                reset_camera()
                mode=0
                clip="Watch"
        refresh()
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        az-=e.relative.x*.36
        el+=e.relative.y*.28
        pose()
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.86 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.16),.15,3.8)
        pose()

func _process(dt):
    if user and not held_frame:
        t=fposmod(t+dt*.65,animator.get_animation(clip).length)
        pose()
    return false

func snap(row,out):
    base=int(row.get("person",0))
    mode=int(row.get("mode",0))
    item=IDS.find(row.item)
    lod=row.get("lod",false)
    alt=row.get("alt",false)
    clip=row.get("clip","Watch")
    t=row.get("frame",17.)/60.
    gray=row.get("gray",false)
    warm=row.get("warm",false)
    pack=row.get("pack",true)
    canvas.visible=row.get("hud",false)
    refresh()
    var seat=pose(row)
    await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    var stem=out.path_join(row.id)
    assert(im.save_png(stem+".png")==OK)
    var center=camera.unproject_position(shield.global_transform*Vector3(0.,MID[item],.103))
    var m=seat.basis
    var vecs=[]
    for p in [m.x,m.y,m.z,seat.origin]:
        vecs.append([p.x,p.y,p.z])
    var placed=[]
    var actual=shown.global_transform
    for p in [actual.basis.x,actual.basis.y,actual.basis.z,actual.origin]:
        placed.append([p.x,p.y,p.z])
    var parts=[]
    for node in avatar.find_children("*","MeshInstance3D",true,false):
        if node.is_visible_in_tree():parts.append(str(node.name))
    reports[row.id]={"frame":60*t,"sensor":vecs,"placed":placed,"focus":[center.x,center.y],"layers":parts,"size":camera.size,
        "triangles":shown.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size()/3,"source":path.get_file(),
        "resolution":[im.get_width(),im.get_height()],"position":str(camera.global_transform)}
    if row.has("bake"):
        for node in avatar.find_children("*","MeshInstance3D",true,false):
            if str(node.name) in ["E11","EQ13.L","EQ13_L"]:
                var baked=node.bake_mesh_from_current_skeleton_pose()
                var stream=FileAccess.open(stem+"_"+str(node.name)+".bin",FileAccess.WRITE)
                for i in baked.get_surface_count():
                    var points=baked.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array
                    stream.store_buffer(points.to_byte_array())
                stream.close()

func launch():
    cfg=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    var here=ProjectSettings.globalize_path("res://")
    for row in cfg.actors:
        for key in ["detail","lod"]:
            row[key]=here.path_join(row[key]).simplify_path()
    for code in cfg.pieces:
        for key in cfg.pieces[code]:
            cfg.pieces[code][key]=here.path_join(cfg.pieces[code][key]).simplify_path()
    setup()
    refresh()
    var args=OS.get_cmdline_user_args()
    if args.size()==0:
        user=true
        return
    if args[0]=="keys":
        user=true
        await process_frame
        for key in [KEY_1,KEY_M,KEY_P,KEY_4,KEY_V,KEY_RIGHT,KEY_B,KEY_TAB,KEY_F,KEY_UP,KEY_T,KEY_H,KEY_C,KEY_L]:
            var e=InputEventKey.new()
            e.keycode=key
            e.pressed=true
            root.push_input(e,true)
            await process_frame
        assert(held_frame and item==0 and base==1 and pin==3 and lod and alt and not pack and warm and gray and not canvas.visible)
        assert(clip=="Grasp" and mode==1 and not avatar.find_child("E21",true,false).visible)
        assert(path.ends_with("special_lod.glb"))
        print("SHIELD_KEYS_OK")
        quit()
        return
    # Exact pixel measurements use the requested render size, independent of the 16:10 HUD.
    root.content_scale_mode=Window.CONTENT_SCALE_MODE_DISABLED
    await process_frame
    var out=args[0]
    var rows=JSON.parse_string(FileAccess.get_file_as_string(out.path_join("requests.json")))
    for row in rows:
        await snap(row,out)
    var f=FileAccess.open(out.path_join("observations.json"),FileAccess.WRITE)
    f.store_string(JSON.stringify(reports))
    f.close()
    print("SHIELD_FRAMES_OK ",reports.size())
    quit()
