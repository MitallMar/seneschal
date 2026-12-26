extends Node3D
# Same scene and geometry in every run. Only texture imports change.

const TITLES={"raw":"Без сжатия","bc":"Стандарт","hq":"Высокое качество"}
const ROWS=["IFSIFFII","FIFIIFSI","IFIFFIIF","SIIFIFIF","IFFISIFI"]
const HOUSES={"I":"inn","F":"forge","S":"scales"}
const SHOTS=["town","street","small","timber","forge","arch","roof","grain","metal"]
var profile:="raw"
var mode:="view"
var dest:=""
var requested:=720
var library:Dictionary={}
var surface_notes:Dictionary={}
var tex:Dictionary={}
var mtl:Dictionary={}
var groups:Dictionary={}
var report:Dictionary={}
var cam:=Camera3D.new()
var sun:=DirectionalLight3D.new()
var env:=Environment.new()
var vr:RID
var triangles:=0
var count:=0
var visible_centers:Array[Vector3]=[]
var fpsbox:Label
var ui:CanvasLayer
var selected:=0
var look_at_pt:=Vector3.ZERO
var yaw:=0.0
var tilt:=0.0
var span:=120.
var dist:=160.
var ortho:=true
var paused:=true
var elapsed:=0.0

func _ready():
    var args:=OS.get_cmdline_user_args()
    if args.size()>=2:
        mode=args[0]
        profile=args[1]
    if args.size()>=3:dest=args[2]
    if args.size()>=4:requested=int(args[3])
    if not TITLES.has(profile):
        fail("bad profile")
        return
    vr=get_viewport().get_viewport_rid()
    if mode!="view" and DisplayServer.get_name()!="headless":
        DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    Engine.max_fps=60 if mode=="view" else 0
    RenderingServer.viewport_set_measure_render_time(vr,true)
    build()
    if count!=40 or triangles!=1904368:
        fail("count %s / triangles %s"%[count,triangles])
        return
    var rd:=RenderingServer.get_rendering_device()
    report["size_3d"]=get_viewport().scaling_3d_scale
    report["msaa"]=get_viewport().msaa_3d
    report["api"]=RenderingServer.get_current_rendering_method()
    report["driver"]=RenderingServer.get_current_rendering_driver_name()
    report["gpu"]=RenderingServer.get_video_adapter_name()
    report["resolution"]=[get_viewport().size.x,get_viewport().size.y]
    report["vsync"]=DisplayServer.window_get_vsync_mode()
    report["mode"]=mode
    report["buildings"]=count
    report["shapes"]=ROWS
    report["profile"]=profile
    report["pid"]=OS.get_process_id()
    report["triangles"]=triangles
    report["version"]=Engine.get_version_info()["string"]
    report["fps_cap"]=Engine.max_fps
    report["materials"]=mtl.size()
    print("GEOMETRY ",count," instances ",triangles," tris ",mtl.size()," bindings")
    if rd!=null:
        var bytes:=0
        var fmt:Dictionary={}
        var layout:Dictionary={}
        for key in tex:
            var map:Texture2D=tex[key]
            var gpu_format:=rd.texture_get_format(RenderingServer.texture_get_rd_texture(map.get_rid()))
            var gpu_name=str(gpu_format.format)
            var img=map.get_image()
            var name=ClassDB.class_get_enum_constants("Image","Format")[img.get_format()]
            var sz=img.get_data_size()
            if gpu_format.mipmaps<2:
                fail("No mip chain "+key)
                return
            layout[key]=[name,sz,gpu_format.width,gpu_format.height,gpu_format.mipmaps,gpu_name]
            fmt[name]=fmt.get(name,0)+1
            bytes+=sz
        report["pixel_formats"]=fmt
        report["layouts"]=layout
        report["image_bytes"]=bytes
        print("MAPS ",profile," ",tex.size()," ",fmt," bytes=",bytes)
    if tex.size()!=41 or mtl.size()!=25:
        fail("bad map count")
        return
    library[profile]=tex
    choose(0)
    if mode=="view":
        controls()
        return
    if mode=="load":
        get_tree().quit()
        return
    if get_viewport().size!=Vector2i(1920,1080) or DisplayServer.window_get_vsync_mode()!=DisplayServer.VSYNC_DISABLED:
        fail("window config "+str(report.resolution)+" "+str(report.vsync))
        return
    if mode=="paired":call_deferred("paired")
    elif mode=="capture":call_deferred("capture")
    else:call_deferred("bench")

