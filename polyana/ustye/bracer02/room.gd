extends SceneTree
# E18. One shared clock, identical lights and camera settings for both panes.
const ID=["original","seat","crest","human"]
const NAMES=["Орк  ·  исходный крой","Орк  ·  новый крой","Орк  ·  широкая боковина","Женщина  ·  образец"]
const ACTION=["Bend","Turn","Watch","Block","Walk","Climb"]
const ACTION_TEXT=["Сгиб локтя","Поворот кистей","Стойка","Блок","Шаг","Уступ 1 м"]
const VIEWS=["Правая рука","Левая рука","Наруч","Застёжки","Весь рост","Срез у кисти","Край у локтя","16 м","32 м"]
const PAINT=["Вощёная кожа","Отделка первой пробы","Общий материал","Без наруча"]
var home=""
var prior=""
var output=""
var mode="live"
var panes=[]
var slots=[0,1]
var assisted=true
var dual=false
var drives={}
var plain={}
var guide=true
var hud
var titles=[]
var caption
var fov=0
var clip=0
var paint=0
var low=false
var stopped=true
var boot=true
var clock=33.
var speed=0.46
var az=-75.
var el=14.
var zoom=1.
var records={}
var saved=0
var neutral=StandardMaterial3D.new()
func _initialize():
    launch.call_deferred()

func read_glb(path):
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    var code=doc.append_from_file(path,state)
    assert(code==OK,path)
    return doc.generate_scene(state,60,false,false)

func brick(parent,pos,dim,tint):
    var m=MeshInstance3D.new()
    m.mesh=BoxMesh.new()
    m.mesh.size=dim
    var b=StandardMaterial3D.new()
    b.albedo_color=Color(tint)
    b.roughness=0.94
    m.material_override=b
    parent.add_child(m)
    m.position=pos
    return m

func make_pane(index,count):
    var vp=SubViewport.new()
    vp.world_3d=World3D.new()
    vp.size=Vector2i(root.size.x/count,root.size.y)
    vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    vp.msaa_3d=Viewport.MSAA_4X
    root.add_child(vp)
    var picture=TextureRect.new()
    picture.texture=vp.get_texture()
    picture.mouse_filter=Control.MOUSE_FILTER_IGNORE
    picture.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    picture.size=vp.size
    picture.position=Vector2(index*vp.size.x,0)
    root.add_child(picture)
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("213137")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("dde9f6")
    env.ambient_light_energy=.55
    vp.world_3d.environment=env
    for it in [[Vector3(-40,-39,0),1.01,"ffe6c1"],[Vector3(-31,115,0),.78,"f9d5a5"],[Vector3(-18,46,0),.49,"c0dcff"]]:
        var l=DirectionalLight3D.new()
        l.rotation_degrees=it[0]
        l.light_color=Color(it[2])
        l.light_energy=it[1]
        l.light_specular=.38
        if it[1]>1.:
            l.shadow_enabled=true
            l.directional_shadow_max_distance=12.
        vp.add_child(l)
    var deck=brick(vp,Vector3(0,.5,2.1),Vector3(1.7,1.,2.68),"504639")
    var ground=brick(vp,Vector3(0,-.8,0),Vector3(90,1.6,90),"172727")
    var cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    vp.add_child(cam)
    cam.current=true
    var body=Node3D.new()
    vp.add_child(body)
    return {"vp":vp,"image":picture,"deck":deck,"ground":ground,"camera":cam,"actor":body,
        "type":"","cache":{},"pair":[],"sockets":[],"bases":[],"sk":null,"player":null}

