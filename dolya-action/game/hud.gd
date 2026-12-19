extends "res://sheets.gd"

func setup(owner_game):
    game=owner_game
    ledger=game.c
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    setup_fonts()
    audit=game.test_mode or game.lab
    queue_redraw()

func target_at(pixel):
    for t in targets:
        if t.area.has_point(pixel):return t
    return {}

func update_clock(dt):
    if life>0.:
        life-=dt
        if life<=0:note=""
        queue_redraw()

func open(page,force=false):
    if sheet in ["reset","defeat","leave"] and not force:return
    game.clear_input()
    if page=="bag":game.sound.cue("bag")
    if sheet=="" and trip!=null and not force:selected=trip.b.active
    sheet="" if sheet==page and not force else page
    if sheet=="map":
        closeup=false
        log_view=false
        prepare_map()
    note=""
    targets.clear()
    queue_redraw()

func escape():
    if sheet=="defeat":return
    if sheet!="":open("",true)
    elif game.town:open("menu")
    elif game.paused:game.pause_toggle()
    else:open("menu")

func press(key):
    key={"fold":"close","wear":"hero","cargo":"bag"}.get(key,key)
    if key=="sound":
        game.sound.set_enabled(not game.sound.enabled)
        queue_redraw()
        return
    if key!="go":game.sound.cue("sell" if key in ["sell","home","hire"] else "click")
    if key=="close":
        escape()
        return
    if key in ["map","hero","bag","help","menu","reset","leave"]:
        open(key)
        return
    if key.begins_with("face"):
        game.select_member(int(key.right(1)))
        if game.town:open("hero",true)
    elif key.begins_with("item_"):inv_id=key.trim_prefix("item_")
    elif key.begins_with("track_"):
        ledger.state.path_id=int(key.right(1))
        if ledger.state.sorties>0:ledger.persist()
    elif key.begins_with("site_"):
        shop=key.trim_prefix("site_").trim_suffix("2")
        note=""
    else:
        match key:
            "go":game.down()
            "quit":get_tree().quit()
            "sell","rest","hire","work","home","medic":
                if game.town:feedback(ledger.service(key))
            "reset_yes":
                game.c=game.Campaign.new()
                ledger=game.c
                ledger.disk=not (game.test_mode or game.lab)
                ledger.persist()
                selected=0
                shop="lift"
                open("",true)
            "leave_yes":game.back(true)
            "control":
                open("",true)
                game.select_member(selected)
            "drop":
                if not game.town:
                    if game.paused:
                        game.command("drop",Vector2.INF,inv_id)
                        feedback("Сбросим, когда пойдёт время.")
                    else:trip.drop(inv_id)
            "marks":show_notes=not show_notes
            "road":show_road=not show_road
            "pin":flag_map()
            "records":log_view=not log_view
            "zoom":zoom_map(not closeup)
            "guide":
                if trip.flag.is_finite():trip.flag=Vector2.INF
                else:trip.guide=not trip.guide
            "pause":game.pause_toggle()
            _:game.command(key)
    queue_redraw()

func menu():
    draw_rect(Rect2(0,0,W,H),Color("050a0ac7"))
    folio(Rect2(468,209,664,480))
    var title={"menu":"Доля искателя","reset":"Начать сначала?","leave":"Вызвать караул?","defeat":"Отряд пал"}[sheet]
    text(title,800,285,38,CREAM,SERIF,.5)
    rule(520,319,560)
    if sheet=="menu":
        text("Сохранение на поверхности" if game.town else "Время остановлено. Сохранение в Устье.",800,366,21,BRASS,BOLD,.5,554)
        button("close","Продолжить",Rect2(526,400,548,53),"","primary")
        button("help","Управление",Rect2(526,462,300,51))
        button("sound","Звук  ·  "+("вкл." if game.sound.enabled else "выкл."),Rect2(838,462,236,51))
        if not game.town:button("leave","Вызвать караул и потерять добычу",Rect2(526,523,548,51),"","red")
        else:button("reset","Начать сначала",Rect2(526,523,548,51),"","red")
        button("quit","Выйти из игры",Rect2(526,584,548,51))
    else:
        para("Записи, деньги и работы на переправе будут сброшены." if sheet=="reset" else "Людей вынесут в Устье. Придётся оставить всю добычу этой вылазки и залечить раны.",800,393,525,24,MUTED,SERIF,34,4,.5)
        button("reset_yes" if sheet=="reset" else "leave_yes","Начать сначала" if sheet=="reset" else "Вернуться с караулом",Rect2(543,516,514,55),"","red")
        if sheet!="defeat":button("close","Остаться",Rect2(543,585,514,55))

func _draw():
    targets.clear()
    hint=""
    hot=""
    if game==null:return
    if game.town:draw_texture_rect(panorama,Rect2(0,0,W,H),false)
    if sheet=="":
        if game.town:town_screen()
        else:field_screen()
    elif sheet in ["defeat","menu","leave","reset"]:menu()
    else:
        sheet_header()
        match sheet:
            "map":map_page()
            "hero":hero_page()
            "bag":inventory_page()
            "help":help_page()
    if note!="":
        label_at(Vector2(800,105 if sheet=="" and game.town else 221 if sheet=="" else 883),note,MINT)
    elif hint!="":
        var width=measure(hint,18,BOLD)+31
        var x=clampf(mouse.x-width*.5,12,1588-width)
        var y=mouse.y-59 if mouse.y>194 else mouse.y+49
        panel(Rect2(x,y,width,39),Color("0c1514fb"),BRASS)
        text(hint,x+width*.5,y+26,18,CREAM,BOLD,.5,width-15)
