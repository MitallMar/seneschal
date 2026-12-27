extends Control
## Compare the same motion and physical field of view. No fit-to-bounds.
const Bay=preload("res://bay.gd")
const LIGHT="eee6d4"
const DIM="a6b0ae"
const ACCENT="ffc37e"
const TINT="8dd4c4"
const DURATION={"Sidestep":1.,"Brake":.4,"Sweep":1.6,"Snatch":1.6,"Ambush":1.9,"Chain":4.}
const PASSES=["pbr","clay","color","normals","noNormals","noOrm","mask"]
const OPTIONS=["Материал","Форма","Только цвет","Рельеф","Без нормалей","Без ORM","Силуэт"]
const VERSIONS=["O","B","E","G"]
var key:="K01"
var versions:=["O","G"]
var act:="Sweep"
var seconds:=0.
var speed:=.65
var playing:=false
var warm:=false
var single:=false
var bank:=false
var area:=false
var belt:=true
var display_pass:=0
var zoom:=1.
var az:=-24.
var el:=26.
var slide:=Vector3.ZERO
var preset:=0
var changed:=true
var orbiting:=false
var label_time:Label
var status:Label
var progress:HSlider
var top:VBoxContainer
var btn:={}
var panes:=[]
var bays:=[]
var lists:=[]
var kinds:=[]
var titles:=[]
var hint:Label
var stamps:=[]
var entry:=true
var spins:=[]
var meta:Dictionary

func panel(bg,edge="00000000",r=7):
    var box=StyleBoxFlat.new()
    box.bg_color=Color(bg)
    box.border_color=Color(edge)
    box.set_border_width_all(1)
    box.set_corner_radius_all(r)
    box.content_margin_left=12
    box.content_margin_right=12
    box.content_margin_top=7
    box.content_margin_bottom=7
    return box

func row(host,gap:=8):
    var h=HBoxContainer.new()
    h.add_theme_constant_override("separation",gap)
    h.alignment=BoxContainer.ALIGNMENT_BEGIN
    host.add_child(h)
    return h

func space(host):
    var v=Control.new()
    v.size_flags_horizontal=SIZE_EXPAND_FILL
    host.add_child(v)
    return v

func divider(host):
    var v=ColorRect.new()
    v.color=Color("2a393e")
    v.custom_minimum_size=Vector2(1,1)
    host.add_child(v)

func title(host,txt,px=17,tone=LIGHT):
    var l=Label.new()
    l.text=txt
    l.add_theme_color_override("font_color",Color(tone))
    l.add_theme_font_size_override("font_size",px)
    host.add_child(l)
    return l

func button(host,id,txt,fn,tip=""):
    var b=Button.new()
    b.text=txt
    b.tooltip_text=tip
    b.focus_mode=FOCUS_NONE
    b.mouse_default_cursor_shape=CURSOR_POINTING_HAND
    b.add_theme_font_size_override("font_size",17)
    b.add_theme_stylebox_override("hover",panel("344649","517676"))
    b.add_theme_stylebox_override("pressed",panel("90623a","efb575"))
    b.add_theme_color_override("font_hover_color",Color.WHITE)
    b.pressed.connect(fn)
    host.add_child(b)
    btn[id]=b
    mark(id,false)
    return b

func mark(id,active):
    var b=btn[id]
    b.add_theme_stylebox_override("normal",panel("473422","986d3c") if active else panel("1c292f","2b3c40"))
    b.add_theme_color_override("font_color",Color(ACCENT if active else LIGHT))

func column(host):
    var stack=VBoxContainer.new()
    stack.add_theme_constant_override("separation",7)
    stack.size_flags_horizontal=SIZE_EXPAND_FILL
    host.add_child(stack)
    return stack

