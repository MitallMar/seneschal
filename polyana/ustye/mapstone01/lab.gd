extends "res://common.gd"

const Field=preload("res://field.gd")
const Base=preload("res://surface.gd")
const FULL:=0
const PLAN:=1
const BARE:=2
const SEP:=1.92
var field:=Field.new()
var base:Base
var scatter:=preload("res://scatter.gd").new()
var cut:=true
var mode:=FULL
var prior:=FULL
var path_id:=0
var cursor:=0.
var sign_dir:=1
var walking:=false
var follow:=false
var speed:=3.6
var clock:=0.
var anim:=true
var tilt:=45.
var angle:=0.
var span:=21.
var focus:=Vector3.ZERO
var preset:=1
var ground:MeshInstance3D
var cliffs:MeshInstance3D
var roof:MeshInstance3D
var pool:MeshInstance3D
var plan:MeshInstance3D
var stone:=ShaderMaterial.new()
var soil:=ShaderMaterial.new()
var liquid:=ShaderMaterial.new()
var bare_rock:=StandardMaterial3D.new()
var bare_pool:=StandardMaterial3D.new()
var bare_land:=StandardMaterial3D.new()
var lights:Array=[]
var amber:OmniLight3D
var cargo:MeshInstance3D
var cargo_seen:=false
var members:Array[Vector3]=[]
var hud
var test
var stage_ms:=0.
var active_line:Curve2D
var path_max:=0.
var rounds:=0
var at_turn:=0.

func _ready():
    var started:=Time.get_ticks_usec()
    base=Base.new(field)
    var field_time:=Time.get_ticks_usec()
    configure()
    paint()
    ground=show_mesh(base.build(base.terrain,base.floor_ix,base.bank),Vector3.ZERO,soil)
    cliffs=show_mesh(base.build(base.walls,base.wall_ix),Vector3.ZERO,stone)
    roof=show_mesh(base.build(base.ceiling,base.roof_ix),Vector3.ZERO,stone)
    var water:=base.terrain.duplicate()
    for i in water.size():water[i].y=Base.LEVEL
    pool=show_mesh(base.build(water,base.water_ix),Vector3.ZERO,liquid)
    pool.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var geometry_time:=Time.get_ticks_usec()
    add_child(scatter)
    scatter.populate(field,base,stone)
    var rocks_time:=Time.get_ticks_usec()
    make_plan()
    team()
    set_path(0)
    set_mode(FULL)
    view(1)
    hud=preload("res://hud.gd").new()
    add_child(hud)
    hud.bind(self)
    stage_ms=(Time.get_ticks_usec()-started)/1000.
    print("Stages ms field %.2f meshes+materials %.2f rocks %.2f"%[(field_time-started)*.001,(geometry_time-field_time)*.001,(rocks_time-geometry_time)*.001])
    print("MapStone01 ",field.data.stamp," build ",stage_ms," ms · area ",base.area_min," warp ",base.shift_max)
    var args:=OS.get_cmdline_user_args()
    if args.size()==2 and args[1] in ["audit","capture","preview","perf"]:
        test=preload("res://verify.gd").new()
        add_child(test)
        test.call_deferred("run",self,args)

func configure():
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.near=.1
    cam.far=190.
    cam.environment=air
    add_child(cam)
    cam.current=true
    air.background_mode=Environment.BG_COLOR
    air.background_color=Color("0c151c")
    air.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    air.ambient_light_energy=.195
    air.ambient_light_color=Color("a7bbcd")
    air.ssao_enabled=true
    air.ssao_radius=1.48
    air.ssao_intensity=3.45
    air.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    air.tonemap_exposure=1.
    air.glow_enabled=true
    air.glow_intensity=.39
    air.glow_strength=1.02
    air.glow_bloom=.046
    key_light=directional(Vector3(-7,11,5),"ccdeec",.34,true)
    back_light=directional(Vector3(3,5,-7),"98b4d7",.115,false)
    for row in [
        [-7.,6.,4.,"98dbed",10.9,17.],[1.,4.5,8.,"95ced3",2.75,10.],
        [12.,5.,4.,"b3c9df",5.,13.],[-12.,5.,-12.,"b0d8e6",11.8,16.],
        [-9.,5.,-32.,"77aec8",6.,15.],[-21.,5.,-29.,"f6c184",3.9,12.],
        [-14.,6.,18.,"99b9d1",5.5,17.],[9.,6.,24.,"e6d3ad",5.5,15.]]:
        lights.append(light(Vector3(row[0],row[1],row[2]),row[3],row[4],row[5]))
    lamp=light(Vector3.ZERO,"ffb65c",4.45,9.,true)
    lamp.omni_attenuation=1.12
    amber=light(Vector3.ZERO,"ff9443",1.58,5.)

