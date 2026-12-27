extends SceneTree
# Runtime-only pose overlay. Original rig, clips, skins and item files remain intact.
const BODIES=["orc_m","human_f"]
const LABEL=["Орк   /   Плетень B   ·   Свод C","Человек   /   Плетень A   ·   Свод A"]
const VIEWS=["Перед","Локоть","Сбоку","Сзади","На руке","Щит","Изнанка","Сверху","На ярусе","Кисть"]
const MODES=["Скоба 02","Две лямки","Лямка и хват"]
const LIGHT=["Свет 02","Мягкий свет","С серым"]
const NAMES=["old","twin","grip"]
var cfg
var body=0
var mode=2
var view=0
var grade=2
var lod=false
var time=0.
var held=false
var az=0.
var el=0.
var zoom=1.
var offset=Vector2.ZERO
var hide_board=false
var naked_arm=false
var plain=false
var camera
var deck
var env
var lamps=[]
var avatar
var animator
var rig
var shield
var straps
var glove
var shoulder
var old_skins=[]
var fitted_skins=[]
var seq
var cfg_dir
var last=""
var canvas
var title
var state
var autoplay=false
var tint
var clay=StandardMaterial3D.new()
var paths={}
var cache={}
var parts=[]
var data={}
var controls=[]
var parts_only=false
var draw_mask=false
var white=StandardMaterial3D.new()

class InputRelay extends Node:
    func _unhandled_input(e):
        get_tree().handle(e)
func _initialize():
    call_deferred("launch")
func read_data(path):
    return JSON.parse_string(FileAccess.get_file_as_string(path))
func write_data(path,record):
    var f=FileAccess.open(path,FileAccess.WRITE)
    f.store_string(JSON.stringify(record))
    f.close()
func scene():
    root.title="Доля искателя   /   Плетень   ·   Мастерская 03"
    root.add_child(InputRelay.new())
    env=Environment.new()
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
        l.shadow_enabled=lamps.is_empty()
        if lamps.is_empty():
            l.directional_shadow_max_distance=14
            l.shadow_bias=.075
            l.shadow_normal_bias=1.5
        lamps.append(l)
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
    clay.albedo_color=Color("8a8882")
    clay.roughness=.91
    white.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    var layer=CanvasLayer.new()
    root.add_child(layer)
    tint=ColorRect.new()
    layer.add_child(tint)
    tint.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    tint.mouse_filter=Control.MOUSE_FILTER_IGNORE
    var toning=ShaderMaterial.new()
    toning.shader=Shader.new()
    toning.shader.code="""shader_type canvas_item;
        uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
        void fragment(){
            vec3 c=textureLod(screen,SCREEN_UV,0.).rgb;
            COLOR=vec4(mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,.87),1.);
        }"""
    tint.material=toning
    canvas=CanvasLayer.new()
    canvas.layer=3
    root.add_child(canvas)
    ui()
func light_setup():
    lamps[0].light_energy=1.01*.79*(1. if grade==0 else .82)
    lamps[1].light_energy=.88*.79*(1. if grade==0 else .81)
    lamps[2].light_color=Color("bddeff" if grade==0 else "a4c4e3")
    for lamp in lamps:lamp.light_specular=1.0 if grade==0 else .34
    tint.visible=grade==2 and not draw_mask
func model(path):
    var s=GLTFState.new()
    var loader=GLTFDocument.new()
    if loader.append_from_file(cfg_dir.path_join(path).simplify_path(),s)!=OK:
        push_error("Could not read "+path)
        quit(3)
        return null
    var result=loader.generate_scene(s,60,false,false)
    root.add_child(result)
    return result
func tx(v):
    return Transform3D(Vector3(v[0],v[1],v[2]),Vector3(v[3],v[4],v[5]),Vector3(v[6],v[7],v[8]),Vector3(v[9],v[10],v[11]))
func joint(key):
    return rig.global_transform*rig.get_bone_global_pose(rig.find_bone(key))
func set_joint(key,m):
    rig.set_bone_global_pose(rig.find_bone(key),rig.global_transform.affine_inverse()*m)
