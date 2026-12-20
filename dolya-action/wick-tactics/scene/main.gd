extends Node3D
const Game=preload("res://tactics.gd")
const Ground=preload("res://ground.gd")
const HUD=preload("res://hud.gd")
const Actors=preload("res://actors.gd")
const Terrain=preload("res://terrain.gd")
const Props=preload("res://landmarks.gd")

var sim=Game.new()
var g=Ground.new()
var b={"danger":true}
var job={}
var lens=Camera3D.new()
var land=Terrain.new()
var props=Props.new()
var people=Actors.new()
var sound=preload("res://foley.gd").new()
var hud=HUD.new()
var layer=CanvasLayer.new()
var poses=[]
var flashes=[]
var floats=[]
var movement={}
var yaw=-PI/2.
var zoom=22.3
var focus=Vector2.ZERO
var offset=Vector2.ZERO
var cursor=Vector2(-1,-1)
var dragging=false
var held={}
var show_names=false
var mode=""
var modal=""
var banner=""
var banner_time=0.
var timer=0.
var elapsed=0.
var last_rev=-1
var inspected=-1
var checks=false
var freeze=false
var action_actor=-1
var reported=false
var ground_ready=false

func _ready():
    checks="--wick-check" in OS.get_cmdline_user_args()
    var screen_size=DisplayServer.screen_get_usable_rect().size
    if DisplayServer.get_name()!="headless" and not "--fixed" in OS.get_cmdline_user_args() and get_window().mode==Window.MODE_WINDOWED:
        var w=mini(1600,mini(screen_size.x-42,floori((screen_size.y-75)*16./9.)))
        if w>=840:
            get_window().size=Vector2i(w,roundi(w*9./16.))
            get_window().move_to_center()
    get_window().min_size=Vector2i(850,478)
    if not g.load_map() or not sim.setup(g):
        push_error("Нужна карта 3262, ярус I")
        return
    focus=sim.map.mid
    add_child(lens)
    lens.projection=Camera3D.PROJECTION_ORTHOGONAL
    lens.near=.1
    lens.far=190.
    lens.current=true
    add_child(land)
    land.setup(g)
    add_child(people)
    people.setup(g)
    add_child(props)
    props.g=g
    props.rng.seed=391
    props.sample({"id":"seam","pos":sim.map.vein,"dir":sim.map.down,"kind":"rare"})
    props.mineral.seam[0].visible=true
    place_lights()
    add_child(sound)
    sound.setup()
    add_child(layer)
    layer.add_child(hud)
    hud.setup(self)
    reset(0,0,false)
    ground_ready=true
    if checks:
        var verifier=load("res://verify.gd").new()
        add_child(verifier)
        verifier.call_deferred("run",self)

func lamp(p,col,energy,reach,lift):
    var l=OmniLight3D.new()
    add_child(l)
    l.position=g.point(p,lift)
    l.light_color=Color(col)
    l.light_energy=energy
    l.omni_range=reach
    l.omni_attenuation=1.0

func place_lights():
    lamp(sim.map.home,"ffbe6e",3.9,8.,2.8)
    lamp(sim.map.at(-3,6),"ffd6a8",2.5,11.,4.7)
    lamp(sim.map.at(3.2,5.5),"ffd6bd",2.6,10.,4.4)
    for x in [-10.2,10.2]:
        lamp(sim.map.at(x,5.4),"e4b18e",3.5,10.,4.4)
        lamp(sim.map.at(x,10.2),"75b8e4",3.4,8.,3.8)
    lamp(sim.map.at(0.,13.),"8db8ce",3.4,12.,5.)
    for sign_x in [-1,1]:
        var at=sim.map.exit_at+sim.map.down*sign_x*1.35
        var root=props.group(at)
        props.mount(root,"beacon",1.)
    for glow in props.lamps:
        glow[0].light_energy=1.9
    lamp(sim.map.exit_at,"84dcc6",1.95,6.,2.1)

