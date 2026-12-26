extends "res://palette.gd"

const SLIDERS:=[[-1.95,1.30,.01],[0.,1.,.01],[-38.,38.,1.],[-180.,180.,1.],[.86,2.95,.01],[0.,2.65,.01]]
const INPUTS:=[[-1.73,.05,12.,24.,1.66,1.36],[1.24,.05,12.,24.,1.66,1.36],[-.65,1.,-23.,-21.,1.24,2.24]]
var panel
var zone:=0
var sites:=[null,null,null]
var active
var hidden:={}
var focus:=Vector3.ZERO
var span:=31.
var yaw:=5.
var elevation:=46.
var view:=0
var dragging:=false
var orbit:=false
var preset:=-1
var swapped:=false
var previous:=INPUTS[1].duplicate()
var comparison:=[]
var other_line:=true
var old_line:=true
var sill:float
var dry_marker:float
var dirty:=false
var paused_wave:=false

func _ready():
    setup()
    store_basin()
    sill=Array(rise_curve).min()
    dry_marker=land(15.5,2.03)
    var holder:=CanvasLayer.new()
    add_child(holder)
    panel=preload("res://panel.gd").new()
    panel.world=self
    holder.add_child(panel)
    station(0)
    print("READY profiles=",rocks.size()," ledges=",layers.size()," sill=",sill," spoil=",dry_marker)
    var args:=OS.get_cmdline_user_args()
    if args.size()==2 and args[1] in ["audit","capture","preview","perf"]:
        call_deferred("run_test",args)

func run_test(args):
    var job:=preload("res://verify.gd").new()
    add_child(job)
    await job.run(self,args)

func _process(d:float):
    if not paused_wave:
        still_time+=minf(d,.1)
        water_mat.set_shader_parameter("clock",still_time)
        if zone==2:active.water.set_shader_parameter("clock",still_time)
    if dirty:apply_values()

func fallen_count()->int:
    var n:=0
    for b in falling:
        if values[1]>=b[6]+.33:n+=1
    return n

func dry_diff()->float:
    return dry_marker+values[5]-values[0]

func station(k:int):
    if zone:
        active.station(k)
        return
    view=k
    focus=STATIONS[k]
    span=[31.2,24.8,16.,13.4,15.2,14.4][k]
    yaw=[5.,-7.,-4.,-29.,-8.,26.][k]
    elevation=[46.,59.,36.,41.,20.,55.][k]
    point_camera()

func point_camera():
    if zone:
        active.camera_at()
        panel.queue_redraw()
        return
    var side:=Vector3(cos(deg_to_rad(yaw)),0.,-sin(deg_to_rad(yaw)))
    var target:=focus
    if panel.visible:
        target+=side*span*.213
        target.y-=span*.035
    look(target,span,yaw,elevation)
    cutaway(focus,yaw,elevation)
    panel.queue_redraw()

func apply_values():
    dirty=false
    update_pile()
    surface_update()
    update_rocks()
    update_bridge()
    panel.queue_redraw()

func set_value(k:int,n:float):
    if zone:
        active.changed(k,n)
        return
    var limits=SLIDERS[k]
    var v:=clampf(snappedf(n,limits[2]),limits[0],limits[1])
    if is_equal_approx(values[k],v):return
    values[k]=v
    swapped=false
    preset=-1
    dirty=true
    panel.queue_redraw()

func visit(n:int):
    if n==zone:return
    if zone:active.visible=false
    for ob in original_nodes:
        if zone==0:hidden[ob]=ob.visible
        ob.visible=n==0 and hidden.get(ob,true)
    zone=n
    panel.sliding=-1
    panel.hover=-1
    panel.note_left=0.
    orbit=false
    dragging=false
    active=sites[n]
    if n==0:
        cam.current=true
        point_camera()
    else:
        if active==null:
            active=preload("res://bore.gd").new() if n==1 else preload("res://chasm.gd").new()
            sites[n]=active
            add_child(active)
            active.init_site(self)
            active.station(0)
        active.visible=true
        active.cam.current=true
        active.paint()
    panel.queue_redraw()