func bind_id(skin,key):
    var index=rig.find_bone(key)
    for i in skin.get_bind_count():
        if skin.get_bind_name(i)==key or (skin.get_bind_name(i)==&"" and skin.get_bind_bone(i)==index):return i
    push_error("Missing bind "+key)
    return -1
func lock_skins():
    # Keep even the glove cuff's residual upper-arm weights in the common carrier.
    var sleeve=glove.skin.duplicate()
    for key in ["UpperArm.L","Elbow.L"]:
        var i=bind_id(sleeve,key)
        var pose=joint("Forearm.L").affine_inverse()*joint(key)*sleeve.get_bind_pose(i)
        sleeve.set_bind_pose(i,pose)
        sleeve.set_bind_bone(i,rig.find_bone("Forearm.L"))
        if sleeve.get_bind_name(i)!=&"":sleeve.set_bind_name(i,"Forearm.L")
    var shell=shoulder.skin.duplicate()
    var idx=bind_id(shell,"UpperArm.L")
    shell.set_bind_pose(idx,tx(seq.pauldron)*shell.get_bind_pose(idx))
    fitted_skins=[sleeve,shell]
    glove.skin=sleeve
    shoulder.skin=shell
func load_scene():
    var key=BODIES[body]+("/lod" if lod else "/detail")
    paths=cfg[key]
    if last!=key:
        if avatar:avatar.free()
        avatar=model(paths.actor)
        rig=avatar.find_children("*","Skeleton3D",true,false)[0]
        animator=avatar.find_children("*","AnimationPlayer",true,false)[0]
        animator.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
        parts=avatar.find_children("*","MeshInstance3D",true,false)
        for node in parts:
            node.extra_cull_margin=6
            if node.name==&"EQ13_L" or node.name==&"EQ13.L":glove=node
            if node.name==&"E39_L" or node.name==&"E39.L":shoulder=node
        old_skins=[glove.skin,shoulder.skin]
        last=key
    glove.skin=old_skins[0]
    shoulder.skin=old_skins[1]
    if shield:shield.free()
    if is_instance_valid(straps):straps.free()
    shield=model(paths.old if mode==0 else paths.panel)
    if lod:shield.find_children("*","MeshInstance3D",true,false)[0].get_active_material(0).metallic*=.46
    if mode>0:
        straps=model(paths[NAMES[mode]])
        var path=paths[NAMES[mode]+"_pose"]
        if not cache.has(path):cache[path]=read_data(cfg_dir.path_join(path))
        seq=cache[path]
        animate(0.)
        lock_skins()
    else:straps=null
    display()
func animate(t):
    var f=0.
    var w=0.
    var a
    var b
    if mode!=0:
        var sample=clampf(t*seq.fps,0.,seq.frames.size()-1.)
        var k=int(floor(sample))
        a=seq.frames[k]
        b=seq.frames[mini(k+1,seq.frames.size()-1)]
        w=sample-k
        f=lerpf(a[0],b[0],w)
    animator.play("Watch")
    animator.seek(f/60.,true)
    animator.advance(0)
    rig.force_update_all_bone_transforms()
    if mode==0:
        if t>=1.55 and t<=3.35:
            for pair in [["UpperArm.L","ShieldHook",paths.guard],["UpperArm.R","MaulHook",paths.right]]:
                var origin=joint(pair[0]).origin
                var rot=Basis(Vector3.UP,deg_to_rad(pair[2]))
                var delta=Transform3D(rot,origin-rot*origin)
                set_joint(pair[0],delta*joint(pair[0]))
                set_joint(pair[1],delta*joint(pair[1]))
        rig.force_update_all_bone_transforms()
        return joint("ShieldHook")*Transform3D(Basis(Vector3.FORWARD,deg_to_rad(30.)),Vector3.ZERO)
    for j in seq.bones.size():
        set_joint(seq.bones[j],tx(a[j+1]).interpolate_with(tx(b[j+1]),w))
    var carrier=joint("Forearm.L")
    for j in seq.locked.size():
        set_joint(seq.locked[j],carrier*tx(seq.local[j]))
    rig.force_update_all_bone_transforms()
    return carrier*tx(seq.board)
