extends "res://common.gd"

var host
var materials:Array[ShaderMaterial]=[]
var instances:=[]
var built:Node3D
var preset:=-1
var idx:=0
var heading:=0.
var pitch:=36.
var scale_cam:=1.
var shift:=Vector3.ZERO
var selected:=0
var params:Array=[]
var initial:Array=[]
var titles:Array=[]
var names:Array=[]
var limits:Array=[]
var tips:Array=[]
var cameras:Array=[]
var defaults:Array=[]
var memo:Array=[]
var previous:Array=[]
var comparing:=false
var refreshing:=false
var settle_at:=0
var is_high:=false
var saved_shape:=[]
var angles:=[]
var pivot:=Vector3.ZERO
var height:=0.
var toggle_a:=false
var toggle_b:=false
var a_text:=""
var b_text:=""

func init_site(root):
    host=root
    asset=root.asset
    slate=root.slate
    cam=Camera3D.new()
    add_child(cam)
    cam.near=.11
    cam.far=2150.
    cam.environment=air
    air.background_mode=Environment.BG_COLOR
    air.background_color=Color("111b1f")
    air.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    air.ambient_light_energy=.21
    air.ambient_light_color=Color("adbfc9")
    air.ssao_enabled=true
    air.ssao_radius=1.3
    air.ssao_intensity=2.76
    air.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    air.tonemap_exposure=1.
    air.glow_enabled=true
    air.glow_intensity=.5
    air.glow_strength=1.1
    air.glow_bloom=.045
    params=initial.duplicate()
    memo=[defaults[1].duplicate(),toggle_a,toggle_b]
    redraw()

func new_pass():
    if built:
        remove_child(built)
        built.free()
    built=Node3D.new()
    add_child(built)
    instances.clear()
    materials.clear()
    rng.seed=373199

func surface(tone:int,unit:=1.,floor_tone:=0.,accent:=1.)->ShaderMaterial:
    var old:ShaderMaterial=host.reference[tone]
    var material:ShaderMaterial=host.copy_material(old,preload("res://marl.gdshader"),["face","detail","grit","facies","strata","tint"])
    material.set_meta("tone",tone)
    material.set_meta("unit",unit)
    material.set_meta("lining",floor_tone)
    material.set_meta("accent",accent)
    materials.append(material)
    return material

func update_materials():
    for m in materials:
        var old:ShaderMaterial=host.reference[m.get_meta("tone")]
        var shader:Shader=old.shader if host.classic else preload("res://marl.gdshader")
        if m.shader!=shader:
            m.shader=shader
            for key in ["face","detail","grit","facies","strata","tint"]:m.set_shader_parameter(key,old.get_shader_parameter(key))
        m.set_shader_parameter("neck",false)
        m.set_shader_parameter("trace",false)
        m.set_shader_parameter("water",-1000.)
        m.set_shader_parameter("course",deg_to_rad(params[3]))
        m.set_shader_parameter("dip",deg_to_rad(params[2]))
        if not host.classic:
            m.set_shader_parameter("softness",.9 if host.softened else 0.)
            m.set_shader_parameter("unit_scale",m.get_meta("unit"))
            m.set_shader_parameter("lining",m.get_meta("lining"))
            m.set_shader_parameter("accent",m.get_meta("accent"))
    for item in instances:
        var rock:Mesh=host.smooth_rocks[item[1]] if host.softened and not host.classic else host.rocks[item[1]]
        item[0].mesh=rock

func new_mesh(mesh:Mesh,pos:Vector3,mat:Material)->MeshInstance3D:
    var part:=MeshInstance3D.new()
    part.mesh=mesh
    part.position=pos
    part.material_override=mat
    built.add_child(part)
    return part

