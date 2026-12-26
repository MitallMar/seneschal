extends "res://shoreline.gd"
var focus:=Vector3(0,.56,0)
var span:=16.
var bearing:=0.
var rise:=49.
var view:=0
var remembered:=1
var panel
var dragging:=false
var orbit:=false
func _ready():
    assemble()
    var hud:=CanvasLayer.new()
    add_child(hud)
    panel=preload("res://controls.gd").new()
    panel.world=self
    hud.add_child(panel)
    station(0)
    if OS.get_cmdline_user_args().size()==2 and OS.get_cmdline_user_args()[1] in ["audit","capture","perf"]:
        call_deferred("verify")

func verify():
    var job:=preload("res://inspect.gd").new()
    add_child(job)
    await job.run(self,OS.get_cmdline_user_args())

func station(i:int):
    view=i
    focus=[Vector3(0,.56,0),Vector3(0,.64,0),treasures.position+Vector3(0,.65,0),pit.position+Vector3(0,1.42,0),creature.position+Vector3(0,.4,0),Vector3(1.,.51,.1),Vector3(1.,.51,.1)][i]
    span=[16.,32.,4.6,6.6,5.3,14.,14.][i]
    bearing=[0.,0.,-13.,-24.,-5.,47.,-94.][i]
    rise=[49.,54.,37.,31.,54.,41.,41.][i]
    look(focus,span,bearing,rise)
    panel.queue_redraw()

func select_mode(k:int):
    art_mode=k
    if k>0:remembered=k
    refresh()
    panel.queue_redraw()

func reset_animal():
    player.play("K01_Ambush",0.)
    player.seek(0.,true)
    player.advance(0.)
    player.pause()
    waking=false

func command(k:int):
    match k:
        0,1,2,3:select_mode(k)
        10:select_mode(remembered if art_mode==0 else 0)
        11:
            fixture=not fixture
            if art_mode==0:select_mode(remembered)
        12:panel.visible=not panel.visible
        13,14,15:
            if art_mode==0:select_mode(remembered)
            fixture=true
            if k==13:mined=(mined+1)%4
            if k==14:gem_type=(gem_type+1)%3
            if k==15:
                reset_animal()
                player.play("K01_Ambush",0.)
                waking=true
        16:
            mined=0
            gem_type=0
            fixture=true
            reset_animal()
            select_mode(1)
            station(0)
        _:
            if k>=20 and k<=26:
                if k in [23,24]:
                    fixture=true
                    if art_mode==0:select_mode(remembered)
                station(k-20)
    refresh()
    panel.queue_redraw()

func _process(_delta):
    if waking and not player.is_playing():reset_animal()

func _input(e):
    if e is InputEventKey and e.pressed and not e.echo:
        var key=e.keycode
        if key==KEY_ESCAPE:get_tree().quit()
        if key>=KEY_1 and key<=KEY_4:command(key-KEY_1)
        if key>=KEY_F1 and key<=KEY_F7:command(key-KEY_F1+20)
        var mapping={KEY_TAB:10,KEY_G:11,KEY_H:12,KEY_E:13,KEY_C:14,KEY_SPACE:15,KEY_R:16}
        if mapping.has(key):command(mapping[key])
    if e is InputEventMouseButton:
        if e.button_index==MOUSE_BUTTON_LEFT:
            dragging=false
            if e.pressed:
                var k=panel.hit(e.position)
                if k>=0:command(k)
                else:dragging=true
        if e.button_index==MOUSE_BUTTON_RIGHT:orbit=e.pressed
        if e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            span=clampf(span*(.89 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.124),2.7,35.)
            manual()
    if e is InputEventMouseMotion:
        panel.point(e.position)
        if orbit:
            bearing=clampf(bearing-e.relative.x*.25,-104,55)
            rise=clampf(rise+e.relative.y*.21,24,76)
        if dragging:
            var right=cam.global_basis.x
            focus+=(-right*e.relative.x+right.cross(Vector3.UP)*e.relative.y/sin(deg_to_rad(rise)))*span/get_viewport().get_visible_rect().size.y
            focus.x=clampf(focus.x,-15.,15.)
            focus.z=clampf(focus.z,way(focus.x)-4.,way(focus.x)+4.)
        if orbit or dragging:manual()

func manual():
    view=-1
    look(focus,span,bearing,rise)
    panel.queue_redraw()