func paint():
    slate=load("res://art/rock_face_03/RockFace03.tres")
    stone.shader=preload("res://stone.gdshader")
    var params:={"face":slate.albedo_texture,"detail":slate.normal_texture,"grit":slate.roughness_texture,
        "tint":Color("afb3af"),"strata":true,"water":Base.LEVEL,"dip":.21,"course":.62,"softness":.86,"trace":false}
    for key in params:stone.set_shader_parameter(key,params[key])
    soil.shader=preload("res://ground.gdshader")
    soil.set_shader_parameter("slab",slate.albedo_texture)
    for pair in [["sand","gravelly_sand_diff"],["rock","rocky_trail_diff"],["fine","gravelly_sand_nor_gl"],["coarse","rocky_trail_nor_gl"]]:
        soil.set_shader_parameter(pair[0],load("res://materials/"+pair[1]+"_1k.jpg"))
    liquid.shader=preload("res://pool.gdshader")
    liquid.set_shader_parameter("grit",load("res://materials/rocky_trail_rough_1k.jpg"))
    bare_land=basic("adaba1")
    bare_pool=basic("438293")
    bare_rock=basic("606870")

func make_plan():
    var plane:=PlaneMesh.new()
    plane.size=Vector2(field.size)*field.step
    var m:=ShaderMaterial.new()
    m.shader=preload("res://flat.gdshader")
    var tex:=Image.create(field.size.x,field.size.y,false,Image.FORMAT_RGBA8)
    for i in field.mat.size():
        tex.set_pixel(i%field.size.x,i/field.size.x,[Color(.024,.037,.049),Color(.51,.42,.29),Color(.036,.212,.29)][field.mat[i]])
    m.set_shader_parameter("plan",ImageTexture.create_from_image(tex))
    m.set_shader_parameter("cells",Vector2(field.size))
    plan=show_mesh(plane,Vector3(0.,-.8,0.),m)

func team():
    for who in ["scout","mage","guard"]:
        var m:=place(who,Vector3.ZERO,0.)
        members.append(Vector3.ZERO)
        people.append(m)
    var item:=BoxMesh.new()
    item.size=Vector3(.32,.23,.2)
    var at:=field.center(Field.B)+Vector2(.44,-.15)
    cargo=show_mesh(item,Vector3(at.x,base.height(at)+.115,at.y),basic("bd7630"))
    cargo.visible=false

func set_path(id:int):
    path_id=id
    active_line=field.lines[id]
    path_max=active_line.get_baked_length()-2.*SEP
    cursor=0.
    sign_dir=1
    rounds=0
    at_turn=0.
    walking=false
    cargo_seen=false
    update_team()

func update_team():
    for i in 3:
        var d:=cursor+SEP*i
        var here:=active_line.sample_baked(d)
        var a:=active_line.sample_baked(maxf(d-.16,0.))
        var b:=active_line.sample_baked(minf(d+.16,active_line.get_baked_length()))
        var v:Vector2=(b-a)*sign_dir
        var pos:=Vector3(here.x,base.height(here),here.y)
        members[i]=pos
        people[i].position=pos-Vector3.UP*people[i].mesh.get_aabb().position.y
        people[i].rotation.y=-v.angle()-PI*.5
        stone.set_shader_parameter(["lead","mage_pos","tail"][i],pos+Vector3.UP*.93)
    var mage:MeshInstance3D=people[1]
    mark=mage.to_global(Vector3(-.472,1.886,-.418))
    lamp.position=mark+Vector3(-.09,-.24,.1)
    amber.position=mark+Vector3(.4,.1,.4)
    liquid.set_shader_parameter("source",mark)
    if not cargo_seen:
        for pt in members:
            if field.sees(Vector2(pt.x,pt.z),field.center(Field.B)):cargo_seen=true
    cargo.visible=cargo_seen and mode!=PLAN
    if follow:
        focus=members[1]+Vector3.UP*.73
        aim()

func advance(delta:float):
    if at_turn>0.:
        at_turn=maxf(0.,at_turn-delta)
        return
    cursor=clampf(cursor+delta*speed*sign_dir*(1. if sign_dir>0 else .78),0.,path_max)
    if cursor>=path_max and sign_dir==1:
        if not field.haulable[path_id]:
            walking=false
            return
        sign_dir=-1
        at_turn=.7
    elif cursor<=0. and sign_dir==-1:
        sign_dir=1
        rounds+=1
        at_turn=.7
        walking=false
    update_team()

