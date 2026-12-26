extends SceneTree
## No screenshots, streaming logs, saved images or video during warm-up or sampling.
## Wall time is start-to-start. Godot timestamps can return several frames late.
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
const Pack=preload("res://pack.gd")
const VIEW=RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE
const SHADOW=RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW
var view:RID
var field
var source
var folder
var trials=3
var steps=330
var pre=125
var okay=true
var manifest=[]

func _initialize():
    call_deferred("test")

func count(kind,attr):
    return RenderingServer.viewport_get_render_info(view,kind,attr)

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    view=root.get_viewport_rid()
    field=Location.new()
    root.add_child(field)
    field.build()
    field.set_cove(false)
    field.set_light(false)
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    Engine.max_fps=0
    RenderingServer.viewport_set_measure_render_time(view,true)
    var driver=RenderingServer.get_rendering_device()
    if not driver or root.size!=Vector2i(1920,1080):
        push_error("Use Forward+ and 1920x1080")
        quit(2)
        return
    var brief={"adapter":driver.get_device_name(),"cpu":OS.get_processor_name(),"version":Engine.get_version_info().string,"mode":RenderingServer.get_current_rendering_method(),"size":[root.size.x,root.size.y],"msaa":root.msaa_3d,"vsync":DisplayServer.window_get_vsync_mode()}
    steps=int(args[1])
    pre=int(args[2])
    trials=int(args[3])
    source=Actor.data()
    for i in 45:await process_frame
    var plan=args.slice(4)
    for k in plan.size():
        var code=plan[k]
        var spec=code.split("-")
        var count_dogs=int(spec[0])
        var quality=spec[1].left(1)
        var resolution=spec[1].substr(1,1)+"k"
        var span=int(spec[2])
        var flags=spec[3]
        var team=Pack.new()
        field.add_child(team)
        team.make(count_dogs,quality,resolution,source,flags.contains("m"),not flags.contains("c"))
        field.key.shadow_enabled=not flags.contains("n")
        if flags.contains("f"):team.freeze("alert")
        field.look(Vector3(0.,.49,0.),span,222.)
        var info={"case":code,"triangles":team.saved_triangles,"materials":team.paints.size(),"units":count_dogs,"cycles":trials,"frames":steps,"warm":pre}
        if count_dogs>0:
            var sample=team.animals[0]
            info.atlas=sample.atlas
            info.tex_width=sample.palette.albedo_texture.get_width()
            info.surfaces=sample.meshes[0].mesh.get_surface_count()
            okay=okay and info.tex_width==int(resolution.left(1))*1024 and info.surfaces==1
        for j in 17:await process_frame
        var arr=PackedFloat64Array()
        var idx=0
        var fields=["trial","frame","wall_ms","animate_ms","viewport_cpu_ms","viewport_gpu_ms","calls","primitives","shadow_calls","shadow_primitives","objects","video_mib","texture_mib","buffer_mib","static_mib"]
        arr.resize(fields.size()*trials*steps)
        var positive=0
        var max_cpu=0.
        for rep in trials:
            var then=Time.get_ticks_usec()
            for step in range(-pre,steps):
                var now=Time.get_ticks_usec()
                var t=step/60.
                if flags.contains("r"):
                    field.azimuth=222.+360.*float(step)/steps
                    field.camera()
                if not flags.contains("f"):
                    if flags.contains("b"): team.trot(t,"run")
                    else:team.apply(t)
                var submitted=Time.get_ticks_usec()
                if step>=0:
                    var gpu_ms=RenderingServer.viewport_get_measured_render_time_gpu(view)
                    var cpu_ms=RenderingServer.viewport_get_measured_render_time_cpu(view)
                    if gpu_ms>0. and cpu_ms>0.:positive+=1
                    max_cpu=maxf(max_cpu,cpu_ms)
                    arr[idx]=rep+1
                    arr[idx+1]=step
                    arr[idx+2]=(now-then)*.001
                    arr[idx+3]=(submitted-now)*.001
                    arr[idx+4]=cpu_ms
                    arr[idx+5]=gpu_ms
                    arr[idx+6]=count(VIEW,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
                    arr[idx+7]=count(VIEW,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
                    arr[idx+8]=count(SHADOW,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
                    arr[idx+9]=count(SHADOW,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
                    arr[idx+10]=count(VIEW,RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME)
                    arr[idx+11]=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)/1048576.
                    arr[idx+12]=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)/1048576.
                    arr[idx+13]=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED)/1048576.
                    arr[idx+14]=OS.get_static_memory_usage()/1048576.
                    idx+=fields.size()
                then=now
                await process_frame
        okay=okay and positive>=int(trials*steps*.99)
        info.positive=positive
        info.fields=fields
        info.file="%02d_%s.bin"%[k,code]
        var fp=FileAccess.open(folder+"/"+info.file,FileAccess.WRITE)
        fp.store_buffer(arr.to_byte_array())
        fp.close()
        manifest.append(info)
        print("GPU ",code," valid=",positive," CPUpeak=%.2f"%max_cpu," vis=",arr[6],"/",arr[7]," shadow=",arr[8],"/",arr[9]," MiB=",arr[12])
        team.free()
        for j in 15:await process_frame
    var report=FileAccess.open(folder+"/bench.json",FileAccess.WRITE)
    report.store_string(JSON.stringify({"system":brief,"cases":manifest},"\t"))
    report.close()
    RenderingServer.viewport_set_measure_render_time(view,false)
    field.free()
    print("RESULT ","PASS" if okay else "FAIL"," cost cases=",manifest.size()," frames=",steps*trials*manifest.size())
    quit(0 if okay else 1)