func display(row={}):
    light_setup()
    var seat=animate(time)
    var free=view in [5,6]
    var hand=view in [4,9] or naked_arm
    avatar.visible=not free
    deck.visible=not hand and not free and not draw_mask
    var visible_parts=[]
    for node in parts:
        var key=str(node.name).replace("_",".")
        node.visible=not (key.begins_with("EQ18") or key=="E11")
        if hand:node.visible=key in ["EQ13.L","E18.L","E37.L","E39.L"]
        if node.visible and avatar.visible:visible_parts.append(key)
        node.material_override=white if draw_mask else null
    for target in [shield,straps]:
        if not is_instance_valid(target):continue
        target.global_transform=Transform3D.IDENTITY if free else seat
        target.visible=not hide_board or free
        for mesh in target.find_children("*","MeshInstance3D",true,false):
            mesh.material_override=white if draw_mask else (clay if plain else null)
            mesh.visible=not (parts_only and target==shield)
    env.background_color=Color.BLACK if draw_mask else Color("202e34")
    var aim=joint("Pelvis").origin+Vector3(0,.01,0)
    if free:aim=Vector3(0.,-.049,.103) if mode==0 else Vector3(0.,0.,-.05)
    if view==4:aim=(joint("Hand.L").origin+joint("Forearm.L").origin)*.5
    if view==9:aim=joint("ShieldHook").origin
    if row.has("aim"):aim=Vector3(row.aim[0],row.aim[1],row.aim[2])
    var sizes=[2.80,2.67,2.68,2.68,.90,1.22,1.22,2.68,14.,.52]
    var theta=deg_to_rad(az+float(row.get("az",[0.,124.,90.,180.,244.,12.,168.,34.,-38.,268.][view])))
    var phi=deg_to_rad(clampf(el+float(row.get("el",[0.,13.,2.,5.,24.,5.,9.,61.,49.,12.][view])),-86.,86.))
    camera.size=row.get("size",sizes[view])*zoom
    camera.position=aim+Vector3(sin(theta)*cos(phi),sin(phi),cos(theta)*cos(phi))*7
    camera.look_at(aim)
    camera.position+=camera.basis*Vector3(offset.x,offset.y,0)*camera.size
    state.text=LABEL[body]+"      /      "+VIEWS[view]+"      /      "+LIGHT[grade]+("      /      LOD" if lod else "")+("      /      Стоп" if held or mode==0 else "")
    title.text=MODES[mode]+("     ·     G / R   две позы" if mode==0 else "     ·     %04.2f с" % time)
    for i in controls.size():controls[i].modulate=Color("eac082") if i==mode else Color("aec3c4")
    return visible_parts
func label_at(x,y,pt,col):
    var l=Label.new()
    l.position=Vector2(x,y)
    l.add_theme_font_size_override("font_size",pt)
    l.modulate=Color(col)
    canvas.add_child(l)
    return l
func ui():
    for y in [0,828]:
        var r=ColorRect.new()
        r.color=Color("142127")
        r.position=Vector2(0,y)
        r.size=Vector2(1440,72)
        canvas.add_child(r)
    label_at(28,11,14,"dcb478").text="ДОЛЯ ИСКАТЕЛЯ      /      МАСТЕРСКАЯ   03"
    title=label_at(28,32,21,"f1e4c9")
    state=label_at(425,24,16,"c8d6d3")
    for i in 3:
        var b=Button.new()
        b.position=Vector2(975+151*i,16)
        b.size=Vector2(145,40)
        b.text=str(i+1)+"   "+MODES[i]
        b.focus_mode=Control.FOCUS_NONE
        b.pressed.connect(choose.bind(i))
        canvas.add_child(b)
        controls.append(b)
    label_at(28,839,16,"eac891").text="Tab   вид       T   свет       G   прикрытие       R   стойка       Пробел   ход / пауза       ← →   кадр       F   фигура       L   сетка       C   глина       H   подписи"
    label_at(28,867,15,"b8caca").text="Мышь   орбита / колесо / сдвиг правой кнопкой       E   изнанка       K   кисть       A   рука       B   снять щит       V   скрыть основу       0   сбросить вид       Esc   выход"
