extends "res://sheets.gd"

func start(front):
    world=front
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter=Control.MOUSE_FILTER_STOP
    setup_fonts()
    sync()

func sync():
    world.sync(trip,selected)
    queue_redraw()

func _draw():
    targets.clear()
    hot=""
    hint=""
    main_action=""
    if trip.city():
        draw_texture_rect(panorama,Rect2(0,0,W,H),false)
        if not trip.rested:
            draw_rect(Rect2(0,0,W,H),Color("2d181433"))
        if trip.gesture=="light" and not trip.rested:
            glow(Vector2(640,307),121,Color(1,.49,.09,.61))
    if sheet!="":
        draw_sheet()
    elif ask_reset:
        fade(0,0,W,H,Color("07131299"),Color("050706ca"))
        folio(Rect2(519,327,562,245))
        text("Повторить вылазку?",800,398,33,CREAM,SERIF,.5)
        text("Вернёмся к началу у Расщелины.",800,443,21,MUTED,TEXT,.5)
        button("yes","Сначала",Rect2(578,478,220,52),"Начать с первой находки","primary")
        button("no","Остаться",Rect2(811,478,215,52),"Отмена")
    else:
        underlay()
        if trip.city():
            town()
        else:
            world_marks()
            bank_actions()
        draw_hud()
    if time_feedback>0 and feedback!="":
        var width=measure(feedback,20,BOLD)+44
        var rect=Rect2((1600-width)/2,120,width,39)
        panel(rect,Color("0d1715f7"),BRASS)
        text(feedback,800,147,20,CREAM,BOLD,.5,width-17)

func notice(s):
    feedback=s
    time_feedback=2.
    queue_redraw()

var clock_acc=0.
func _process(delta):
    if time_feedback>0:
        time_feedback=maxf(0.,time_feedback-delta)
        if time_feedback==0:queue_redraw()
    if not running or not can_flow():return
    clock_acc+=delta*4.
    if clock_acc>=1:
        var ticks=floori(clock_acc)
        clock_acc-=float(ticks)
        trip.seconds+=ticks
        if trip.seconds>=(19 if not trip.second else 10)*3600:
            running=false
            notice("Отряд ждёт вашего решения.")
        queue_redraw()


func blank():
    focus_key=""
    mouse=Vector2(-1,-1)
    time_feedback=0.

func open_sheet(key):
    var to="" if sheet==key else key
    if key=="bag" and to!="":
        gear_owner=-1
        focus_item="ore" if trip.counts.ore else ("wick" if trip.counts.wick else "rope")
        if trip.phase=="safe" and trip.counts.wick: focus_item="wick"
    if key=="map" and to!="":
        layer="compare" if trip.rested else "self"
        note_index=-1
    sheet=to
    blank()
    sync()

func cancel():
    if ask_reset: ask_reset=false
    elif sheet!="":sheet=""
    elif inn!="":inn=""
    elif pending!="":pending=""
    elif trip.phase=="route":trip.take("rethink")
    elif trip.phase=="find":trip.phase="bank"
    elif running:running=false
    else: selected=0
    blank()
    sync()

func commit(action):
    if not trip.take(action): return false
    running=false
    clock_acc=0
    pending=""
    match action:
        "look": selected=1
        "all","post": selected=0
        "flash":selected=2
        "bind":selected=0
        "boat","ridge": inn="scales"
        "sell":inn="receipt"
        "light","sister":inn="done"
        "sleep":inn="morning"
        "again","again_boat","again_ridge":inn=""; selected=0
        "verify":
            if not trip.investigated: notice("Настил разобран. Запись обновлена.")
    return true