func fail(s:String):
    push_error(s)
    get_tree().quit(4)

func material(code:String,props:Dictionary,mat:StandardMaterial3D)->StandardMaterial3D:
    if mtl.has(code):return mtl[code]
    mat.vertex_color_use_as_albedo=true
    mat.vertex_color_is_srgb=false
    mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    if props.has("base"):mat.albedo_texture=tex[props.base]
    if props.has("normal"):
        mat.normal_enabled=true
        mat.normal_texture=tex[props.normal]
        mat.normal_scale=props.strength
    if props.has("orm"):
        mat.metallic=1
        mat.roughness=1
        mat.roughness_texture=tex[props.orm]
        mat.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_GREEN
        mat.metallic_texture=tex[props.orm]
        mat.metallic_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_BLUE
    mtl[code]=mat
    return mat

func build():
    var bindings:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://bindings.json"))
    surface_notes=bindings
    var hashes:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://hashes.json"))
    for name in hashes:
        var path="res://"+profile+"/"+name
        var image:=load(path) as Texture2D
        if not image:
            fail("Missing "+path)
            return
        tex[name]=image
    var faces:Dictionary={}
    for key in HOUSES:
        var scene=load("res://geo/"+HOUSES[key]+".gltf")
        var house=scene.instantiate()
        var tris:=0
        for mesh in house.find_children("*","MeshInstance3D",true,false):
            var m:Mesh=mesh.mesh
            for i in m.get_surface_count():
                var mat:=m.surface_get_material(i) as StandardMaterial3D
                var id:=mat.resource_name
                if not bindings.has(id):
                    fail("Unbound "+id)
                    return
                mesh.set_surface_override_material(i,material(id,bindings[id],mat))
                var a=m.surface_get_arrays(i)
                tris+=int(a[Mesh.ARRAY_INDEX].size()/3.0)
        print("MODEL ",key," ",tris)
        faces[key]=tris
        groups[key]=house
    for j in ROWS.size():
        for i in ROWS[j].length():
            var key=ROWS[j][i]
            var h:=groups[key].duplicate() as Node3D
            var point:=Vector3((i-3.5)*21.,0,(j-2.)*21.)
            h.position=point
            h.rotation.y=PI if j%2==1 else 0.
            h.name="Lot_"+str(j)+"_"+str(i)
            add_child(h)
            visible_centers.append(point+Vector3.UP*4)
            count+=1
            triangles+=faces[key]
    for key in groups:groups[key].free()
    groups.clear()
    var plane:=PlaneMesh.new()
    plane.size=Vector2(490,490)
    var earth:=MeshInstance3D.new()
    earth.mesh=plane
    var soil:=StandardMaterial3D.new()
    soil.albedo_texture=load("res://geo/mud.jpg")
    soil.albedo_color=Color("615849")
    soil.uv1_scale=Vector3(111,111,111)
    soil.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    soil.roughness=.85
    earth.material_override=soil
    earth.position.y=-.008
    add_child(earth)
    var people:=load("res://geo/walker.glb") as PackedScene
    for x in [-50.,-31.,-13.,-11.5,3.,10.,20.,37.,54.]:
        var hero:=people.instantiate() as Node3D
        hero.position=Vector3(x,0,9.3+1.12*sin(x))
        hero.rotation.y=pi_rot(x)
        add_child(hero)
    for idx in [1]:
        var lot:=Node3D.new()
        add_child(lot)
        lot.position=Vector3(0,0,0 if idx==1 else 21)
        lot.rotation.y=PI if idx==-1 else 0.
        for x in [-52.5,-10.5,10.5,73.5]:
            if idx<0:continue
            glow(lot,Vector3(x-2.27,1.63,1.19),1.38)
            glow(lot,Vector3(x-5.65,.83,.94),.53)
        if idx==1:
            for x in [-31.5,31.5]:
                glow(lot,Vector3(x+2.41,2.06,5.47),.77)
                glow(lot,Vector3(x+4.87,2.06,5.47),.77)
    cam.near=.1
    cam.far=440.
    cam.fov=39.
    add_child(cam)
    cam.current=true
    var world:=WorldEnvironment.new()
    world.environment=env
    add_child(world)
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("687378")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("c4d2e2")
    env.ambient_light_energy=.76
    env.tonemap_mode=Environment.TONE_MAPPER_ACES
    env.tonemap_exposure=.87
    env.ssao_enabled=true
    env.ssao_radius=1.2
    env.ssao_intensity=2.2
    add_child(sun)
    sun.rotation_degrees=Vector3(-52,-34,0)
    sun.shadow_enabled=true
    sun.shadow_bias=.065
    sun.shadow_normal_bias=.63
    sun.directional_shadow_max_distance=265
    sun.light_color=Color("fff1db")
    sun.light_energy=.84