func wearer(j,k):
    slots[j]=posmod(k,4)
    var n=panes[j]
    var person="human_f" if slots[j]==3 else "orc_m"
    if n.type!=person:
        n.actor.free()
        n.type=person
        var path=prior.path_join(person)
        n.actor=read_glb(path.path_join("body.glb"))
        n.vp.add_child(n.actor)
        n.sk=n.actor.find_children("*","Skeleton3D",true,false)[0]
        n.player=n.actor.find_children("*","AnimationPlayer",true,false)[0]
        n.player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
        assert(n.sk.get_bone_count()==61)
        for key in ACTION:assert(n.player.has_animation(key))
        var spec=JSON.parse_string(FileAccess.get_file_as_string(path.path_join("bind.json")))
        n.sockets=[]
        n.bases=[]
        for tag in [".R",".L"]:
            var idx=n.sk.find_bone("Sleeve"+tag)
            assert(idx>=0)
            n.sockets.append(idx)
            var a=spec.mounts_m[tag]
            var b=Transform3D(Vector3(a[0][0],a[2][0],-a[1][0]),Vector3(a[0][2],a[2][2],-a[1][2]),Vector3(-a[0][1],-a[2][1],a[1][1]),Vector3(a[0][3],a[2][3],-a[1][3]))
            assert(b.origin.distance_to(n.sk.get_bone_global_rest(idx).origin)<.0001)
            n.bases.append(n.sk.get_bone_global_rest(idx).affine_inverse()*b)
    gear(j)

func gear(j):
    var n=panes[j]
    var k=slots[j]
    var raw=prior.path_join(n.type) if k in [0,3] else home.path_join(ID[k])
    var tone="special" if k in [1,2] and paint==1 else "steel"
    var path=raw.path_join(("drive/" if k==1 else "coat/")+tone+("_lod" if low else "")+".glb")
    for item in n.pair:item.visible=false
    if not n.cache.has(path):
        var first=read_glb(path)
        n.cache[path]=[first,first.duplicate()]
        for item in n.cache[path]:n.vp.add_child(item)
    n.pair=n.cache[path]
    for item in n.pair:
        for mesh in item.find_children("*","MeshInstance3D",true,false):
            mesh.material_override=neutral if paint==2 else null

func dress():
    for j in panes.size():gear(j)

func set_view(v):
    fov=posmod(v,VIEWS.size())
    az=[-76.,75.,16.,134.,-36.,82.,-114.,-30.,-30.][fov]
    el=[12.,11.,14.,8.,9.,8.,12.,49.,54.][fov]
    zoom=1.
    low=fov>=7
    if fov==5 or fov==6:
        clip=5
        clock=18. if fov==5 else 9.
        stopped=true
    dress()

func responds(j):
    return slots[j]==1 and fov not in [2,3] and assisted and (not dual or j==1)

func render_frame():
    var key=ACTION[clip]
    var duration=panes[0].player.get_animation(key).length
    if clock<0.:clock=round(duration*60.)
    if clock>duration*60.+.01:clock=0.
    for j in panes.size():
        var n=panes[j]
        var follow=responds(j)
        if n.player.current_animation!=key:n.player.play(key)
        n.player.seek(clock/60.,true)
        n.player.advance(0)
        n.sk.force_update_all_bone_transforms()
        var solo=fov in [2,3]
        n.actor.visible=not solo
        n.deck.visible=clip==5 and not solo
        n.ground.visible=fov in [4,7,8]
        for i in 2:
            var obj=n.pair[i]
            obj.visible=paint!=3 and (not solo or i==0)
            obj.global_transform=n.sk.global_transform*n.sk.get_bone_global_pose(n.sockets[i])*n.bases[i]
            if slots[j]==1:
                var table=(drives if guide else plain)[key][".R" if i==0 else ".L"]
                var f0=clampi(floori(clock),0,table.size()-1)
                var f1=mini(f0+1,table.size()-1)
                var band=obj.find_children("*","MeshInstance3D",true,false)[0]
                for h in 8:
                    var pull=lerpf(table[f0][h],table[f1][h],clock-f0)/8. if follow else 0.
                    band.set_blend_shape_value(h,pull)
        var focus=Vector3(0,1.02,0)
        var span=[.55,.55,.365,.365,2.76,.39,.45,16.,32.][fov]
        if solo:
            n.pair[0].global_transform=Transform3D.IDENTITY
            focus=Vector3(0,.141,0)
        elif fov in [0,1,5,6]:
            var side=1 if fov in [1,5] else 0
            focus=n.pair[side].global_transform*Vector3(0,.137 if fov<2 else (.049 if fov==5 else .178),0)
        elif clip==5:
            focus=Vector3(0,1.4,.84)
            if fov==4:span=3.45
        var a=deg_to_rad(az)
        var e=deg_to_rad(el)
        n.camera.size=span*zoom
        n.camera.position=focus+Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))*6.
        n.camera.look_at(focus)
        if j<titles.size():
            titles[j].text=NAMES[slots[j]]
            if dual:titles[j].text="Орк  ·  "+("с подтяжкой" if follow else "без подтяжки")
            elif slots[j]==1 and not assisted:titles[j].text+="  ·  без подтяжки"
            if not guide and follow:titles[j].text="Орк  ·  без решётки"
    if caption:
        caption.text=VIEWS[fov]+"     /     "+ACTION_TEXT[clip]+"    ·    "+str(roundi(clock))+" к.      /      "+PAINT[paint]+("   ·   в походе" if low else "")+("       ‖" if stopped else "")