func make_pane(host,id):
    var unit=column(host)
    panes.append(unit)
    var bar=row(unit)
    title(bar,"  А " if id==0 else "  Б ",20,TINT if id==0 else ACCENT)
    var sel=OptionButton.new()
    sel.fit_to_longest_item=false
    sel.custom_minimum_size.x=238
    sel.add_theme_font_size_override("font_size",18)
    sel.add_theme_stylebox_override("normal",panel("1c292f","344348"))
    sel.focus_mode=FOCUS_NONE
    sel.item_selected.connect(func(n):versions[id]=VERSIONS[n]; changed=true)
    sel.mouse_default_cursor_shape=CURSOR_POINTING_HAND
    bar.add_child(sel)
    lists.append(sel)
    space(bar)
    titles.append(title(bar,"",15,DIM))
    var frame=SubViewportContainer.new()
    frame.stretch=true
    frame.size_flags_vertical=SIZE_EXPAND_FILL
    frame.size_flags_horizontal=SIZE_EXPAND_FILL
    unit.add_child(frame)
    var viewport=SubViewport.new()
    viewport.own_world_3d=true
    viewport.msaa_3d=Viewport.MSAA_4X
    viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    frame.add_child(viewport)
    frame.gui_input.connect(operate.bind(frame))
    var b=Bay.new()
    viewport.add_child(b)
    bays.append(b)

func _ready():
    Engine.max_fps=60
    get_window().min_size=Vector2i(1050,650)
    meta=JSON.parse_string(FileAccess.get_file_as_string("res://labels.json"))
    var bg=ColorRect.new()
    bg.color=Color("0f191e")
    add_child(bg)
    bg.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
    var pad=MarginContainer.new()
    add_child(pad)
    pad.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
    for k in ["left","right","top","bottom"]:pad.add_theme_constant_override("margin_"+k,26 if k in ["left","right"] else 16)
    top=column(pad)
    top.add_theme_constant_override("separation",12)
    var h=row(top,10)
    title(h,"Косоходы",32,LIGHT)
    title(h,"   /   ДОЛЯ ИСКАТЕЛЯ     •     I ЯРУС",15,ACCENT)
    space(h)
    button(h,"K01","1   Осыпник",select.bind("K01"))
    button(h,"F03","2   Перевозчик",select.bind("F03"))
    space(h)
    button(h,"single","Один вид",toggle_single,"V · Раскрыть правую модель")
    button(h,"close","Закрыть",func():get_tree().quit(),"Esc")
    divider(top)
    var r=row(top)
    for i in 5:
        button(r,"move"+str(i),"",move_to.bind(i))
    space(r)
    button(r,"special","Дуга удара",special)
    button(r,"bank","Осыпь",terrain,"Сравнить с камнями и следом")
    button(r,"warm","Тёплый свет",change_light,"F")
    var holder=row(top,12)
    holder.size_flags_vertical=SIZE_EXPAND_FILL
    make_pane(holder,0)
    make_pane(holder,1)
    var nav=row(top,7)
    for i in range(5):button(nav,"view"+str(i),["Общий","Морда","Клешня","16 м","32 м"][i],look.bind(i))
    space(nav)
    button(nav,"spin","Облёт",func():orbiting=not orbiting; changed=true)
    button(nav,"flip","Разворот",rotate_around,"Поворот на 90°")
    button(nav,"display_pass","Материал",next_surface,"M · Форма, цвет, рельеф, без нормалей, без ORM, силуэт").custom_minimum_size.x=161
    button(nav,"reset","Сброс",reset,"R · Основной вид")
    divider(top)
    var transport=row(top,12)
    button(transport,"play","Пуск",play,"Пробел").custom_minimum_size.x=93
    button(transport,"back","−1",step.bind(-1),"Назад на один кадр")
    button(transport,"next","+1",step.bind(1),"Вперёд на один кадр")
    progress=HSlider.new()
    progress.size_flags_horizontal=SIZE_EXPAND_FILL
    progress.step=1./120.
    progress.focus_mode=FOCUS_NONE
    progress.add_theme_stylebox_override("slider",panel("34474b","34474b",4))
    progress.add_theme_stylebox_override("grabber_area",panel("f1b062","f1b062",4))
    transport.add_child(progress)
    progress.value_changed.connect(scrub)
    label_time=title(transport,"",18,ACCENT)
    label_time.custom_minimum_size.x=159
    button(transport,"speed","0,65×",change_speed,"Скорость показа")
    for j in 3:stamps.append(button(transport,"jump"+str(j),"",jump.bind(j)))
    var footer=row(top)
    status=title(footer,"",16,TINT)
    space(footer)
    hint=title(footer,"ЛКМ  поворот     ПКМ  сдвиг     Колесо  масштаб     Пробел  пауза     Стрелки  кадр",15,DIM)
    select("K01")
    update_view()
    print("VIEW OK")