func pi_rot(x:float)->float:
    return PI+.4*sin(2*x)

func glow(parent:Node3D,point:Vector3,w:float):
    var l:=OmniLight3D.new()
    l.light_color=Color("ff973f")
    l.light_energy=w
    l.omni_range=3.17
    parent.add_child(l)
    l.position=point

func angle():
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL if ortho else Camera3D.PROJECTION_PERSPECTIVE
    cam.size=span
    cam.position=look_at_pt+Vector3(sin(yaw)*cos(tilt),sin(tilt),cos(yaw)*cos(tilt))*dist
    cam.look_at(look_at_pt,Vector3.UP)

func track(route:int,t:float):
    ortho=true
    var u:=t*TAU
    match route:
        0:
            look_at_pt=Vector3(0,3.8,0)
            span=122.
            yaw=.157*sin(u)
            tilt=1.034+.092*cos(u)
            dist=165.
        1:
            look_at_pt=Vector3(-48.*cos(u),2.6,6.+4.*sin(2*u))
            span=32.
            yaw=.44*sin(u+.5)
            tilt=.86+.157*cos(2*u)
            dist=58.
        2:
            look_at_pt=Vector3(-30.*cos(u),3.7,3.4+1.24*sin(2*u))
            span=16.
            yaw=.34*sin(2*u+.25)
            tilt=.731+.14*cos(u)
            dist=34.
    angle()

func frame_at(pt:Vector3,sd:float,heading:float,slant:float):
    ortho=false
    look_at_pt=pt
    yaw=heading
    tilt=slant
    dist=sd
    angle()

func choose(i:int):
    selected=i
    match i:
        0:track(0,.176)
        1:track(1,.17)
        2:track(2,.091)
        3:frame_at(Vector3(-32.8,4.0,4.34),8.65,-.31,.154)
        4:frame_at(Vector3(-12.81,2.18,1.8),10.75,-.37,.12)
        5:frame_at(Vector3(13.13,2.95,45.37),10.09,.33,.13)
        6:frame_at(Vector3(-31.5,7.9,2.4),10.8,.26,.735)
        7:frame_at(Vector3(-34.41,3.98,5.08),3.48,-.17,.145)
        8:frame_at(Vector3(14.03,2.61,45.55),3.96,-.24,.15)

func mem()->Array:
    var rd:=RenderingServer.get_rendering_device()
    return [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED),RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED),RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED),rd.get_memory_usage(RenderingDevice.MEMORY_TEXTURES),rd.get_memory_usage(RenderingDevice.MEMORY_TOTAL)]

