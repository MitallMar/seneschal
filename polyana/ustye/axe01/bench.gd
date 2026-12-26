extends SceneTree
# E05 • independent GLB inspection on a copy of the shore. UI and tests use the same switches.
const ITEMS := ["ples","stem","rasklin"]
const TITLES := ["I   ·   Плёс","V   ·   Черешок","VII   ·   Расклин"]
const FIELDS := [3,16,32]
const MODES := ["В руке","Поле 16 м","Поле 32 м","Предмет","Хват"]
const MATERIALS := ["Основная отделка","Вторая отделка","Один материал"]
var stage
var home:String
var out_dir:String
var actors:Array=[]
var sockets:Array=[]
var hands:Array=[]
var pieces:Dictionary={}
var loc:Vector3
var stand:Node3D
var softbox:DirectionalLight3D
var grey:=StandardMaterial3D.new()
var hud:CanvasLayer
var title:Label
var note:Label
var sample:=0
var mode:=0
var tone:=0
var angle:=-20.0
var zoom:=1.0
var blind:=false
var warm:=false
var slots:=[0,1,2]
var current:Node3D
var ready:=false
var force_lod:=false
var silhouette:=StandardMaterial3D.new()
var captures:=0

func _initialize():
    launch.call_deferred()

func read_model(file:String)->Node3D:
    var g:=GLTFDocument.new()
    var state:=GLTFState.new()
    var path:=home.path_join(file+".glb")
    if g.append_from_file(path,state)!=OK:
        push_error(path)
        quit(2)
        return null
    return g.generate_scene(state) as Node3D

func label_at(bar:Panel,x:int,y:int,size:int,colour:String)->Label:
    var t:=Label.new()
    bar.add_child(t)
    t.position=Vector2(x,y)
    t.add_theme_font_size_override("font_size",size)
    t.add_theme_color_override("font_color",Color(colour))
    return t

func banner(pos:Vector2,extent:Vector2)->Panel:
    var bg:=StyleBoxFlat.new()
    bg.bg_color=Color("101d1cf2")
    bg.border_color=Color("a08351")
    bg.border_width_left=4
    var bar:=Panel.new()
    bar.add_theme_stylebox_override("panel",bg)
    hud.add_child(bar)
    bar.position=pos
    bar.size=extent
    return bar

func interface():
    hud=CanvasLayer.new()
    root.add_child(hud)
    var bar:=banner(Vector2(34,30),Vector2(536,120))
    title=label_at(bar,24,12,34,"f3e7d0")
    note=label_at(bar,24,69,21,"d7bb85")
    var keys:=banner(Vector2(34,957),Vector2(1816,96))
    label_at(keys,24,10,22,"f3e7d0").text="1   2   3    Выбор      /      Tab    Вид      /      M    Материал      /      L    Свет      /      Пробел    Перемешать без подписей      /      R    Открыть названия"
    label_at(keys,24,51,21,"afc1b4").text="←   →    Сменить топор       ·       Мышь    Вращать       ·       Колесо    Масштаб       ·       F    Оборот       ·       0    Вернуть камеру       ·       H    Панели       ·       Esc    Выход"