func reset(layout,seed_id,depth,wounded=false):
    sim.reset(layout,seed_id,depth,wounded)
    mode=""
    modal=""
    held.clear()
    freeze=false
    movement={}
    flashes=[]
    floats=[]
    for f in people.effects:
        if is_instance_valid(f.node):f.node.queue_free()
    people.effects.clear()
    banner=""
    banner_time=0.
    timer=0.
    elapsed=0.
    action_actor=-1
    inspected=-1
    last_rev=-1
    reported=false
    hud.page=0
    hud.preview={}
    hud.log_offset=0
    hud.hot=""
    for i in people.figures:
        var f=people.figures[i]
        f.prev=sim.units[i].pos
        f.fall=0.
        f.mine=0.
        f.shield=0.
        f.pace=0.
    sync_camera(true)
    refresh_view(.001)
    hud.queue_redraw()

func sync_camera(home=false):
    if home:
        offset=Vector2.ZERO
        yaw=-PI/2.
        zoom=22.3
    var c=sim.map.mid+offset+Vector2.DOWN.rotated(-yaw)*1.25
    var p=g.point(c,.5)
    lens.size=zoom
    lens.position=p+Vector3(0,73.,48.).rotated(Vector3.UP,yaw)
    lens.look_at(p,Vector3.UP)

func screen(q,lift=.12):
    return lens.unproject_position(g.point(q,lift))

func point(pixel):
    var start=lens.project_ray_origin(pixel)
    var dir=lens.project_ray_normal(pixel)
    var y=g.altitude(focus)
    var q=Vector2.ZERO
    for i in 4:
        var pos=start+dir*((y-start.y)/dir.y)
        q=Vector2(pos.x,pos.z)
        if not g.open(q,0.):break
        y=g.altitude(q)
    return q

func at_actor(pixel,dead=false):
    var best=clampf(615./zoom,18.,53.)
    var id=-1
    for u in poses:
        if u.gone or (u.hp<=0 and (not dead or u.id>=6)):continue
        var p=screen(u.pos,1.94 if u.id<6 else 1.6)
        var q=screen(u.pos,.06)
        var d=pixel.distance_to(Geometry2D.get_closest_point_to_segment(pixel,p,q))
        if d<best:
            best=d
            id=u.id
    return id

func hero():
    return poses[maxi(0,sim.active)] if not poses.is_empty() else sim.units[0]

func refresh_view(dt):
    poses=[]
    var visible_units=[]
    var eyes=PackedVector2Array()
    for u in sim.units:
        var pose=u.duplicate()
        pose["attack"]=maxf(0.,u.get("anim",0.)-dt*2.7)
        u["anim"]=pose.attack
        u["hurt"]=maxf(0.,u.get("hurt",0.)-dt*4.)
        pose["hit"]=u.hurt
        pose["moving"]=false
        pose["working"]=u.work and sim.phase=="fight" and u.hp>0
        pose["guard"]=u.id<2 and u.rp>0
        pose["wind"]=.58 if u.wind else .0
        pose["wind_to"]=u.aim
        pose["wind_radius"]=u.get("radius",2.42)
        pose["slow"]=1. if u.pin or u.locked else .0
        pose["rage"]=u.kind=="brute" and u.hp<80
        pose["packed"]=false
        if movement and movement.id==u.id:
            var part=sim.map.cut(movement.from,movement.path,movement.len*(1.-timer/movement.total))
            pose.pos=part[-1] if part else movement.from
            pose.face=(part[-2] if part.size()>1 else movement.from).direction_to(pose.pos)
            if pose.face==Vector2.ZERO:pose.face=movement.from.direction_to(u.pos)
            pose.moving=true
        poses.append(pose)
        if not u.gone:
            visible_units.append(pose)
            if u.id<6 and u.hp>0:eyes.append(pose.pos)
    if eyes.is_empty():eyes.append(focus)
    land.set_observers(eyes)
    land.update_view(focus,lens,dt)
    var sel=sim.group if sim.phase=="fight" else []
    people.update_view(visible_units,sim.active,sel,flashes,dt)
    b.danger=sim.phase=="fight"
    props.mineral.seam[1].visible=sim.mined<sim.PICK_GOAL
    sound.update_sound(self,flashes,dt)
    flashes=[]
    for f in floats:f.age+=dt
    while floats and floats[0].age>1.17:floats.pop_front()