func launch():
    var args=OS.get_cmdline_user_args()
    home=args[0]
    prior=args[1]
    drives=JSON.parse_string(FileAccess.get_file_as_string(home.path_join('seat/straps.json'))).clips
    plain=JSON.parse_string(FileAccess.get_file_as_string(home.path_join("seat/plain.json"))).clips
    if args.size()>2:mode=args[2]
    if args.size()>3:output=args[3]
    neutral.albedo_color=Color("b8ad96")
    neutral.roughness=.78
    var count=1 if mode in ["capture","probe"] else 2
    for j in count:
        panes.append(make_pane(j,count))
        wearer(j,slots[j])
    root.size_changed.connect(resized)
    if count==2:ui()
    render_frame()
    if mode in ["capture","probe"]:
        await gallery()
        return
    if mode=="movie":
        await movie()
        return
    var test_input=mode=="input"
    if test_input:mode="live"
    var relay=load("res://controls.gd").new()
    root.add_child(relay)
    root.title="Доля искателя   /   Гончая   /   Посадка на орке"
    boot=false
    if mode=="check":await verify()
    if test_input:await relay.validate()

func resized():
    for j in panes.size():
        var n=panes[j]
        n.vp.size=Vector2i(root.size.x/panes.size(),root.size.y)
        n.image.size=n.vp.size
        n.image.position.x=n.vp.size.x*j
    if hud:
        hud.free()
        titles=[]
        ui()
        render_frame()

func panel(pos,dim):
    var b=Panel.new()
    b.position=pos;b.size=dim
    var st=StyleBoxFlat.new()
    st.bg_color=Color("112125ed")
    st.border_color=Color("d4ad72")
    st.border_width_left=3
    b.add_theme_stylebox_override("panel",st)
    hud.add_child(b)
    return b
func label(b,x,y,sz,color,text):
    var l=Label.new()
    b.add_child(l)
    l.position=Vector2(x,y)
    l.add_theme_font_size_override("font_size",sz)
    l.add_theme_color_override("font_color",Color(color))
    l.text=text
    return l
func ui():
    hud=CanvasLayer.new();root.add_child(hud)
    var line=ColorRect.new();line.color=Color("c19358");line.position=Vector2(root.size.x/2-1,0);line.size=Vector2(2,root.size.y);hud.add_child(line)
    for j in 2:
        var bar=panel(Vector2(22+j*root.size.x/2,20),Vector2(min(374,root.size.x/2-40),53))
        titles.append(label(bar,14,9,21,"f2e7d2",""))
    var bottom=panel(Vector2(20,root.size.y-105),Vector2(root.size.x-40,89))
    caption=label(bottom,14,5,18,"efca8a","")
    if mode!="movie":
        label(bottom,14,33,15,"f3e7d2","1–4   Слева       Q W E R   Справа       Tab   Вид       ← →   Движение       Пробел   Пауза       ↑ ↓   Кадр       Мышь   Поворот и зум")
        label(bottom,14,58,14,"b6c8c0","M  Материал     L  Сетка     B  Снять     T  Подтяжка     G  Решётка     5  Ремни     X  Обмен     0  Сброс     H  Панели     Esc  Выход")
    else:
        label(bottom,14,37,17,"f1e4c9","Устье    /    «Гончая»    ·    примерка в движении")