func launch():
    var args:=OS.get_cmdline_user_args()
    home=args[0] if args.size() else ProjectSettings.globalize_path("res://..")
    out_dir=args[1] if args.size()>1 else ""
    stage=load("res://still.gd").new()
    root.add_child(stage)
    stage.build(false)
    stage.people[0].visible=false
    loc=stage.people[0].position
    stand=Node3D.new()
    stage.add_child(stand)
    stand.position=Vector3(0,120,0)
    softbox=stage.directional(Vector3(-2,3,7),"f4f6ff",.71,false)
    grey.albedo_color=Color("848580")
    grey.roughness=.69
    silhouette.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    silhouette.albedo_color=Color("dfdcd2")
    for level in ["near","far"]:
        var actor:=read_model("figure/"+level)
        if not actor:return
        stage.add_child(actor)
        actor.visible=false
        actor.position=loc
        var socket=actor.find_child("SOCKET",true,false)
        if socket==null or actor.find_child("E02",true,false) or not actor.find_child("E11",true,false):
            push_error("Check socket, shield and previous sword")
            quit(3)
            return
        actors.append(actor)
        sockets.append(socket)
        hands.append(socket.transform)
        for slug in ITEMS:
            for paint in ["steel","special"]:
                var path:String="items/"+slug+"/"+paint+("_lod" if level=="far" else "")
                var piece:=read_model(path)
                if not piece:return
                socket.add_child(piece)
                piece.visible=false
                var meshes=piece.find_children("*","MeshInstance3D",true,false)
                if meshes.size()!=1 or meshes[0].mesh.get_surface_count()!=1:
                    push_error("Check surfaces "+path)
                    quit(4)
                    return
                var mat=meshes[0].mesh.surface_get_material(0)
                if mat==null or not mat.albedo_texture or not mat.normal_texture or not mat.metallic_texture:
                    push_error("Check material "+path)
                    quit(5)
                    return
                pieces[path]=piece
                print("HAND ",path," tris=",meshes[0].mesh.get_faces().size()/3," grip=",socket.position)
    interface()
    ready=true
    refresh()
    if out_dir!="":await shoot()

func refresh():
    var index:int=slots[sample]
    var lod:int=1 if mode in [1,2] or force_lod else 0
    var path:String="items/"+ITEMS[index]+"/"+("special" if tone==1 else "steel")+("_lod" if lod else "")
    if current:current.visible=false
    current=pieces[path]
    var solo:=mode==3
    var parent:Node3D=stand if solo else sockets[lod]
    if current.get_parent()!=parent:current.reparent(parent,false)
    current.visible=true
    var mesh:MeshInstance3D=current.find_children("*","MeshInstance3D",true,false)[0]
    mesh.material_override=grey if tone==2 else null
    mesh.mesh.surface_get_material(0).metallic=.38 if mode in [1,2] else 1.0
    for i in 2:
        actors[i].visible=i==lod and not solo
        actors[i].rotation.y=deg_to_rad(angle)
        if sockets[i].transform!=hands[i]:
            push_error("Grip changed")
            quit(6)
    stand.rotation.y=deg_to_rad(angle+20.)
    stage.key_light.light_color=Color("ffb566" if warm else "fff0dc")
    stage.air.ambient_light_energy=.21 if warm else .39
    stage.back_light.light_energy=.68 if warm else 1.1
    stage.air.background_color=Color("1a2426")
    softbox.visible=solo
    if solo:
        stage.air.ambient_light_energy=.53
        softbox.light_energy=.17 if tone==2 else .58
        stage.look(stand.position+Vector3(-.03,.22,0),.78*zoom,0,6)
    elif mode==4:
        stage.look(sockets[lod].global_position+actors[lod].basis*Vector3(-.14,.14,.08),.94*zoom,0,11)
    else:
        stage.look(loc+Vector3(0,.91,0),FIELDS[mode]*zoom,0,[15,49,54][mode])
    title.text=("Образец  "+str(sample+1)+"  /  3") if blind else TITLES[index]
    note.text=MODES[mode]+"  ·  "+MATERIALS[tone]+("  ·  Тепло" if warm else "")

func choose(key:int):
    match key:
        KEY_1,KEY_2,KEY_3:sample=key-KEY_1
        KEY_LEFT:sample=(sample+2)%3
        KEY_RIGHT:sample=(sample+1)%3
        KEY_TAB:
            mode=(mode+1)%5
            zoom=1.
        KEY_M:tone=(tone+1)%3
        KEY_L:warm=not warm
        KEY_H:hud.visible=not hud.visible
        KEY_F:angle+=180.
        KEY_0:
            angle=-20.
            zoom=1.
        KEY_SPACE:
            var prev:=slots.duplicate()
            while prev==slots:slots.shuffle()
            blind=true
            sample=0
        KEY_R:
            if blind:blind=false
            else:
                sample=slots[sample]
                slots=[0,1,2]
        KEY_ESCAPE:quit()
        _:return
    refresh()

