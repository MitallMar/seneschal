extends Node3D
const Campaign=preload("res://campaign.gd")
const Journey=preload("res://journey.gd")
const FRONT=preload("res://hud.gd")
const Ground=preload("res://ground.gd")
const Landscape=preload("res://terrain.gd")
const Party=preload("res://actors.gd")
const Props=preload("res://landmarks.gd")
var c=Campaign.new()
var sound=preload("res://foley.gd").new()
var finds=0
var units_taken=0
var g=Ground.new()
var j
var hud
var area
var land
var people
var props
var lens
var center=Vector2.ZERO
var pan=Vector2.ZERO
var size_m=15.8
var yaw=0.
var paused=false
var firing=false
var tap=false
var turning=false
var box_start=Vector2.INF
var keys={}
var group=[]
var pending=[]
var floats=[]
var action_time=0.
var cursor=Vector2(800,450)
var last_aim=Vector2.INF
var town=true
var previous=-1
var target_ping=[]
var time_ui=0.
var lab=false
var load_ok=false
var test_mode=false
var field_count=0

func _ready():
    test_mode=OS.get_cmdline_user_args().has("--verify-action")
    c.disk=not (test_mode or lab)
    var resumed=c.restore()
    load_ok=g.load_map() and g.info.depth==1
    add_child(sound)
    sound.setup()
    var layer=CanvasLayer.new()
    add_child(layer)
    hud=FRONT.new()
    layer.add_child(hud)
    hud.setup(self)
    if resumed:hud.shop="smith" if not c.state.cargo.is_empty() else "lift"
    if test_mode:
        var probe=load("res://verify.gd").new()
        add_child(probe)
        probe.call_deferred("run",self)

func down():
    if not town or not load_ok:return
    if not c.state.cargo.is_empty():
        hud.shop="smith"
        hud.feedback("Сначала рассчитайтесь у кузнеца.")
        return
    clear_input()
    town=false
    paused=false
    group.clear()
    pending.clear()
    floats.clear()
    target_ping=[]
    j=Journey.new()
    j.setup(g,c)
    sound.cue("downstairs")
    finds=0
    units_taken=0
    field_count+=1
    hud.trip=j
    hud.sheet=""
    hud.selected=0
    hud.note=""
    area=Node3D.new()
    add_child(area)
    lens=Camera3D.new()
    lens.projection=Camera3D.PROJECTION_ORTHOGONAL
    lens.near=.1
    lens.far=164.
    area.add_child(lens)
    lens.current=true
    yaw=0.
    size_m=15.8
    pan=Vector2.ZERO
    center=j.hero().pos
    last_aim=center+Vector2.UP*5.
    land=Landscape.new()
    area.add_child(land)
    land.setup(g)
    land.set_trail(j.errands.PATHS[j.errands.path_id])
    people=Party.new()
    area.add_child(people)
    people.setup(g)
    props=Props.new()
    area.add_child(props)
    props.setup(j)
    previous=0
    sync_camera(0.)
    render_field(.001)
    hud.queue_redraw()

func back(rescue):
    if town:return
    clear_input()
    sound.cue("return")
    c.arrive(j,rescue)
    town=true
    area.queue_free()
    area=null
    j=null
    hud.trip=null
    hud.sheet=""
    hud.selected=0
    hud.shop="inn" if rescue or c.state.cargo.is_empty() else "smith"
    hud.feedback(c.state.last)
    hud.queue_redraw()

func clear_input():
    keys.clear()
    firing=false
    tap=false
    turning=false
    box_start=Vector2.INF

func _notification(what):
    if what==NOTIFICATION_APPLICATION_FOCUS_OUT and is_node_ready():
        clear_input()
        if not town and not lab and not test_mode:paused=true

func axis(x,y):
    return Vector2(x,y).rotated(-yaw)

func move_vector():
    return axis(float(keys.has(KEY_D))-float(keys.has(KEY_A)),float(keys.has(KEY_S))-float(keys.has(KEY_W))).normalized()

func sync_camera(dt):
    var at=j.hero().pos
    if at.distance_to(center)>19.:center=at
    center=center.lerp(at,1.-exp(-dt*12.))
    var v=Vector2(float(keys.has(KEY_RIGHT))-float(keys.has(KEY_LEFT)),float(keys.has(KEY_DOWN))-float(keys.has(KEY_UP)))
    if v!=Vector2.ZERO:pan=(pan+v.rotated(-yaw)*dt*13.).limit_length(11.)
    elif not paused:pan=pan.lerp(Vector2.ZERO,minf(1.,dt*5.))
    var p=g.point(center,.68)
    p+=Vector3(pan.x,0,pan.y)
    lens.size=size_m
    lens.position=p+Vector3(0,68.,51.).rotated(Vector3.UP,yaw)
    lens.look_at(p,Vector3.UP)

func screen(q,height=.12):
    return lens.unproject_position(g.point(q,height))

func point(pixel):
    var start=lens.project_ray_origin(pixel)
    var dir=lens.project_ray_normal(pixel)
    var y=g.altitude(center)
    var q=Vector2.ZERO
    for i in 4:
        var p=start+dir*((y-start.y)/dir.y)
        q=Vector2(p.x,p.z)
        if not g.open(q,0.):break
        y=g.altitude(q)
    return q