func _process(dt):
    if not boot and mode=="live":
        if not stopped:clock+=dt*60*speed
        render_frame()
    return false

func key_action(k):
    if k in [KEY_1,KEY_2,KEY_3,KEY_4,KEY_Q,KEY_W,KEY_E,KEY_R]:dual=false
    if k>=KEY_1 and k<=KEY_4:wearer(0,k-KEY_1)
    if k in [KEY_Q,KEY_W,KEY_E,KEY_R]:wearer(1,[KEY_Q,KEY_W,KEY_E,KEY_R].find(k))
    match k:
        KEY_ESCAPE:quit()
        KEY_G:guide=not guide
        KEY_T:
            dual=false
            assisted=not assisted
        KEY_5:
            dual=true
            assisted=true
            wearer(0,1);wearer(1,1)
            set_view(6)
            az=-148.;el=1.;zoom=.88
        KEY_TAB:set_view(fov+1)
        KEY_0:set_view(fov)
        KEY_X:
            if dual:dual=false
            var old=slots[0]
            wearer(0,slots[1]);wearer(1,old)
        KEY_H:hud.visible=not hud.visible
        KEY_LEFT,KEY_RIGHT:
            if fov in [2,3]:set_view(0)
            clip=posmod(clip+(1 if k==KEY_RIGHT else -1),6)
            clock=0.
            stopped=false
        KEY_SPACE:stopped=not stopped
        KEY_L:
            low=not low
            dress()
        KEY_B:
            paint=0 if paint==3 else 3
            dress()
        KEY_M:
            paint=(paint+1)%3
            dress()
        KEY_UP,KEY_DOWN:
            stopped=true
            clock+=1. if k==KEY_UP else -1.
    render_frame()
func handle_control(e):
    if boot or mode!="live":return
    if e is InputEventKey and e.pressed and not e.echo:key_action(e.physical_keycode if e.physical_keycode>0 else e.keycode)
    if e is InputEventMouseMotion and e.button_mask:
        az-=e.relative.x*.45
        el=clamp(el+e.relative.y*.39,-84.,84.)
    if e is InputEventMouseButton and e.pressed:
        if e.button_index==MOUSE_BUTTON_LEFT and e.position.y<85 and hud.visible:
            var which=1 if e.position.x>root.size.x*.5 else 0
            dual=false
            wearer(which,slots[which]+1)
        if e.button_index==MOUSE_BUTTON_WHEEL_UP:zoom=max(.16,zoom*.86)
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom=min(4.,zoom/.86)

func baked_observed(frame_name):
    if slots[0]!=1 or not responds(0):return
    var vp=panes[0]
    var f=FileAccess.open(output.path_join(frame_name+".bin"),FileAccess.WRITE)
    for i in 2:
        var m=vp.pair[i].find_children("*","MeshInstance3D",true,false)[0]
        var baked=m.bake_mesh_from_current_blend_shape_mix()
        var arr=baked.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array
        f.store_32(arr.size())
        f.store_buffer(arr.to_byte_array())
    f.close()

func pack_tf(t):
    var out=[]
    for i in [t.basis.x,t.basis.y,t.basis.z,t.origin]:out.append([i.x,i.y,i.z])
    return out

func photo(name):
    render_frame()
    await process_frame
    await RenderingServer.frame_post_draw
    var n=panes[0]
    var pic=n.vp.get_texture().get_image()
    var tag=ID[slots[0]]+"_"+name
    assert(pic.save_png(output.path_join(tag+".png"))==OK)
    if mode=="capture" and name in ["arm","elbow","wrist","tension","arm_lod","wrist_lod"]:baked_observed(tag)
    records[tag]={"camera":pack_tf(n.camera.global_transform),"span":n.camera.size,"clip":ACTION[clip],
        "frame":clock,"assisted":responds(0),"mode":fov,"low":low,"paint":paint,"right":pack_tf(n.pair[0].transform),
        "left":pack_tf(n.pair[1].transform),"resolution":[pic.get_width(),pic.get_height()]}
    saved+=1