func result():
    var f=FileAccess.open(dest+"/info.json",FileAccess.WRITE)
    f.store_string(JSON.stringify(report,"\t"))
    f.close()
    print("YARD40_OK ",profile," ",mode)
    get_tree().quit()

func shot(path:String):
    for frame in 7:await get_tree().process_frame
    await RenderingServer.frame_post_draw
    var im:=get_viewport().get_texture().get_image()
    if im.get_size()!=Vector2i(1920,1080) or im.save_png(path)!=OK:fail(path)

func capture():
    for i in SHOTS.size():
        choose(i)
        await shot(dest+"/"+SHOTS[i]+".png")
    choose(3)
    await shot(dest+"/repeat.png")
    report["memory"]=mem()
    result()

func viewport_count(what:int,attr:int)->int:
    return RenderingServer.viewport_get_render_info(vr,what,attr)

func bench():
    var buffer:=PackedFloat64Array()
    var cols:=["route","frame","us","gpu_ms","cpu_ms","draws","primitives","shadow_draws","shadow_primitives","objects"]
    buffer.resize(requested*3*cols.size())
    var index:=0
    var ranges:Array=[]
    var snapshots:Array=[]
    var centers:=40
    var warmup:=clampi(requested,45,760)
    for route in 3:
        for i in range(warmup):
            track(route,float(i)/warmup)
            await get_tree().process_frame
        if route==0:
            for t in [0.,.125,.25,.375,.5,.625,.75,.875]:
                track(0,t)
                var n:=0
                for center in visible_centers:
                    if cam.is_position_in_frustum(center):n+=1
                centers=mini(centers,n)
            track(0,0.)
            for i in 12:await get_tree().process_frame
        snapshots.append(mem())
        var start=Time.get_unix_time_from_system()
        var then=Time.get_ticks_usec()
        for i in requested:
            track(route,float(i)/requested)
            await get_tree().process_frame
            var now=Time.get_ticks_usec()
            buffer[index]=route
            buffer[index+1]=i
            buffer[index+2]=now-then
            buffer[index+3]=RenderingServer.viewport_get_measured_render_time_gpu(vr)
            buffer[index+4]=RenderingServer.viewport_get_measured_render_time_cpu(vr)
            buffer[index+5]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
            buffer[index+6]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
            buffer[index+7]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
            buffer[index+8]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
            buffer[index+9]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME)
            index+=cols.size()
            then=now
        ranges.append([start,Time.get_unix_time_from_system()])
        snapshots.append(mem())
    report["columns"]=cols
    report["centers"]=centers
    report["memory"]=snapshots
    report["warmup"]=warmup
    report["n"]=requested
    report["ranges"]=ranges
    var f=FileAccess.open(dest+"/frames.bin",FileAccess.WRITE)
    f.store_buffer(buffer.to_byte_array())
    f.close()
    print("MEM ",snapshots[0]," centers ",centers)
    result()

func grab(code:String)->Dictionary:
    var package:Dictionary={}
    for path in tex:package[path]=load("res://"+code+"/"+path)
    return package

func switch_to(code:String):
    if not library.has(code):library[code]=grab(code)
    profile=code
    tex=library[code]
    for k in mtl:
        var mat:StandardMaterial3D=mtl[k]
        var b:Dictionary=surface_notes[k]
        if b.has("base"):mat.albedo_texture=tex[b.base]
        if b.has("normal"):mat.normal_texture=tex[b.normal]
        if b.has("orm"):
            mat.roughness_texture=tex[b.orm]
            mat.metallic_texture=tex[b.orm]
    if mode=="view":refresh()

