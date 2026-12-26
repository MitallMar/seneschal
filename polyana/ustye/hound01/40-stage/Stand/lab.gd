extends Node3D
## Interactive inspection, comparison and a turn-based rehearsal.
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
const Group=preload("res://pack.gd")
const Exchange=preload("res://exchange.gd")
const PanelUI=preload("res://ui/desk.gd")
const MODES=["Модель","Мерка","Поединок","Стая"]
const SIZES=[2.76,16.,32.]
const SPEEDS=[.25,.5,1.]
const NAMES={
    "strike":"Бросок и укус","miss":"Промах","alert":"Настороженность","walk":"Шаг","trot":"Рысь",
    "run":"Бег","start":"Разгон","stop":"Торможение","prepare":"Подготовка","bite":"Укус с места",
    "interrupt":"Срыв атаки","hit":"Ответ на удар","fall":"Падение","left90":"Налево 90°",
    "right90":"Направо 90°","left180":"Налево 180°","right180":"Направо 180°",
    "walkIn":"Выход на шаг","walkOut":"Остановка с шага","trotIn":"Выход на рысь",
    "trotOut":"Остановка с рыси","walkTrot":"Шаг  →  Рысь","trotWalk":"Рысь  →  Шаг",
    "trotRun":"Рысь  →  Бег","runTrot":"Бег  →  Рысь"
}
const REEL=["Бросок","Погоня","Промах","Смена аллюра","Разворот","Матёрая · бег","Матёрая · укус"]
var field
var roster={}
var animal
var team
var archive
var ruler
var action
var ui
var books={}
var textures={}
var lod="H"
var maps="4k"
var mode=0
var view=0
var clip_index=0
var choice_open=false
var timer=0.
var paused=false
var speed_id=1
var azimuth=224.
var tilt=34.
var span=2.76
var offset=Vector3.ZERO
var track
var named=[]
var show_info=false
var layer=0
var crowd=6
var contrast
var dark
var frozen=false
var looking=false
var dragging=false
var matte=StandardMaterial3D.new()

func _ready():
    field=Location.new()
    add_child(field)
    field.build()
    books.motion=Actor.data()
    books.mature=Actor.data("mature")
    named=REEL+NAMES.keys()
    archive=field.stand_in("hound")
    ruler=field.stand_in("radan")
    archive.position.x=2.27
    ruler.position.x=-2.
    matte.albedo_color=Color("656981")
    matte.roughness=.74
    contrast=StandardMaterial3D.new()
    contrast.albedo_color=Color("999086")
    contrast.roughness=.81
    dark=StandardMaterial3D.new()
    dark.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    dark.albedo_color=Color("0f1318")
    ui=PanelUI.new()
    ui.host=self
    add_child(ui)
    set_mode(0)
    print("READY Hound ",animal.triangles," / ",books.motion.clips.size()," clips")

func is_elder():
    return mode==0 and clip_index in [5,6]

func build_animal():
    var kind="E" if is_elder() else lod
    if not roster.has(kind):
        var a=Actor.new()
        field.add_child(a)
        a.setup(kind,"",books.mature if kind=="E" else books.motion)
        a.contact_shade(true)
        roster[kind]=a
    animal=roster[kind]
    for k in roster:roster[k].visible=(kind==k and mode!=3)
    if kind=="E":animal.override_paint(matte)
    else:
        if not textures.has(maps): textures[maps]=Actor.paint(maps)
        animal.dress(maps,textures[maps])
        if layer==1:animal.override_paint(contrast)
        if layer==2:animal.override_paint(dark)
    if not action:action=Exchange.new().build(field,animal)
    action.dog=animal
    action.guard.actor.visible=mode==2
    ruler.visible=mode==1
    archive.visible=mode==1
    if team:
        team.free()
        team=null
    if mode==3:
        team=Group.new()
        field.add_child(team)
        team.make(crowd,lod,maps,books.motion,true)
    field.set_cove(mode==0 and view==0)