func enemy_at(pixel):
    var best=clampf(720./size_m,23.,58.)
    var id=-1
    for f in j.seen_actors:
        if f.id<6 or f.hp<=0:continue
        var d=screen(f.pos,.68).distance_to(pixel)
        if d<best:
            id=f.id
            best=d
    return id

func aim_at(pixel):
    var id=enemy_at(pixel)
    if id>=6:return j.b.foes[id-6].pos
    return point(pixel)

func render_field(dt):
    land.set_observers(j.observers)
    land.update_view(center,lens,dt)
    var shown=[]
    for e in j.cues:
        if e.id>=6 and not j.see(e.pos,21.):continue
        shown.append(e)
        if e.type in ["hit","heal"]:
            var tint=Color("89e4a5") if e.type=="heal" else Color("f78f6c") if e.id<6 else Color("ffe6ba")
            floats.append([e.pos,("+" if e.type=="heal" else "")+str(roundi(e.amount)),tint,0.,(e.id%3-1)*12])
    j.cues.clear()
    sound.update_sound(j,shown,dt)
    if j.discovered>finds:sound.cue("find")
    if units_taken<j.taken:sound.cue("bag")
    finds=j.discovered
    units_taken=j.taken
    people.update_view(j.seen_actors,j.b.active,group,shown,dt)
    props.sync()
    for entry in floats:entry[3]+=dt
    while floats.size() and floats.front()[3]>.88:floats.pop_front()
    if not target_ping.is_empty():
        target_ping[1]-=dt
        if target_ping[1]<=0:target_ping=[]

func _process(dt):
    time_ui+=dt
    if hud==null:return
    hud.update_clock(dt)
    if town:
        sound.update_sound(null,[],dt)
        return
    var run=not paused and hud.sheet=="" and not j.lost
    var elapsed=minf(dt,.075) if run else 0.
    if hud.sheet=="":sync_camera(minf(dt,.075))
    if run:
        if not pending.is_empty():
            var orders=pending.duplicate()
            pending.clear()
            for item in orders:
                if item.id==j.b.active or item.act in ["order","q","e","shift"]:do_now(item)
        if hud.target_at(cursor).is_empty():last_aim=aim_at(cursor)
        var direction=move_vector()
        var fast=j.following and keys.has(KEY_B) and direction==Vector2.ZERO and not firing
        j.tick(elapsed,direction,last_aim,firing or tap)
        if fast:
            for step in 2:
                if not j.following or j.b.danger or j.lost or j.escaped:break
                j.tick(elapsed,Vector2.ZERO,last_aim,false)
            elapsed*=3.
        tap=false
        if previous!=j.b.active:
            previous=j.b.active
            group.clear()
        if j.escaped:
            back(false)
            return
        if j.lost:
            clear_input()
            hud.sheet="defeat"
    if hud.sheet=="" or j.lost:render_field(elapsed)
    hud.queue_redraw()

func select_member(i):
    if town or hud.sheet!="":
        hud.selected=i
        return
    if j.b.take(i):
        j.cancel_walk()
        group.clear()
        pan=Vector2.ZERO
        hud.selected=i
        previous=i
    elif j.b.worker==i:hud.feedback("У жилы. Прервать добычу  ·  X")
    else:hud.feedback("На земле. Помочь вблизи  ·  F")

func pause_toggle():
    if town or hud.sheet!="":return
    clear_input()
    paused=not paused

func command(act,where=Vector2.INF,other=null):
    if town or hud.sheet!="":return
    if not where.is_finite():where=last_aim
    var item={"act":act,"id":j.b.active,"where":where,"other":other,"move":move_vector()}
    if paused:
        if act in ["q","e","shift"] and j.hero().cd[["q","e","shift"].find(act)]>0.:
            hud.feedback("Приём ещё восстанавливается.")
            return
        if act in ["order","z","h","g"]:
            if act in ["z","h"]:pending.clear()
            if act=="order":
                for prev in pending.duplicate():
                    if prev.act=="order":
                        for i in other.ids:prev.other.ids.erase(i)
                        if prev.other.ids.is_empty():pending.erase(prev)
        else:
            for prev in pending.duplicate():
                if prev.act==act and prev.id==item.id:pending.erase(prev)
        if pending.size()<18:pending.append(item)
        return
    do_now(item)