func set_mode(id:int):
    mode=id
    if mode!=PLAN:prior=mode
    plan.visible=mode==PLAN
    for part in [ground,cliffs,roof,pool,cargo]:part.visible=mode!=PLAN
    scatter.visible=mode==FULL
    for obj in people:obj.visible=mode!=PLAN
    for l in lights:l.visible=mode==FULL
    lamp.visible=mode!=PLAN
    amber.visible=mode!=PLAN
    ground.material_override=soil if mode==FULL else bare_land
    cliffs.material_override=stone if mode==FULL else bare_rock
    roof.material_override=stone if mode==FULL else bare_rock
    pool.material_override=liquid if mode==FULL else bare_pool
    air.ssao_enabled=mode==FULL
    air.glow_enabled=mode==FULL
    update_team()

func aim():
    angle=wrapf(angle,-180.,180.)
    span=clampf(span,6.,115.)
    tilt=clampf(tilt,18.,89.8)
    focus.x=clampf(focus.x,-35.,35.)
    focus.z=clampf(focus.z,-47.5,47.5)
    look(focus,span,angle,tilt)

func view(id:int):
    preset=id
    follow=false
    match id:
        1:focus=Vector3(-1.,.8,4.5);angle=-32.;tilt=39.;span=20.
        2:focus=Vector3(3.,.1,6.);angle=0.;tilt=84.;span=29.
        3:focus=Vector3(-11.,-.8,-12.);angle=11.;tilt=33.;span=18.
        4:focus=members[1]+Vector3.UP*.7;angle=-52.;tilt=26.;span=9.;follow=true
        5:focus=Vector3.ZERO;angle=0.;tilt=89.8;span=108.
    aim()

func _input(e):
    if e is InputEventKey and e.pressed and not e.echo:
        var k:int=e.physical_keycode if e.physical_keycode else e.keycode
        match k:
            KEY_1,KEY_2,KEY_3,KEY_4,KEY_5:view(k-KEY_0)
            KEY_TAB:set_mode(prior if mode==PLAN else PLAN)
            KEY_B:set_mode(FULL if mode==BARE else BARE)
            KEY_H:hud.visible=not hud.visible
            KEY_L:scatter.lighter(not scatter.simplified)
            KEY_C:cut=not cut;stone.set_shader_parameter("reveal",cut)
            KEY_F:follow=not follow;update_team()
            KEY_M:hud.guide=not hud.guide
            KEY_R:set_path(1-path_id);view(4);span=20.;tilt=48.;aim()
            KEY_SPACE:walking=not walking
            KEY_HOME:
                set_path(0)
                set_mode(FULL)
                view(1)
                cut=true
                scatter.lighter(false)
                hud.guide=false
                hud.help=false
                hud.visible=true
                stone.set_shader_parameter("reveal",true)
            KEY_F1:hud.help=not hud.help;hud.visible=true
            KEY_F11:
                get_window().mode=Window.MODE_WINDOWED if get_window().mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
            KEY_ESCAPE:
                if hud.help:hud.help=false
                else:get_tree().quit()
    elif e is InputEventMouseButton and e.pressed:
        match e.button_index:
            MOUSE_BUTTON_WHEEL_UP:span*=.89;aim()
            MOUSE_BUTTON_WHEEL_DOWN:span/=.89;aim()
            MOUSE_BUTTON_LEFT:
                if e.double_click:hud.visible=true
                elif hud.visible:
                    var key:int=hud.click(e.position)
                    if key:
                        var action:=InputEventKey.new()
                        action.keycode=key
                        action.pressed=true
                        _input(action)
    elif e is InputEventMouseMotion:
        if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            angle-=e.relative.x*.35
            tilt+=e.relative.y*.24
            aim()
        if e.button_mask & MOUSE_BUTTON_MASK_LEFT:
            follow=false
            var pan:=Vector3(-e.relative.x,0.,-e.relative.y/sin(deg_to_rad(tilt)))
            focus+=pan.rotated(Vector3.UP,deg_to_rad(angle))*span/get_viewport().get_visible_rect().size.y
            aim()

func _process(delta):
    var turn:=Input.get_axis("ui_left","ui_right")
    if turn:
        angle+=turn*delta*71.
        aim()
    if anim:
        clock+=delta
        liquid.set_shader_parameter("clock",clock)
    if walking:advance(minf(delta,.05))
    if hud.visible:hud.queue_redraw()