func set_mode(id):
    track=null
    mode=posmod(id,MODES.size())
    layer=0
    timer=0.
    paused=false
    show_info=false
    view=1 if mode==3 else 0
    speed_id=1 if mode==0 else 2
    build_animal()
    set_view(view)
    reset_take()

func set_view(index):
    view=posmod(index,3)
    field.set_cove(mode==0 and view==0)
    offset=Vector3.ZERO
    if mode==3 and view==0:view=1
    span=SIZES[view]
    azimuth=[224.,206.,282.,222.][mode]
    tilt=49. if view==1 else (54. if view==2 else [34.,26.,22.,39.][mode])
    if view==0:
        if mode==1:span=4.47
        if mode==2:span=3.63
        if is_elder():span=3.83
    update_pose()

func reset_take():
    timer=0.
    track=null
    paused=false
    choice_open=false
    if mode==0:
        match clip_index:
            0:track=animal.route(["prepare","strike","alert"])
            1:track=animal.route(["alert","start","run","run","stop","prepare","strike","alert"])
            2:track=animal.route(["prepare","miss","alert"])
            3:track=animal.route(["walkIn","walk","walkTrot","trot","trotRun","run","runTrot","trot","trotWalk","walk","walkOut"])
            4:track=animal.route(["left90","right180","left90","alert"])
            5:track=animal.route(["run","run"])
            6:track=animal.route(["bite"])
            _:track=animal.route([named[clip_index]])
    if mode==2:action.reset(true)
    update_pose()

func active_length():
    if mode==0 and track:return track.length
    if mode==2:return action.duration()
    if mode==3 and team:return team.cycle
    return books.motion.clips.alert.duration

func clip_label():
    if mode==0:
        if clip_index<REEL.size():return named[clip_index]
        return NAMES[named[clip_index]]
    if mode==1:return "Сравнение в одном масштабе"
    if mode==2:return action.caption()
    return "%d зверей" % crowd

func detail():
    if mode==0:
        if is_elder():return "Матёрая   ·   Проверка скелета без окраски"
        return NAMES.get(animal.phase,animal.phase)
    if mode==1:return "Слева архивная Гончая, в центре новая. Рост бойца 1,75 м"
    if mode==2:
        if action.finished:return "Обмен завершён. Повторите с другим решением"
        return "Время решения не ограничено" if choice_open else ("Сближение" if action.at<0. else "Проверка реакции")
    return "Шесть оттенков на общих картах"

func update_pose():
    if not animal:return
    var focus=Vector3(0.,.492,0.)
    match mode:
        0:
            if track:
                animal.sample(track,timer)
                # A continuous tracking shot, also for the separate, in-place cycles.
                if clip_index>=REEL.size() or is_elder():
                    if animal.clips[animal.phase].loop:animal.position=Vector3.ZERO
                if is_elder():focus.y=.83
                focus+=animal.position
                if span<2.1:
                    var skull=Vector3(0.,.773,-.889) if not is_elder() else Vector3(0.,1.14,-1.27)
                    focus=focus.lerp(animal.marker("Head",skull),1.-smoothstep(1.03,2.1,span))
                elif animal.phase=="fall":
                    focus.y-=.14*smoothstep(.22,.6,animal.local_sec)
        1:
            animal.pose("alert",timer)
            focus.y=.73
        2:
            if view==0:
                focus=Vector3(0.,.58,0.)
                focus.z=lerpf(animal.position.z-.27,-1.38,smoothstep(-3.,-.3,-animal.position.z))
            else:focus=Vector3(0.,.61,2.7)
            if span<2.1:focus=action.point+Vector3.UP*.17
        3:
            if team:team.apply(timer)
    field.look(focus+offset,span,azimuth,tilt)
    if ui:ui.queue_redraw()

func advance(elapsed):
    if mode==2:
        action.tick(elapsed)
        timer=action.clock
        choice_open=action.waiting
        if choice_open or action.finished:paused=true
    else:
        timer=fposmod(timer+elapsed,active_length())
    update_pose()