func choose(i):
    mode=i
    load_scene()
func look(i):
    view=i
    az=0.
    el=0.
    zoom=1.
    offset=Vector2.ZERO
    hide_board=false
    parts_only=false
    naked_arm=false
func handle(e):
    if not autoplay:return
    if e is InputEventKey and e.pressed and not e.echo:
        match e.keycode:
            KEY_ESCAPE:quit()
            KEY_1,KEY_2,KEY_3:choose(e.keycode-KEY_1)
            KEY_TAB:look(posmod(view+(-1 if e.shift_pressed else 1),VIEWS.size()))
            KEY_G:held=true;time=2.4
            KEY_R:held=true;time=0.
            KEY_SPACE:
                if mode==0:time=0. if time>=1.55 and time<=3.35 else 2.4
                else:held=not held
            KEY_F:body=1-body;load_scene()
            KEY_L:lod=not lod;load_scene()
            KEY_C:plain=not plain
            KEY_T:grade=posmod(grade+1,3)
            KEY_H:canvas.visible=not canvas.visible
            KEY_K:look(9)
            KEY_E:look(6)
            KEY_A:look(4)
            KEY_B:hide_board=not hide_board
            KEY_V:parts_only=not parts_only
            KEY_0:look(0)
            KEY_LEFT,KEY_RIGHT:
                held=true
                time=fposmod(time+(1. if e.keycode==KEY_RIGHT else -1.)/60.,4.8)
    if e is InputEventMouseMotion:
        if e.button_mask & MOUSE_BUTTON_MASK_LEFT:
            az-=e.relative.x*.36
            el+=e.relative.y*.28
        if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            offset+=Vector2(-e.relative.x,e.relative.y)/900.
    if e is InputEventMouseButton and e.pressed:
        if e.button_index==MOUSE_BUTTON_WHEEL_UP:zoom=maxf(.12,zoom/1.12)
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom=minf(5.,zoom*1.12)
func _process(dt):
    if autoplay:
        if not held and mode>0:time=fposmod(time+minf(dt,.06),4.8)
        display()
    return false
func xyz(v):
    return [v.x,v.y,v.z]
func dump(m):
    return xyz(m.basis.x)+xyz(m.basis.y)+xyz(m.basis.z)+xyz(m.origin)
func snap(r,out):
    var change=last=="" or int(r.get("body",0))!=body or int(r.get("mode",2))!=mode or r.get("lod",false)!=lod
    body=int(r.get("body",0))
    mode=int(r.get("mode",2))
    lod=r.get("lod",false)
    time=r.get("time",0.)
    grade=int(r.get("grade",2))
    plain=r.get("plain",false)
    look(int(r.get("view",0)))
    draw_mask=r.get("mask",false)
    hide_board=r.get("hide",false)
    parts_only=r.get("parts",false)
    canvas.visible=r.get("hud",false)
    if change:load_scene()
    var showing=display(r)
    if change:await process_frame
    await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    if im.save_png(out.path_join(r.id+".png"))!=OK:
        push_error("Image not saved")
        quit(2)
    var bones={}
    for k in ["UpperArm.L","Elbow.L","Forearm.L","Sleeve.L","Hand.L","Index2.L","ShieldHook","MaulHook"]:
        bones[k]=dump(joint(k))
    data[r.id]={"camera":dump(camera.global_transform),"height":camera.size,"board":dump(shield.global_transform),
        "bones":bones,"layers":showing,"light":lamps[0].light_energy,"tint":tint.visible,
        "glove":str(glove.name),"shell":str(shoulder.name),"source":last,"resolution":[im.get_width(),im.get_height()]}
func record_bindings(mesh,keys):
    var skin=mesh.skin
    var d={}
    for k in keys:
        var j=bind_id(old_skins[0] if mesh==glove else old_skins[1],k)
        var name=str(skin.get_bind_name(j))
        if name=="":name=str(rig.get_bone_name(skin.get_bind_bone(j)))
        d[k]=[name,dump(skin.get_bind_pose(j))]
    return d