func _input(event):
    if not ready or out_dir!="":return
    if event is InputEventKey and event.pressed and not event.echo:
        choose(event.physical_keycode if event.physical_keycode else event.keycode)
    if event is InputEventMouseMotion and event.button_mask&MOUSE_BUTTON_MASK_LEFT:
        angle+=event.relative.x*.38
        refresh()
    if event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.86 if event.button_index==MOUSE_BUTTON_WHEEL_UP else 1.163),.38,1.8)
        refresh()

func frame(label:String,region:Rect2i):
    refresh()
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    var img:=root.get_texture().get_image()
    if img.get_size()!=Vector2i(1920,1080) or img.get_region(region).save_png(out_dir.path_join(label+".png"))!=OK:
        push_error("Could not save frame "+label)
        quit(7)
        return
    captures+=1

func shoot():
    var full:=Rect2i(0,0,1920,1080)
    var close:=Rect2i(530,82,860,916)
    var field:=Rect2i(656,358,608,364)
    await frame("interface",full)
    choose(KEY_SPACE)
    choose(KEY_2)
    choose(KEY_M)
    choose(KEY_TAB)
    var saved=current
    if not blind or title.text.contains("Плёс") or mode!=1 or tone!=1 or current!=pieces["items/"+ITEMS[slots[1]]+"/special_lod"]:
        quit(8)
        return
    await frame("blind",full)
    choose(KEY_R)
    if current!=saved or blind:
        quit(9)
        return
    choose(KEY_R)
    choose(KEY_H)
    for j in 3:
        sample=j
        for t in 3:
            tone=t
            var paint:String=["steel","special","clay"][t]
            var name:String=ITEMS[j]+"_"+paint
            mode=3
            angle=-20.
            await frame(name+"_solo",Rect2i(420,0,1080,1080))
            for direction in ["front","back"]:
                angle=-20. if direction=="front" else 161.
                mode=0
                await frame(name+"_near_3_"+direction,close)
                if t==0:
                    mode=4
                    await frame(name+"_grip_"+direction,close)
                    warm=true
                    mode=0
                    await frame(name+"_warm_"+direction,close)
                    warm=false
                for m in 3:
                    mode=m
                    var id:String=name+"_far_"+str(FIELDS[m])+"_"+direction
                    force_lod=m==0
                    await frame(id,close if m==0 else field)
                    force_lod=false
    for j in 3:
        sample=j
        tone=2
        mode=3
        angle=-20.
        refresh()
        var part:MeshInstance3D=current.find_children("*","MeshInstance3D",true,false)[0]
        part.material_override=silhouette
        for i in 4:await process_frame
        await RenderingServer.frame_post_draw
        var piece_img:=root.get_texture().get_image().get_region(Rect2i(420,0,1080,1080))
        if piece_img.save_png(out_dir.path_join(ITEMS[j]+"_outline.png"))!=OK:
            quit(12)
            return
        captures+=1
    await measure()
    print("AXE_OK models=",pieces.size()," frames=",captures)
    quit()

func measure():
    var aperture:=Rect2i(832,430,256,220)
    var high:=StandardMaterial3D.new()
    high.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    high.albedo_color=Color.WHITE
    var low:=high.duplicate() as StandardMaterial3D
    low.albedo_color=Color.BLACK
    for j in 3:
        sample=j
        tone=0
        for direction in ["front","back","turn"]:
            angle={"front":-20.,"back":161.,"turn":38.}[direction]
            for m in [1,2]:
                mode=m
                refresh()
                var id:String=ITEMS[j]+"_steel_far_"+str(FIELDS[m])+"_"+direction
                if direction=="turn":await frame(id,Rect2i(656,358,608,364))
                var part:MeshInstance3D=current.find_children("*","MeshInstance3D",true,false)[0]
                for mat in [high,low]:
                    part.material_override=mat
                    for i in 3:await process_frame
                    await RenderingServer.frame_post_draw
                    var region:=root.get_texture().get_image().get_region(aperture)
                    if region.save_png(out_dir.path_join("mask_"+id+("_white" if mat==high else "_black")+".png"))!=OK:
                        quit(11)
                        return
                part.material_override=null