func _process(delta):
    if paused or frozen:return
    advance(minf(.1,delta)*SPEEDS[speed_id])

func select_clip(id):
    track=null
    clip_index=posmod(id,named.size())
    if mode!=0:set_mode(0)
    else:
        build_animal()
        if view==0 and (is_elder() or span==3.83):set_view(0)
        reset_take()

func scrub(fraction):
    if mode==2:return
    paused=true
    timer=clampf(fraction,0.,1.)*active_length()
    update_pose()

func respond(id):
    if mode!=2 or not choice_open:return
    if action.choose(["strike","miss","interrupt"][id]):
        choice_open=false
        paused=false
        advance(0.)

func command(key):
    match key:
        "play":
            if mode==2 and action.finished:reset_take()
            elif not choice_open:paused=not paused
        "restart":reset_take()
        "back","next":
            var step=-1 if key=="back" else 1
            if mode==0:select_clip(clip_index+step)
            elif mode==3:
                crowd=24 if crowd==6 else 6
                build_animal()
                reset_take()
            elif mode==2:reset_take()
            else:set_view(view+step)
        "light":field.set_light(not field.warm)
        "lod":
            if not is_elder():
                lod={"H":"M","M":"L","L":"H"}[lod]
                build_animal()
                if mode==2:action.seek(timer)
        "map":
            if not is_elder():
                maps={"4k":"1k","1k":"2k","2k":"4k"}[maps]
                build_animal()
                if mode==2:action.seek(timer)
        "material":
            if mode!=3 and not is_elder():
                layer=posmod(layer+1,3)
                build_animal()
                if mode==2:action.seek(timer)
        "speed":speed_id=posmod(speed_id+1,3)
        "info":show_info=not show_info
        "clean":ui.visible=not ui.visible
        "tick":
            if not choice_open and (mode!=2 or not action.finished):
                paused=true
                advance(1./60.)
        "prev":
            if mode!=2:scrub((timer-1./60.)/active_length())
        _:
            if key.begins_with("mode"):set_mode(int(key.right(1)))
            if key.begins_with("view"):set_view(int(key.right(1)))
            if key.begins_with("answer"):respond(int(key.right(1)))
    update_pose()

func _input(e):
    if frozen:return
    if e is InputEventKey and e.pressed and not e.echo:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        var binds={KEY_1:"mode0",KEY_2:"mode1",KEY_3:"mode2",KEY_4:"mode3",KEY_SPACE:"play",KEY_LEFT:"back",KEY_RIGHT:"next",KEY_R:"restart",KEY_F:"light",KEY_G:"lod",KEY_T:"map",KEY_M:"material",KEY_H:"clean",KEY_F1:"info",KEY_V:"speed",KEY_PERIOD:"tick",KEY_COMMA:"prev",KEY_Q:"answer0",KEY_W:"answer1",KEY_E:"answer2",KEY_Z:"view0",KEY_X:"view1",KEY_C:"view2"}
        if k==KEY_ESCAPE:
            if show_info:command("info")
            elif not ui.visible:command("clean")
            else:get_tree().quit()
        if binds.has(k):command(binds[k])
    if e is InputEventMouseButton:
        if e.button_index==MOUSE_BUTTON_LEFT:
            if not e.pressed:
                dragging=false
                looking=false
            else:
                var cmd=ui.find_command(e.position) if ui.visible else ""
                if cmd=="scrub":
                    dragging=true
                    scrub(ui.fraction(e.position))
                elif not cmd.is_empty():command(cmd)
                else:looking=true
        elif e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            span=clampf(span*(.87 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.87),.65,40.)
            update_pose()
    if e is InputEventMouseMotion:
        if dragging:scrub(ui.fraction(e.position))
        if looking:
            azimuth-=e.relative.x*.3
            tilt=clampf(tilt+e.relative.y*.24,3.,84.)
            update_pose()
        if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            offset+=(-field.cam.global_basis.x*e.relative.x+field.cam.global_basis.y*e.relative.y)*span/1080.
            update_pose()