func select(value):
    key=value
    var names=meta[key]
    for i in 2:
        lists[i].clear()
        for v in VERSIONS:lists[i].add_item(names[v])
        lists[i].selected=VERSIONS.find(versions[i])
    kinds=["Chain","Sidestep","Brake","Sweep","Ambush"] if key=="K01" else ["Chain","Sidestep","Brake","Snatch"]
    for i in 5:
        btn["move"+str(i)].visible=i<kinds.size()
        btn["move"+str(i)].text=["Шаг и приём","Шаг","Торможение","Взмах" if key=="K01" else "Захват","Засада"][i]
    btn["move0"].tooltip_text="Два шага, торможение и действие без подмены клипов"
    bank=false
    area=false
    belt=true
    reset()

func reset():
    move_to(3)
    playing=false
    orbiting=false
    warm=false
    bank=false
    area=false
    display_pass=0
    look(0)

func look(i):
    preset=i
    slide=Vector3.ZERO
    zoom=1.
    orbiting=false
    az=[-23.,-9.,-31. if key=="K01" else -41.,-16.,-16.][i]
    el=[27.,11.,22. if key=="K01" else 10.,49.,54.][i]
    changed=true

func move_to(i):
    act=kinds[i]
    seconds=0.
    bank=false
    area=false
    progress.max_value=DURATION[act]
    if i==4:look(0)
    if i==0:look(0)
    changed=true

func special():
    if key=="F03":
        belt=not belt
    else:
        if act!="Ambush":move_to(4); seconds=.9
        area=not area
        if area:look(0);el=52.
    changed=true

func terrain():
    if key=="K01" and act!="Ambush":move_to(4)
    bank=not bank
    if bank:
        look(0)
        el=49.
        az=-16.
    changed=true

func play():
    playing=not playing
    if playing and seconds>=DURATION[act]-.001:seconds=0.
    changed=true

func toggle_single():
    single=not single
    panes[0].visible=not single
    changed=true

func rotate_around():
    az+=90.
    orbiting=false
    changed=true

func next_surface():
    display_pass=(display_pass+1)%PASSES.size()
    changed=true

func change_light():
    warm=not warm
    changed=true

func change_speed():
    speed=.25 if speed>.9 else (.65 if speed<.5 else 1.)
    changed=true

func scrub(t):
    playing=false
    seconds=t
    changed=true

func step(i):
    scrub(clampf((round(seconds*30.)+i)/30.,0.,DURATION[act]))

func jump(i):
    scrub(jumps()[i][0])

func jumps():
    match act:
        "Ambush":return [[0.,"Покой"],[.9,"Взвод"],[1.4,"Удар"]]
        "Snatch":return [[.53,"Вынос"],[.7,"Зажим"],[35./30.,"Тяга"]]
        "Chain":return [[.5,"Шаг"],[2.2,"Стоп"],[3.45,"Жест"]]
        "Sidestep":return [[0.,"Начало"],[.5,"Смена"],[1.,"Стык"]]
        "Brake":return [[0.,"Начало"],[.2,"Смена"],[.4,"Стоп"]]
    return [[0.,"Покой"],[.65,"Взвод"],[1.08,"Удар"]]

func operate(e,frame):
    if e is InputEventMouseButton and e.pressed:
        if e.button_index==MOUSE_BUTTON_WHEEL_UP:zoom*=.86
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom/=.86
        zoom=clampf(zoom,.18,4.)
        changed=true
    if e is InputEventMouseMotion:
        if e.button_mask&MOUSE_BUTTON_MASK_LEFT:
            az-=e.relative.x*.33
            el=clampf(el+e.relative.y*.28,-85.,89.)
            orbiting=false
            changed=true
        elif e.button_mask&MOUSE_BUTTON_MASK_RIGHT:
            var c=bays[1].cam
            slide+=(-c.transform.basis.x*e.relative.x+c.transform.basis.y*e.relative.y)*c.size/maxf(frame.size.y,1.)
            changed=true


func _unhandled_key_input(e):
    if not e.pressed or e.echo:return
    match e.keycode:
        KEY_1:select("K01")
        KEY_2:select("F03")
        KEY_SPACE:play()
        KEY_LEFT:step(-1)
        KEY_RIGHT:step(1)
        KEY_V:toggle_single()
        KEY_F:change_light()
        KEY_M:next_surface()
        KEY_R:reset()
        KEY_ESCAPE:get_tree().quit()