func do_now(item):
    var p=item.where
    var actor=j.hero()
    match item.act:
        "order":
            var ids=item.other.ids
            var enemy=item.other.target
            if enemy>=6:
                if not j.foes_seen.has(enemy):return
            else:
                p=g.nearest(p,2.4)
                if not p.is_finite() or not j.short_walk(p):
                    hud.feedback("Нет видимого прохода. Подойдите к повороту.")
                    return
            if j.b.active in ids:j.cancel_walk()
            if j.b.order(ids,p,enemy):
                target_ping=[p,1.3]
        "q","e","shift":
            if not j.b.skill_for(item.id,["q","e","shift"].find(item.act),p,item.move):
                hud.feedback("Приём недоступен. Проверьте цель и время восстановления.")
        "r":
            if j.scan<=0.:sound.cue("scan")
            j.inspect()
        "f":
            if not item.other==null:
                j.approach(item.other)
            elif not j.focus.is_empty():j.use(j.focus)
            else:hud.feedback("Подойдите ближе. Проверить породу  ·  R")
        "g":j.post_watch()
        "z":
            group.clear()
            j.cancel_walk()
            j.b.regroup()
            j.notice("Ко мне! Отряд снят с постов.")
        "x":j.cancel_job()
        "h":j.homeward()
        "t":
            if j.meds>0 and actor.hp<actor.max_hp:sound.cue("aid")
            j.bandage()
        "drop":j.drop(item.other)

func order_at(pixel):
    var id=enemy_at(pixel)
    var p=point(pixel)
    if id<0:
        var nearest={}
        var best=35.
        for f in j.fallen+j.nodes+j.drops:
            if not f.live or j.prompt(f)=="":continue
            var dist=screen(f.pos,.35).distance_to(pixel)
            if dist<best:
                nearest=f
                best=dist
        if not nearest.is_empty():
            command("f",p,nearest)
            return
    var ids=[j.b.active] if group.is_empty() else group.duplicate()
    command("order",p,{"ids":ids,"target":id})
    group.clear()

func box_end(pixel):
    var bounds=Rect2(box_start,pixel-box_start).abs().grow(2.)
    box_start=Vector2.INF
    group=[]
    for h in j.b.heroes:
        if h.hp>0 and h.id!=j.b.worker and bounds.has_point(screen(h.pos,.96)):group.append(h.id)
    if group.size()==1 and bounds.size.length()<18.:select_member(group[0])

func _input(e):
    if hud==null:return
    if e is InputEventMouseMotion:
        cursor=e.position
        hud.mouse=cursor
        if turning and not town:yaw-=e.relative.x*.008
        hud.queue_redraw()
    if e is InputEventMouseButton:
        cursor=e.position
        hud.mouse=cursor
        var btn=e.button_index
        if not e.pressed:
            if btn==MOUSE_BUTTON_LEFT:
                firing=false
                if box_start.is_finite() and not town:box_end(cursor)
            if btn==MOUSE_BUTTON_MIDDLE:turning=false
            return
        if hud.sheet=="map" and btn in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            hud.zoom_map(btn==MOUSE_BUTTON_WHEEL_UP)
            return
        var hit=hud.target_at(cursor)
        if not hit.is_empty() and btn in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
            if btn==MOUSE_BUTTON_RIGHT and hit.id.begins_with("face"):
                hud.selected=int(hit.id.right(1))
                hud.open("hero",true)
            elif btn==MOUSE_BUTTON_LEFT:
                if hit.enabled:hud.press(hit.id)
                elif hit.tip!="":hud.feedback(hit.tip)
            return
        if hud.sheet!="" or town:
            if btn==MOUSE_BUTTON_RIGHT:hud.escape()
            return
        match btn:
            MOUSE_BUTTON_WHEEL_UP:size_m=maxf(10.,size_m-1.6)
            MOUSE_BUTTON_WHEEL_DOWN:size_m=minf(38.,size_m+1.6)
            MOUSE_BUTTON_MIDDLE:turning=true
            MOUSE_BUTTON_RIGHT:order_at(cursor)
            MOUSE_BUTTON_LEFT:
                if paused or e.ctrl_pressed:box_start=cursor
                else:
                    firing=true
                    tap=true
                    last_aim=aim_at(cursor)
    if not e is InputEventKey or e.echo:return
    var k=e.physical_keycode if e.physical_keycode else e.keycode
    if not e.pressed:
        keys.erase(k)
        return
    if k==KEY_F11:
        var win=get_window()
        win.mode=Window.MODE_WINDOWED if win.mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
        return
    if k==KEY_ESCAPE:
        hud.escape()
        return
    if hud.sheet in ["defeat","reset","leave"]:return
    if k in [KEY_M,KEY_I,KEY_C,KEY_F1]:
        hud.open({KEY_M:"map",KEY_I:"bag",KEY_C:"hero",KEY_F1:"help"}[k])
        return
    if k>=KEY_1 and k<=KEY_6:
        select_member(k-KEY_1)
        hud.queue_redraw()
        return
    if hud.sheet!="":return
    if town:
        if k in [KEY_ENTER,KEY_KP_ENTER]:down()
        return
    if k==KEY_SPACE:pause_toggle();return
    if k==KEY_HOME:
        pan=Vector2.ZERO
        yaw=0.
        size_m=15.8
    if k==KEY_V:hud.press("guide")
    if k==KEY_BACKSPACE:pending.clear()
    keys[k]=true
    var commands={KEY_Q:"q",KEY_E:"e",KEY_SHIFT:"shift",KEY_R:"r",KEY_F:"f",KEY_G:"g",KEY_Z:"z",KEY_X:"x",KEY_T:"t",KEY_H:"h"}
    if commands.has(k):
        if hud.target_at(cursor).is_empty():last_aim=aim_at(cursor)
        command(commands[k])