func gallery():
    for k in 4:
        wearer(0,k)
        for setup in [
            ["arm",0,0,33],["flat",0,0,33,-91,3],["tension",6,5,9,-148,1],["profile",0,0,33,-106,7],["turn",1,1,36],
            ["left",1,0,30],["inside",0,0,38,-158,21],["elbow",6,5,9],["wrist",5,5,18],["tip",5,5,15,37,2],
            ["guard",4,2,44],["block",4,3,36],["walk",4,4,22],["step",4,5,15],
            ["front",2,0,0,0,0],["side",2,0,0,-66,10],["back",3,0,0],["high",2,0,0,24,53],
            ["gear",2,0,0,-28,-16],["field16",7,0,33],["field32",8,0,33]]:
            var name=setup[0]
            if mode=="probe" and (k==2 or name not in ["arm","elbow","wrist","front","back","profile"]):continue
            paint=0
            set_view(setup[1])
            clip=setup[2]
            clock=setup[3]
            if setup.size()>4:
                az=setup[4]
                el=setup[5]
            await photo(name)
            if mode=="probe":continue
            if name in ["arm","elbow","wrist","tension"] and k==1:
                assisted=false
                await photo(name+"_static")
                assisted=true
            if name in ["arm","profile","turn","wrist","elbow","front","back","side","gear"]:
                paint=2
                dress()
                await photo(name+"_clay")
            if name in ["arm","front","back","gear","wrist"]:
                paint=1;dress()
                await photo(name+"_old")
                paint=0;low=true;dress()
                await photo(name+"_lod")
            if name in ["arm","wrist","elbow"]:
                paint=3;low=false;dress()
                await photo(name+"_off")
        print("BR_POSES ",ID[k]," ",saved," ",panes[0].sk.get_bone_count())
    var file=FileAccess.open(output.path_join("cameras.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(records))
    file.close()
    print("BR_GALLERY_OK ",saved)
    quit()

func verify():
    for k in [KEY_3,KEY_R,KEY_TAB,KEY_TAB,KEY_L,KEY_M,KEY_X,KEY_B,KEY_B,KEY_1,KEY_W,KEY_RIGHT,KEY_SPACE,KEY_UP,KEY_H,KEY_H,KEY_0]:
        key_action(k)
        if k==KEY_RIGHT:assert(fov==0 and clip==1 and not stopped)
        await process_frame
    assert(slots[0]==0 and slots[1]==1 and fov==0 and clip==1 and stopped)
    key_action(KEY_5)
    assert(dual and not responds(0) and responds(1))
    key_action(KEY_1)
    set_view(0);clip=0;clock=33.
    render_frame()
    await process_frame
    await RenderingServer.frame_post_draw
    var pic=root.get_texture().get_image()
    assert(pic.save_png(output.path_join("live.png"))==OK)
    print("BR_ROOM_OK ",slots," ",clip," ",clock)
    quit()

func movie():
    var shots=[
        [0,1,0,0,24,84,92], [0,1,2,0,0,0,100],
        [2,1,6,5,4,18,70],[1,1,6,5,4,18,70],[0,1,5,5,10,23,70],
        [3,1,0,1,0,144,106],[0,1,4,5,0,38,78]]
    for shot in shots:
        dual=shot[0]==1 and shot[1]==1
        wearer(0,shot[0]);wearer(1,shot[1])
        set_view(shot[2]);clip=shot[3]
        for j in shot[6]:
            var t=float(j)/(shot[6]-1)
            clock=lerpf(shot[4],shot[5],t)
            if fov==2:az=-55.+t*190.
            if fov==4:zoom=1.04
            if dual:az=-148.;el=1.;zoom=.88
            stopped=false
            render_frame()
            await process_frame
            await RenderingServer.frame_post_draw
            var pic=root.get_texture().get_image()
            assert(pic.save_png(output.path_join("f%04d.png"%saved))==OK)
            saved+=1
    print("BR_FILM_OK ",saved)
    quit()