func boulder(k:int,at:Vector3,dims:Vector3,yaw:float,tilt:float,mat:Material):
    var nm:="r%d%d"%[posmod(floori(k/9.),3),posmod(k,9)]
    var model:Mesh=host.rocks[nm]
    var stone:=new_mesh(model,at,mat)
    var bb:=model.get_aabb()
    stone.basis=Basis.from_euler(Vector3(.047*sin(k),yaw,tilt)).scaled_local(dims/bb.size)
    stone.position=at-stone.basis*bb.get_center()
    instances.append([stone,nm])
    return stone

func person(key:String,at:Vector3,turn:float)->MeshInstance3D:
    var body:=place(key,at,turn)
    body.reparent(built,false)
    return body

func pool(pos:Vector3,colour:String,energy:float,radius:float,shadow:=false):
    var emitter:=light(pos,colour,energy,radius,shadow)
    emitter.reparent(built,false)
    return emitter

func surface_grid(rows:Array,mat:Material,invert:bool,stitch:=false)->MeshInstance3D:
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var n:int=rows[0].size()
    for i in rows.size():
        for j in n:
            st.add_vertex(rows[i][j])
            if i==0 or (j==0 and not stitch):continue
            var b:=i*n+j
            var a:=(b-1 if j!=0 else b+n-1)
            if invert:
                for v in [a-n,b-n,b,a-n,b,a]:st.add_index(v)
            else:
                for v in [a-n,a,b,a-n,b,b-n]:st.add_index(v)
    st.generate_normals()
    return new_mesh(st.commit(),Vector3.ZERO,mat)

func observe(at:Vector3,span:float,turn:float,incline:float,range_m:float):
    var angle:=deg_to_rad(turn+heading)
    var tilt:=deg_to_rad(clampf(incline+pitch,6.,86.))
    var off:=Vector3(sin(angle)*cos(tilt),sin(tilt),cos(angle)*cos(tilt))
    var side:=Vector3(cos(angle),0.,-sin(angle))
    pivot=at+shift
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=span*scale_cam
    var target:=pivot
    if host.panel.visible:
        target+=side*cam.size*.212-off.cross(side)*cam.size*.02
    cam.position=target+off*range_m
    cam.look_at(target,Vector3.UP)

func station(i:int):
    idx=i
    pitch=0.
    heading=0.
    scale_cam=1.
    shift=Vector3.ZERO
    camera_at()
    host.panel.queue_redraw()

func paint():
    update_materials()
    camera_at()

func changed(k:int,v:float):
    var r=limits[k]
    var n:=clampf(snappedf(v,r[2]),r[0],r[1])
    if is_equal_approx(n,params[k]):return
    params[k]=n
    if (is_high and k in [0,1]) or (not is_high and k in [0,1,4,5]):
        settle_at=Time.get_ticks_msec()+(160 if is_high else 84)
    comparing=false
    preset=-1
    refreshing=true
    host.panel.queue_redraw()

func change(k:int):
    if k in range(10,16):station(k-10);return
    if k==40:
        memo=[params.duplicate(),toggle_a,toggle_b]
        comparing=false
        host.panel.announce("Параметры участка запомнены до закрытия")
        return
    if k==41:
        if not comparing:previous=[params.duplicate(),toggle_a,toggle_b]
        var state:Array=previous if comparing else memo
        params=state[0].duplicate()
        toggle_a=state[1]
        toggle_b=state[2]
        preset=-1
        comparing=not comparing
    else:
        comparing=false
        if k in [30,31,32]:
            preset=k-30
            params=defaults[preset].duplicate()
        elif k==44:
            params=initial.duplicate()
            toggle_a=false
            toggle_b=false
            preset=-1
            station(0)
        elif k==42:toggle_a=not toggle_a
        elif k==43:toggle_b=not toggle_b
    refreshing=true
    host.panel.queue_redraw()

func _process(_delta):
    if visible and refreshing:
        if host.panel.sliding>=0 and Time.get_ticks_msec()<settle_at:return
        refreshing=false
        redraw()
        camera_at()
        host.panel.queue_redraw()

func redraw():pass
func camera_at():pass
func info()->Array:return []
func readout(i:int)->String:
    return str(params[i])