func trace(out):
    canvas.visible=false
    var meta={}
    for b in 2:
        for i in [1,2]:
            for low in [false,true]:
                body=b
                mode=i
                lod=low
                time=0.
                load_scene()
                await process_frame
                await RenderingServer.frame_post_draw
                var id=BODIES[b]+"_"+NAMES[i]+("_lod" if low else "_detail")
                var names=[]
                for idx in rig.get_bone_count():names.append(str(rig.get_bone_name(idx)))
                var file=FileAccess.open(out.path_join(id+".f32"),FileAccess.WRITE)
                var count=2*(seq.frames.size()-1)+1
                meta[id]={"bones":names,"count":count,"hz":seq.fps*2,"layers":display(),
                    "glove":record_bindings(glove,["UpperArm.L","Elbow.L"]),"shell":record_bindings(shoulder,["UpperArm.L"])}
                for j in count:
                    var pose=animate(float(j)/(seq.fps*2))
                    shield.global_transform=pose
                    straps.global_transform=pose
                    var values=PackedFloat32Array(dump(shield.global_transform))
                    for idx in rig.get_bone_count():
                        values.append_array(PackedFloat32Array(dump(rig.global_transform*rig.get_bone_global_pose(idx))))
                    file.store_buffer(values.to_byte_array())
                file.close()
                print("CAPTURE ",id," ",count)
    write_data(out.path_join("motion.json"),meta)
func test_keys():
    load_scene()
    autoplay=true
    held=true
    var ref=joint("Hand.L")
    for key in [KEY_1,KEY_G,KEY_R,KEY_2,KEY_A,KEY_B,KEY_B,KEY_V,KEY_V,KEY_T,KEY_T,KEY_T,KEY_L,KEY_F,KEY_K,KEY_H,KEY_H,KEY_E,KEY_F,KEY_L,KEY_3,KEY_0,KEY_RIGHT,KEY_LEFT,KEY_G,KEY_R]:
        var event=InputEventKey.new()
        event.keycode=key
        event.pressed=true
        root.push_input(event,true)
        await process_frame
        await RenderingServer.frame_post_draw
        var ok=true
        match key:
            KEY_1:ok=mode==0 and not is_instance_valid(straps) and glove.skin==old_skins[0]
            KEY_2:ok=mode==1 and is_instance_valid(straps) and glove.skin!=old_skins[0]
            KEY_3:ok=mode==2
            KEY_G:ok=abs(time-2.4)<.001
            KEY_R:ok=abs(time)<.001
            KEY_A:ok=view==4
            KEY_K:ok=view==9
            KEY_B:ok=shield.visible!=hide_board
            KEY_E:ok=view==6 and not avatar.visible
            KEY_L:ok=last.ends_with("/lod")==lod
            KEY_F:ok=last.begins_with(BODIES[body])
            KEY_RIGHT:ok=time>0.
            KEY_LEFT:ok=time<.0001
        if not ok:
            push_error("input failure "+str(key))
            quit(8)
            return
    if not (joint("Hand.L").origin.distance_to(ref.origin)<.00001 and last=="orc_m/detail" and grade==2 and canvas.visible and avatar.visible and view==0):
        push_error("roundtrip failure")
        quit(9)
        return
    autoplay=false
    print("KEYS_OK")
func launch():
    cfg_dir=ProjectSettings.globalize_path("res://")
    cfg=read_data(cfg_dir.path_join("cast.json"))
    scene()
    var args=OS.get_cmdline_user_args()
    if args.size()==0:
        load_scene()
        autoplay=true
        return
    var out=args[0]
    if args.size()>1 and args[1]=="trace":await trace(out)
    if args.size()>1 and args[1]=="keys":await test_keys()
    var rows=read_data(out.path_join("requests.json"))
    for row in rows:await snap(row,out)
    write_data(out.path_join("observations.json"),data)
    print("ROOM_OK ",data.size())
    quit()