func paired():
    var series:=[["raw","bc","hq"],["hq","bc","raw"],["bc","hq","raw"],["raw","hq","bc"],["hq","raw","bc"],["bc","raw","hq"]]
    for key in ["bc","hq","raw"]:
        switch_to(key)
        for j in 3:
            for i in 60:
                track(j,float(i)/60.)
                await get_tree().process_frame
    var rows:=PackedFloat64Array()
    var c:=0
    var fields:=["round","route","profile","position","frame","us","gpu_ms","cpu_ms","draws","primitives"]
    rows.resize(12*3*3*requested*fields.size())
    for block in 12:
        for i0 in 3:
            var s:=(block+i0)%3
            var order:Array=series[(block+s*2)%6]
            for j in 3:
                var k:String=order[j]
                switch_to(k)
                for i in range(-48,0):
                    track(s,float(i)/requested)
                    await get_tree().process_frame
                var start=Time.get_ticks_usec()
                for i in requested:
                    track(s,float(i)/requested)
                    await get_tree().process_frame
                    var next=Time.get_ticks_usec()
                    rows[c]=block
                    rows[c+1]=s
                    rows[c+2]=["raw","bc","hq"].find(k)
                    rows[c+3]=j
                    rows[c+4]=i
                    rows[c+5]=next-start
                    rows[c+6]=RenderingServer.viewport_get_measured_render_time_gpu(vr)
                    rows[c+7]=RenderingServer.viewport_get_measured_render_time_cpu(vr)
                    rows[c+8]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
                    rows[c+9]=viewport_count(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
                    c+=fields.size()
                    start=next
        print("BLOCK ",block+1,"/12")
    var f=FileAccess.open(dest+"/paired.bin",FileAccess.WRITE)
    f.store_buffer(rows.to_byte_array())
    f.close()
    report["columns"]=fields
    report["n"]=requested
    for k in ["raw","bc","hq"]:
        switch_to(k)
        choose(4)
        await shot(dest+"/"+k+".png")
    result()

func controls():
    ui=CanvasLayer.new()
    fpsbox=Label.new()
    add_child(ui)
    var panel:=PanelContainer.new()
    panel.position=Vector2(12,12)
    var style:=StyleBoxFlat.new()
    style.bg_color=Color("122020dc")
    style.set_content_margin_all(12)
    panel.add_theme_stylebox_override("panel",style)
    ui.add_child(panel)
    fpsbox.add_theme_font_size_override("font_size",18)
    fpsbox.add_theme_color_override("font_color",Color("f7e4c1"))
    panel.add_child(fpsbox)
    get_viewport().size_changed.connect(refresh)
    refresh()

func refresh():
    fpsbox.text="СТАРЫЙ ДВОР    /    40 ЗДАНИЙ       ·       "+TITLES[profile]+"\nTab   материал      1–9   виды      Пробел   облёт      Мышь   камера      H   скрыть      Esc   выход"

func _process(dt):
    if mode=="view" and not paused:
        elapsed+=dt
        track(selected%3,fmod(elapsed/22.,1.0))

func _unhandled_input(e):
    if mode!="view":return
    if e is InputEventKey and e.pressed and not e.echo:
        if e.keycode==KEY_ESCAPE:get_tree().quit()
        if e.keycode==KEY_H:ui.visible=!ui.visible
        if e.keycode in [KEY_TAB,KEY_B]:switch_to({"raw":"bc","bc":"hq","hq":"raw"}[profile])
        if e.keycode==KEY_SPACE:
            if selected>2:selected=0
            paused=!paused
        if e.keycode>=KEY_1 and e.keycode<=KEY_9:
            paused=true
            elapsed=0
            choose(e.keycode-KEY_1)
    if e is InputEventMouseMotion:
        if e.button_mask & MOUSE_BUTTON_MASK_LEFT:
            paused=true
            yaw-=e.relative.x*.006
            tilt=clampf(tilt+e.relative.y*.005,.072,1.53)
            angle()
        if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
            paused=true
            var pan:Vector3=(-cam.global_basis.x*e.relative.x+cam.global_basis.y*e.relative.y)*(span if ortho else dist*.68)/get_viewport().size.y
            look_at_pt+=pan
            angle()
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        paused=true
        var k:=.87 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.15
        if ortho:span=clampf(span*k,4,190)
        else:dist=clampf(dist*k,2.6,119)
        angle()