func capture():
    for fx in sim.impacts:
        var u=sim.units[fx.id]
        if fx.type in ["slash","arrow","magic"]:u["anim"]=1.
        if fx.type in ["kill","hit","down"]:u["hurt"]=1.
        if fx.type=="pick":
            sound.cue("find")
        else:flashes.append(fx)
        if fx.type in ["kill","hit","down","heal","block","pick"]:
            var word="−%d"%fx.amount
            var paint=Color("ffb39a") if u.id<6 else Color("fff2d6")
            if fx.type=="block":
                word="БЛОК" if fx.amount>0 else "+ защита"
                paint=Color("a1edd2")
            if fx.type=="pick":
                word="Фитилёк  %d/3"%sim.mined
                paint=Color("ffdf8b")
            if fx.type=="heal":
                word="+%d"%fx.amount
                paint=Color("97edb6")
            floats.append({"pos":fx.pos,"age":0.,"text":word,"color":paint})
    sim.impacts.clear()
    timer=sim.delay
    sim.delay=0.
    if sim.motion:
        movement=sim.motion.duplicate()
        movement["total"]=maxf(.001,timer)
        sim.motion={}
    if sim.phase=="over" and not reported:
        reported=true
        mode=""
        sound.cue("return")

func locked():
    return timer>.001 or not sim.jobs.is_empty() or not sim.prompt.is_empty()

func manual():
    return sim.phase=="fight" and sim.active>=0 and sim.active<6 and not sim.retreating and not sim.auto_party and not locked()

func _process(dt):
    if not ground_ready:return
    var scroll=Vector2(float(held.has(KEY_D) or held.has(KEY_RIGHT))-float(held.has(KEY_A) or held.has(KEY_LEFT)),float(held.has(KEY_S) or held.has(KEY_DOWN))-float(held.has(KEY_W) or held.has(KEY_UP)))
    if modal=="" and scroll!=Vector2.ZERO:
        offset=(offset+scroll.rotated(-yaw)*dt*zoom*.65).limit_length(15.)
        sync_camera()
    if not freeze and modal=="":
        var speed=sim.settings.speed
        var d=minf(dt,.09)*speed
        if sim.phase=="fight":elapsed+=dt
        banner_time=maxf(0.,banner_time-dt)
        timer=maxf(0.,timer-d)
        if timer<=0.:
            movement={}
            if sim.impacts or sim.motion or sim.delay>0.:
                capture()
            else:
                for k in range(10):
                    if not sim.run_next():break
                    capture()
                    if timer>0. or sim.prompt or sim.phase!="fight":break
        if sim.rev!=last_rev:
            if sim.active!=action_actor or sim.phase=="over":
                mode=""
                action_actor=sim.active
            last_rev=sim.rev
            if sim.alive(sim.active):
                var pos=screen(sim.units[sim.active].pos,1.)
                if sim.phase=="fight" and not Rect2(46,156,1508,492).has_point(pos) and not dragging:
                    offset=(sim.units[sim.active].pos-focus).limit_length(15.)
                    sync_camera()
        refresh_view(d)
    if is_instance_valid(hud):hud.queue_redraw()

func say(s):
    banner=s
    banner_time=2.2

func open_sheet(key):
    mode=""
    modal=key
    held.clear()
    dragging=false
    hud.page=0
    hud.log_offset=0
    hud.queue_redraw()

func select_actor(id):
    if sim.choose(id):
        mode=""
        banner_time=0.
        return true
    return false

func command(verb,q=Vector2.INF,target=-1):
    if locked():return false
    var i=sim.active
    if sim.apply_order(i,verb,q,target):
        banner_time=0.
        mode=""
        if sim.phase=="setup":capture()
        return true
    say(sim.note)
    return false

func toggle_bot():
    if sim.phase!="fight":return
    if sim.retreating:
        sim.retreating=false
        sim.ai_held=true
        say("Отход остановлен. Уже ушедшие не вернутся.")
    else:
        sim.auto_party=not sim.auto_party
        sim.ai_held=not sim.auto_party
        say("Весь отряд действует сам" if sim.auto_party else "Управление возвращено вам")
    mode=""