func press(raw):
    var key=raw.trim_prefix("alt_")
    if key=="": return
    blank()
    if key in ["hero","bag","map"]:
        open_sheet(key)
        return
    if key=="close" or key=="back" or key=="no":
        cancel()
        return
    if key=="tiny":
        open_sheet("map")
        return
    if key=="compass":
        mini=not mini
        sync()
        return
    if key.begins_with("face"):
        selected=int(key.trim_prefix("face"))
        if sheet=="bag":
            gear_owner=selected
            garment_id=OUTFITS[gear_owner][0]
        sync()
        return
    if sheet!="":
        page_action(key)
        sync()
        return
    if key=="reset":ask_reset=true
    elif key=="yes":
        trip=preload("res://trip.gd").new()
        selected=0
        running=false
        ask_reset=false
        pending=""
        inn=""
        world.zoom=13.75
        world.heading=0.
        world.current_phase=""
    elif key=="go" or key=="tick":
        if pending!="":commit(pending)
        elif can_flow():running=not running
    elif key=="clear":pending=""
    elif key=="bird":notice("Он идёт на свет. Приказ можно изменить на паузе.")
    elif key in ["shade","flash","block"]:pending=key
    elif key=="pier":commit("verify")
    elif key=="bundle":
        if trip.second:commit("retrieve")
        else:
            open_sheet("bag")
            focus_item="ore"
    elif key=="vein":
        if trip.phase=="find":
            open_sheet("bag")
            focus_item="wedge"
        else:commit("inspect" if trip.second else "look")
    elif key.begins_with("town:"):place_action(key.trim_prefix("town:"))
    else:commit(key)
    sync()

func _input(e):
    if e is InputEventMouseMotion:
        mouse=e.position
        focus_key=""
        queue_redraw()
        return
    if e is InputEventMouseButton and e.pressed:
        mouse=e.position
        focus_key=""
        if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and sheet=="" and not trip.city() and not ask_reset:
            world.adjust(-1. if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.,0.)
            sync()
            return
        var result=null
        for t in targets:
            if t.area.has_point(mouse):result=t
        if e.button_index==MOUSE_BUTTON_RIGHT:
            if result!=null and result.id.begins_with("face"):
                press(result.id)
                open_sheet("hero")
            else:cancel()
            return
        if e.button_index!=MOUSE_BUTTON_LEFT:return
        if result!=null:
            if result.enabled:
                press(result.id)
                if e.double_click and result.id.begins_with("face") and sheet!="hero":open_sheet("hero")
            elif result.tip!="": notice(result.tip)
        elif sheet=="" and not ask_reset and not trip.city():
            if trip.phase in ["bank","return"] and mouse.distance_to(world.focus()+Vector2(0,32))<49.:
                press("vein")
                return
            for i in 3:
                var p=world.member(i)
                if mouse.distance_to(p+Vector2(0,-36))<43.:
                    press("face"+str(i))
                    if e.double_click:open_sheet("hero")
                    return
            if trip.phase=="danger" and mouse.distance_to(world.pixel(world.bird.position))<76.:press("bird")
        return
    if not(e is InputEventKey) or not e.pressed or e.echo:return
    var k=e.physical_keycode if e.physical_keycode else e.keycode
    if k==KEY_F11:
        var win=get_window()
        win.mode=Window.MODE_WINDOWED if win.mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
        return
    if k==KEY_ESCAPE:cancel();return
    if k==KEY_TAB:
        var zone=[]
        for t in targets:
            if t.enabled:zone.append(t.id)
        if zone.size():
            var j=zone.find(focus_key)
            focus_key=zone[posmod(j+(-1 if e.shift_pressed else 1),zone.size())]
            queue_redraw()
        return
    if k in [KEY_ENTER,KEY_KP_ENTER]:
        press(focus_key if focus_key!="" else main_action)
        return
    if ask_reset:return
    if k in [KEY_M,KEY_I,KEY_C]:
        press({KEY_M:"map",KEY_I:"bag",KEY_C:"hero"}[k])
    if k>=KEY_1 and k<=KEY_3:
        press("face"+str(k-KEY_1))
    if k==KEY_SPACE and sheet=="":press("tick")
    if k==KEY_R and sheet=="" and pending=="":press("reset")
    if k in [KEY_LEFT,KEY_RIGHT,KEY_HOME] and sheet=="" and not trip.city():
        if k==KEY_HOME:
            world.zoom=13.75
            world.heading=0
        world.adjust(0.,-7 if k==KEY_LEFT else 7 if k==KEY_RIGHT else 0)
        sync()