func sequence():
    if act!="Chain":return [act,seconds,0.]
    if seconds<1.:return ["Sidestep",seconds,0.]
    if seconds<2.:return ["Sidestep",seconds-1.,-.32]
    if seconds<2.4:return ["Brake",seconds-2.,-.64]
    return ["Sweep" if key=="K01" else "Snatch",seconds-2.4,-.64-.32*.4*2./3.]

func apply_pose():
    var sequence_row=sequence()
    for i in 2:
        if i==0 and single:continue
        var b=bays[i]
        b.holder.position.x=sequence_row[2]*b.scale_m
        b.at_time(sequence_row[0],sequence_row[1])
        var at=Vector3(0,.438,.23)
        var span=2.09
        var ratio=b.get_viewport().size.x/maxf(1.,b.get_viewport().size.y)
        if act=="Chain":
            at.x=-.36*b.scale_m
            span=3.03
        elif act=="Sidestep":
            at.x=-.16*b.scale_m
            span=2.67
        elif act=="Ambush":
            at.z=.32
            span=2.32 if not area else 3.34
        if bank:span=3.79
        if preset==1:
            at=b.center+Vector3(0,.22,.306)*b.scale_m
            span=.624
        elif preset==2:
            var palm=b.rig.global_transform*b.rig.get_bone_global_pose(b.rig.find_bone("palm.R"))
            var pt=Vector3(-.395,.145,.59) if key=="K01" else Vector3(-.543,.736,.433)
            at=palm*(b.rig.get_bone_global_rest(b.rig.find_bone("palm.R")).affine_inverse()*pt)
            span=.79 if key=="K01" else .795
        if preset>=3:span=16. if preset==3 else 32.
        else:span*=maxf(1.,1.24/ratio)
        b.camera_set(at+slide,az,el,span*zoom)
    progress.set_value_no_signal(seconds)
    label_time.text=("%.3f / %.2f с"%[seconds,DURATION[act]]).replace(".",",")

func update_view():
    var names=meta[key]
    for i in 2:
        var b=bays[i]
        b.mount(key+versions[i])
        b.light_set(warm)
        b.material_set(PASSES[display_pass])
        b.show_belt=belt
        b.show_area=area and versions[i]!="O"
        b.show_terrain=bank
        lists[i].selected=VERSIONS.find(versions[i])
        titles[i].text=(names.old if versions[i]=="O" else names.new)+"    "
    mark("K01",key=="K01")
    mark("F03",key=="F03")
    for j in kinds.size():mark("move"+str(j),kinds[j]==act)
    for j in 5:mark("view"+str(j),preset==j)
    mark("play",playing)
    mark("warm",warm)
    mark("spin",orbiting)
    mark("bank",bank)
    mark("display_pass",display_pass!=0)
    mark("special",area if key=="K01" else belt)
    btn.single.text="Сравнить" if single else "Один вид"
    btn.bank.text="Осыпь" if key=="K01" else "У стока"
    btn.special.text="Дуга удара" if key=="K01" else "Ремень"
    btn.special.tooltip_text="Область новой лопаты в засаде" if key=="K01" else "Контрольная полоска при захвате"
    btn.play.text="Пауза" if playing else "Пуск"
    btn.display_pass.text=OPTIONS[display_pass]
    btn.speed.text=("1×" if speed==1. else ("%.2f×"%speed).replace(".",","))
    for j in 3:stamps[j].text=jumps()[j][1]
    status.text="Восемь опор    /    "+("Лопата справа   •   2,48 м" if key=="K01" else "Крюк справа   •   1,17 м")
    if area:status.text="Зона новой лопаты с запасом 23 см  ·  1,1–1,5 с"
    if belt and key=="F03":status.text="Контрольный ремень    /    зажим с 0,70 до 1,17 с"
    if bank:status.text="Осыпь   /   След в пыли и движение клешни" if key=="K01" else "У стока   /   Мокрый след и захват ремня"
    if preset>=3:status.text="Поле %.1f м   /   Высота окна определяет размер в пикселях"%((16. if preset==3 else 32.)*zoom)
    apply_pose()
    changed=false

func _process(dt):
    if orbiting:az+=dt*20.
    if playing:
        seconds+=dt*speed
        if seconds>DURATION[act]+.49:seconds=0.
    if changed:update_view()
    elif playing or orbiting:apply_pose()