func press(key):
    sound.cue("click")
    banner_time=0.
    if key=="close":open_sheet("");return
    if key=="retry":
        reset(sim.formation,sim.seed_no,sim.veteran,sim.fatigued)
        return
    if key=="other":
        reset(sim.formation,(sim.seed_no+1)%10,sim.veteran,sim.fatigued)
        return
    if key=="next_help":hud.page=1-hud.page;return
    if key=="help" or key=="log" or key=="retry_menu" or key=="withdraw_menu":
        open_sheet(key)
        return
    if key=="home":sync_camera(true);return
    if key=="go":
        open_sheet("")
        sim.request_withdraw()
        return
    if key=="quit":get_tree().quit();return
    if key=="pause":
        freeze=not freeze
        held.clear()
        return
    if key=="speed":
        sim.settings.speed=2 if sim.settings.speed==1 else (4 if sim.settings.speed==2 else 1)
        return
    if key=="ask":
        if sim.settings.ignore:
            sim.settings.ignore=false
        elif sim.settings.prompt:
            sim.settings.prompt=false
            sim.settings.ignore=true
        else:sim.settings.prompt=true
        sim.rev+=1
        return
    if key in ["auto","auto_stop"]:toggle_bot();return
    if key=="switch_ai" and inspected>=0 and inspected<6:
        sim.units[inspected].auto=not sim.units[inspected].auto
        if not sim.units[inspected].auto:sim.auto_party=false
        sim.ai_held=false
        open_sheet("")
        return
    if key=="label":
        show_names=not show_names
        return
    if key=="restart_pause":
        freeze=false
        open_sheet("retry_menu")
        return
    if key.begins_with("answer_"):
        if sim.answer(key.substr(7)):capture()
        return
    if key.begins_with("unit_"):
        var id=int(key.substr(5))
        if mode in ["delay","borrow"]:
            if sim.postpone(sim.active,id,mode=="borrow"):mode=""
            else:say("Выберите более позднее место в очереди после врага.")
        elif manual() and (mode in ["attack","tech","bandage"] or (id>=6 and mode=="")):
            command(mode if mode!="" else "attack",sim.units[id].pos,id)
        elif not locked() and not select_actor(id):
            inspected=id
            open_sheet("unit")
        return
    if locked():return
    if sim.phase=="setup":
        match key:
            "start":sim.start();mode=""
            "layout":reset(1-sim.formation,sim.seed_no,sim.veteran,sim.fatigued)
            "deep":sim.veteran=not sim.veteran
            "wounded":reset(sim.formation,sim.seed_no,sim.veteran,not sim.fatigued)
        return
    if not manual():return
    var i=sim.active
    match key:
        "bot":
            sim.units[i].auto=not sim.units[i].auto
            sim.ai_held=false
        "end":
            mode=""
            if i==3 and sim.units[i].work and sim.units[i].ap==2 and sim.nearby_vein(sim.units[i]):
                if command("mine"):sim.jobs.append({"op":"end","id":i})
            else:sim.pass_turn(i)
        "attack","tech","bandage","face","watch","delay","borrow":
            mode="" if mode==key else key
        "reserve","all","break","mine","sprint":command(key)
        "cycle":
            var ix=sim.group.find(i)
            select_actor(sim.group[(ix+1)%sim.group.size()])

func click_ground(at,button):
    var id=at_actor(at,true)
    var q=point(at)
    if button==MOUSE_BUTTON_RIGHT:
        if mode!="":mode="";return
        if id>=0:
            inspected=id
            open_sheet("unit")
            return
    if not Rect2(0,110,1600,607).has_point(at):return
    if locked() or sim.phase=="over":return
    if sim.phase=="setup":
        if id>=0 and id<6:select_actor(id)
        else:command("walk",q)
        return
    if not manual():return
    if mode in ["delay","borrow"]:
        if id>=0:press("unit_%d"%id)
        return
    if mode in ["face","watch"]:command(mode,q);return
    if id>=0:
        if mode!="" or id>=6:command(mode if mode!="" else "attack",q,id)
        elif not sim.alive(id):command("aid",q,id)
        elif not select_actor(id):say("Сейчас доступны только союзники в подсвеченной группе.")
    elif mode=="":command("walk",q)
    else:say("Укажите цель или отмените приказ правой кнопкой.")

