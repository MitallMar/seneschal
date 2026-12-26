extends SceneTree
var camera
var app
var groups=[]
var out
var errors=[]
var frames=0
var peak=0.
func _initialize():call_deferred("test")
func shot(label,id,sec,view,pick=-1,spin=223.,height=26.):
    if OS.get_cmdline_user_args().size()>2 and label!=OS.get_cmdline_user_args()[2]:return
    app.scale_id=view
    app.select_mode(id)
    app.apply(sec)
    app.arena.set_light(view==2)
    if pick>=0:
        var actor=groups[1][pick]
        var focus=actor.position+Vector3(0.,[.56,.80,.515][pick],0.)
        if label=="Ffront":focus.y+=.12
        app.arena.look(focus,2.61 if label=="Ffront" else [2.06,3.04,2.38][pick],spin,height)
        app.arena.set_cove(true)
    if label=="pack":app.arena.set_cove(true)
    for i in 3:
        var a=groups[0][i];var b=groups[1][i]
        a.pose(b.phase,b.local_sec,b.origin)
        if not a.transform.is_equal_approx(b.transform):errors.append("route")
        for j in 4:peak=maxf(peak,a.paw(j).distance_to(b.paw(j)))
        peak=maxf(peak,a.fang().distance_to(b.fang()))
    for v in 2:
        for i in 3:
            groups[v][i].visible=pick<0 or pick==i
            groups[1-v][i].visible=false
        for k in 5:await process_frame
        await RenderingServer.frame_post_draw
        var im=camera.get_texture().get_image()
        if im.get_size()!=Vector2i(2560,1440) or im.save_png(out+"/"+label+str(v)+".png")!=OK:errors.append(label)
        frames+=1
    print("QA pair ",label)
func test():
    out=OS.get_cmdline_user_args()[0]
    camera=SubViewport.new()
    camera.size=Vector2i(2560,1440)
    camera.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(camera)
    app=load("res://lab.tscn").instantiate()
    camera.add_child(app)
    app.control=false;app.paused=true;app.ui.visible=false
    groups=[[app.animal("PM","parent"),app.animal("PT","motion"),app.animal("PF","flanker")],[app.source,app.dog,app.flanker]]
    await shot("portrait",7,.52,0)
    await shot("pack",0,1.21,0)
    await shot("trail",10,2.85,0)
    await shot("field16",1,5.97,1)
    await shot("field32",1,5.97,2)
    for i in 3:
        var key=["M","T","F"][i]
        await shot(key+"front",7,0.,0,i,225.,32.)
        await shot(key+"side",9,2.27,0,i,265.,16.)
        await shot(key+"back",7,.53,0,i,313.,39.)
    if peak>.00001:errors.append("alignment")
    camera.free()
    print("RESULT ","PASS" if not errors else "FAIL"," / ",frames," images / ",peak," m / ",errors)
    quit(0 if not errors else 1)