func command(k:int):
    if k>=60 and k<=62:
        visit(k-60)
        return
    if zone==2 and k>=90:
        var level:float=1.-float(k-90)/active.segments
        active.station(0)
        active.params[5]=level
        active.camera_at()
        panel.queue_redraw()
        return
    if zone and k not in [45,50,51,52]:
        active.change(k)
        panel.queue_redraw()
        return
    if k==50 or k==51 or k==52:
        if k==52:
            softened=not softened
            classic=false
        else:classic=k==50
        paint_basin()
        if zone:active.paint()
        panel.queue_redraw()
        return
    if k>=10 and k<16:
        station(k-10)
    elif k>=30 and k<33:
        preset=k-30
        values=INPUTS[preset].duplicate()
        swapped=false
        apply_values()
    elif k==40:
        previous=values.duplicate()
        old_line=show_line
        swapped=false
        panel.announce("Состояние запомнено до закрытия лаборатории")
    elif k==41:
        if not swapped:
            comparison=values.duplicate()
            other_line=show_line
            values=previous.duplicate()
            show_line=old_line
        else:
            values=comparison.duplicate()
            show_line=other_line
        swapped=not swapped
        preset=-1
        apply_values()
        panel.announce("Запомненный вид" if swapped else "Возврат к изменённому виду")
    elif k==42:
        show_line=not show_line
        swapped=false
        apply_values()
    elif k==43:
        panel.labels=not panel.labels
        if panel.labels and span<17.:station(0)
    elif k==44:
        values=FACTORY.duplicate()
        show_line=true
        preset=-1
        swapped=false
        panel.labels=false
        apply_values()
        station(0)
    elif k==45:
        panel.sliding=-1
        panel.visible=not panel.visible
        panel.hover=-1
        point_camera()
    panel.queue_redraw()

func _notification(what):
    if what==NOTIFICATION_APPLICATION_FOCUS_OUT:
        dragging=false
        orbit=false
        if panel:panel.sliding=-1

func _input(e):
    if e is InputEventKey and e.pressed and not e.echo:
        var key=e.keycode
        if key==KEY_ESCAPE:get_tree().quit()
        if key>=KEY_1 and key<=KEY_6:command(10+key-KEY_1)
        if key>=KEY_F1 and key<=KEY_F6:command(10+key-KEY_F1)
        var mapping={KEY_F7:60,KEY_F8:61,KEY_F9:62,KEY_B:51 if classic else 50,KEY_TAB:41,KEY_M:40,KEY_L:43,KEY_H:45,KEY_R:44}
        if mapping.has(key):command(mapping[key])
        elif mapping.has(e.physical_keycode):command(mapping[e.physical_keycode])
        if key==KEY_F11:
            var win:=get_window()
            win.mode=Window.MODE_WINDOWED if win.mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
        return
    if e is InputEventMouse:
        if panel.handle(e):return
    if e is InputEventMouseButton:
        if e.button_index==MOUSE_BUTTON_LEFT:
            if e.double_click and e.pressed and not panel.visible:command(45);return
            dragging=e.pressed
        if e.button_index==MOUSE_BUTTON_RIGHT:orbit=e.pressed
        if e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            if zone:
                active.scale_cam=clampf(active.scale_cam*(.89 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.124),.28,1.65)
                point_camera()
                return
            span=clampf(span*(.89 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.124),4.,35.)
            view=-1
            point_camera()
    if e is InputEventMouseMotion:
        if zone:
            if orbit:
                active.heading=wrapf(active.heading-e.relative.x*.24,-180.,180.)
                active.pitch=clampf(active.pitch+e.relative.y*.21,-60.,65.)
            if dragging:
                var speed:float=active.cam.size/900. if active.cam.projection==Camera3D.PROJECTION_ORTHOGONAL else .028
                if zone==1:
                    active.shift.x=clampf(active.shift.x-e.relative.x*speed,-5.,5.)
                    active.shift.z=clampf(active.shift.z+e.relative.y*speed,-25.,25.)
                else:
                    active.shift=(active.shift+(-active.cam.global_basis.x*e.relative.x+active.cam.global_basis.y*e.relative.y)*speed).limit_length(500.)
            if orbit or dragging:point_camera()
            return
        if orbit:
            yaw=wrapf(yaw-e.relative.x*.24,-180.,180.)
            elevation=clampf(elevation+e.relative.y*.21,19,78)
        if dragging:
            var side:=cam.global_basis.x
            focus+=(-side*e.relative.x+side.cross(Vector3.UP)*e.relative.y/sin(deg_to_rad(elevation)))*span/900.
            focus.x=clampf(focus.x,-16.,17.)
            focus.z=clampf(focus.z,-10.,10.)
        if orbit or dragging:
            view=-1
            point_camera()