func _input(e):
    if not ground_ready:return
    if e is InputEventMouse:
        cursor=e.position
        hud.mouse=cursor
    if e is InputEventMouseMotion:
        if dragging and modal=="":
            yaw-=e.relative.x*.006
            sync_camera()
        return
    if e is InputEventMouseButton:
        if e.button_index==MOUSE_BUTTON_MIDDLE:
            dragging=e.pressed
            return
        if not e.pressed:return
        if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            var amount=-1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1
            if modal=="log":hud.log_offset=clampi(hud.log_offset+amount*3,0,maxi(0,sim.logbook.size()-13))
            elif modal=="":
                zoom=clampf(zoom+amount*1.55,11.,34.)
                sync_camera()
            return
        if e.button_index not in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:return
        var item=hud.find_hit(cursor)
        if item:
            if e.button_index==MOUSE_BUTTON_RIGHT and item.id.begins_with("unit_") and not sim.prompt:
                inspected=int(item.id.substr(5))
                open_sheet("unit")
            elif e.button_index==MOUSE_BUTTON_LEFT and item.enabled:press(item.id)
            elif e.button_index==MOUSE_BUTTON_RIGHT and not sim.prompt:mode=""
            return
        if modal!="":
            if e.button_index==MOUSE_BUTTON_RIGHT:open_sheet("")
            return
        if freeze or sim.prompt:return
        click_ground(cursor,e.button_index)
    elif e is InputEventKey:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if not e.pressed:held.erase(k);return
        if e.echo:return
        if k==KEY_F11:
            var win=get_window()
            win.mode=Window.MODE_WINDOWED if win.mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
            return
        if modal!="":
            if k in [KEY_ESCAPE,KEY_F1,KEY_J]:open_sheet("")
            elif k==KEY_ENTER and modal=="retry_menu":press("retry")
            elif k==KEY_ENTER and modal=="withdraw_menu":press("go")
            elif k in [KEY_LEFT,KEY_RIGHT,KEY_SPACE] and modal=="help":press("next_help")
            return
        if sim.prompt:
            if k in [KEY_SPACE,KEY_ENTER,KEY_Y]:press("answer_save")
            if k in [KEY_ESCAPE,KEY_N]:press("answer_skip")
            return
        if k==KEY_ESCAPE:
            if mode!="":mode=""
            else:press("pause")
            return
        if freeze:
            if k==KEY_SPACE:press("pause")
            return
        if k==KEY_L:press("label");return
        if k==KEY_F1:press("help");return
        if k==KEY_J:press("log");return
        if k==KEY_R:press("retry_menu");return
        if k==KEY_HOME:sync_camera(true);return
        if sim.phase=="over":
            if k==KEY_ENTER:press("retry")
            return
        if k==KEY_B:press("auto");return
        if k==KEY_T:press("speed");return
        if k==KEY_Z and sim.phase=="fight":
            if sim.retreating:toggle_bot()
            else:press("withdraw_menu")
            return
        if k in [KEY_UP,KEY_RIGHT,KEY_LEFT,KEY_DOWN,KEY_W,KEY_A,KEY_S,KEY_D]:
            held[k]=true
            return
        if locked():return
        if k in [KEY_ENTER,KEY_SPACE]:
            if sim.phase=="setup":press("start")
            elif manual():press("end")
            return
        if k>=KEY_1 and k<=KEY_6:
            if not select_actor(k-KEY_1):say("Ход этого бойца ещё не пришёл.")
            return
        if not manual():return
        var keys={KEY_TAB:"cycle",KEY_Q:"attack",KEY_E:"tech",KEY_F:"reserve",KEY_G:"all",KEY_C:"watch",KEY_H:"bandage",KEY_V:"face",KEY_X:"delay",KEY_SHIFT:"sprint"}
        if k in keys:
            var hero_id=sim.active
            if hero_id==3 and k==KEY_E and sim.units[3].work:
                press("break" if sim.units[3].work else "mine")
            elif k!=KEY_V or hero_id<2:press(keys[k])

func _notification(what):
    if what==NOTIFICATION_APPLICATION_FOCUS_OUT and is_node_ready():
        dragging=false
        held.clear()
        if ground_ready and sim.phase=="fight" and not checks and modal=="":freeze=true
