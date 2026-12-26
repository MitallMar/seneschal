extends Node3D
## Standalone presentation without a link to the game or its saves.
const FILES=[
    ["K01","K01_v01","Осыпник","Раскрытие лопаты",.90],
    ["M2","stock","Борзые","Архивные фигуры Action01",2.78],
    ["M3","M3_v01","Таран","Клин перед разгоном",2.60],
    ["M4","M4_v02","Накрыватель","Расширение паруса",2.55],
    ["M5","M5_v01","Петля","Смыкание захвата",3.42],
    ["M6","M6_v01","Хлопун","Подъём створок",2.75],
    ["F03","F03_v01_ink","Перевозчик","Крюк над щитом",4.10],
    ["F05","F05_v01","Плотовик","Поворот к воде",4.80]
]
var stage
var menu:=CanvasLayer.new()
var line:=Label.new()
var detail:=Label.new()
var buttons:=[]
var scale_buttons:=[]
var clockbar:=ProgressBar.new()
var current:=0
var metres:=0
var timer:=0.
var paused:=false
var angle:=0.
var play_button:Button
var slate:ColorRect

func _ready():
    stage=preload("res://arena.gd").new()
    add_child(stage)
    stage.build(false)
    for spec in FILES:stage.set_unit(spec[0],spec[1])
    add_child(menu)
    make_menu()
    choose(0)
    print("PASS stand ",stage.samples.keys())

func make_button(box:Control,caption:String,callback:Callable)->Button:
    var b:=Button.new()
    b.text=caption
    b.focus_mode=Control.FOCUS_NONE
    b.custom_minimum_size=Vector2(0,51)
    b.add_theme_font_size_override("font_size",19)
    b.add_theme_color_override("font_color",Color("f7ead3"))
    b.add_theme_color_override("font_pressed_color",Color("152828"))
    b.add_theme_color_override("font_hover_color",Color("fff3cf"))
    for style in ["normal","hover","pressed","hover_pressed"]:
        var skin=StyleBoxFlat.new()
        skin.bg_color=Color("dfb779" if style.contains("pressed") else ("36534b" if style=="hover" else "243736"))
        skin.content_margin_left=15
        skin.content_margin_right=15
        skin.set_corner_radius_all(3)
        b.add_theme_stylebox_override(style,skin)
    b.pressed.connect(callback)
    box.add_child(b)
    return b

func make_menu():
    slate=ColorRect.new()
    slate.color=Color("0f1c1de3")
    slate.set_anchors_preset(Control.PRESET_TOP_WIDE)
    slate.offset_bottom=99
    menu.add_child(slate)
    line.position=Vector2(33,14)
    line.add_theme_font_size_override("font_size",30)
    line.add_theme_color_override("font_color",Color("fff0d6"))
    menu.add_child(line)
    detail.position=Vector2(35,58)
    detail.add_theme_font_size_override("font_size",18)
    detail.add_theme_color_override("font_color",Color("c2d1bd"))
    menu.add_child(detail)
    var actions:=HBoxContainer.new()
    actions.position=Vector2(924,25)
    actions.add_theme_constant_override("separation",7)
    menu.add_child(actions)
    for size_m in [0,16,32]:
        var b=make_button(actions,"Вблизи" if not size_m else str(size_m)+" м",resize.bind(size_m))
        b.toggle_mode=true
        scale_buttons.append(b)
    make_button(actions,"Ключевая поза",pause_on_action)
    play_button=make_button(actions,"Пауза",toggle)
    play_button.custom_minimum_size.x=168
    make_button(actions,"Сначала",restart)
    make_button(actions,"↶",rotate_view.bind(-45.))
    make_button(actions,"↷",rotate_view.bind(45.))
    make_button(actions,"Скрыть · H",hide_panel)
    clockbar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
    clockbar.offset_top=-95
    clockbar.offset_bottom=-91
    clockbar.show_percentage=false
    clockbar.max_value=1.
    clockbar.step=.001
    for style in ["fill","background"]:
        var skin=StyleBoxFlat.new()
        skin.bg_color=Color("e4b570" if style=="fill" else "2c3936")
        clockbar.add_theme_stylebox_override(style,skin)
    menu.add_child(clockbar)
    var band:=ColorRect.new()
    band.color=Color("0f1c1def")
    band.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
    band.offset_top=-91.
    menu.add_child(band)
    var bar:=HBoxContainer.new()
    bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
    bar.offset_top=-71
    bar.offset_bottom=-20
    bar.add_theme_constant_override("separation",8)
    bar.alignment=BoxContainer.ALIGNMENT_CENTER
    menu.add_child(bar)
    for i in FILES.size():
        var b=make_button(bar,str(i+1)+"   "+FILES[i][2],choose.bind(i))
        b.custom_minimum_size.x=197
        b.toggle_mode=true
        buttons.append(b)

func choose(i:int):
    current=i
    angle=0.
    stage.yard(FILES[i][0])
    restart()
    for j in buttons.size():buttons[j].set_pressed_no_signal(i==j)
    resize(metres)
    line.text="I ярус   /   "+FILES[i][2]+"   ·   "+FILES[i][3]
    detail.text="1–8   Зверь       Пробел   Пауза       ← →   Камера       H   Панель       Esc   Выход"

func rotate_view(degrees:float):
    angle=fposmod(angle+degrees,360.)
    resize(metres)
func resize(span:int):
    metres=span
    stage.direct(float(span),angle)
    for k in 3:scale_buttons[k].set_pressed_no_signal(span==[0,16,32][k])
func restart():
    timer=0.
    paused=false
    play_button.text="Пауза"
    stage.take(timer)
func toggle():
    paused=not paused
    play_button.text="Продолжить" if paused else "Пауза"
func pause_on_action():
    paused=false
    toggle()
    timer=FILES[current][4]
    stage.take(timer)
func hide_panel():menu.visible=not menu.visible

func _process(dt):
    var run=stage.observe()
    if not paused:
        timer+=minf(dt,.069)
        if timer>run+.65:timer=0.
        stage.take(minf(run,timer))
    clockbar.value=clampf(timer/run,0,1)

func _unhandled_key_input(action):
    if not action is InputEventKey or not action.pressed or action.echo:return
    var k=action.keycode
    if k>=KEY_1 and k<=KEY_8:choose(k-KEY_1)
    if k==KEY_SPACE:toggle()
    if k==KEY_ESCAPE:get_tree().quit()
    if k==KEY_LEFT:rotate_view(-45.)
    if k==KEY_RIGHT:rotate_view(45.)
    if action.physical_keycode==KEY_H:hide_panel()
    if action.physical_keycode==KEY_R:restart()
    if action.physical_keycode==KEY_F:pause_on_action()
