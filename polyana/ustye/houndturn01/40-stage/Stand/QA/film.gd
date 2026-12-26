extends SceneTree
var app
var buffer
var folder
var errors=[]
var frames=0
var details=[]
var request
var cinema=false
var output=Vector2i(3840,2160)
var checks=0
var max_delta=0.
const TURNS=[
    ["compare180",2,1,false,0,1.,.48,.61,"Один старт     /     влево"],
    ["step",0,1,false,0,1.,.37,.54,"Доворот на лапах"],
    ["stepSlow",0,1,false,1,.28,.22,.33,"Смена опоры     /     сверху"],
    ["compare90",1,1,false,0,1.,.43,.57,"Один старт     /     влево"],
    ["fly90",1,-1,true,2,.26,.33,.43,"Толчок и посадка     /     вправо"],
    ["compare180R",2,-1,false,1,1.,.32,.42,"Один старт     /     вправо"],
    ["fly180",2,1,true,0,.24,.31,.50,"Ведущая лапа     /     влево"],
    ["compare360",3,1,false,0,1.,.4,.53,"Полный оборот     /     влево"],
    ["fly360",3,-1,true,1,.32,.28,.45,"Полный оборот     /     вправо"],
    ["side360",3,1,true,2,.36,.25,.49,"Полёт     /     влево"],
    ["end180",2,1,false,0,1.,.25,.47,"Разворот к цели     /     влево"]]
const COMBO=[
    ["real",4,1,true,0,1.,.45,.65,"В реальном времени"],
    ["top",4,1,true,1,.68,.23,.49,"Вид сверху"],
    ["close",4,1,true,2,.45,.2,.39,"Повтор крупно"],
    ["road",4,1,true,0,1.,.34,.66,"На тропе"]]
func _initialize():call_deferred("test")
func key(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    buffer.push_input(e,true)
    e=e.duplicate();e.pressed=false;buffer.push_input(e,true)
func verify(id):
    for i in 2:
        if not app.views[i].visible:continue
        var unit=app.actors[i];var lens=app.cameras[i].cam
        var t=minf(app.routes[i].length,app.timer)
        if app.mode!=4:
            var yaw=app.H.path_sample(unit.clips[unit.phase].root,unit.local_sec).z
            if app.mode==3 and i==0 and t>=app.routes[0].start[1][1]:yaw+=app.direction*PI
            var predicted=Basis(Vector3.UP,yaw)
            var err=(unit.basis.z-predicted.z).length()
            max_delta=maxf(max_delta,err)
            if err>.0001:errors.append("rotation "+id)
        elif absf(t-app.data.contact)<.00001:
            var center=app.target.ball.position
            var q=app.data.point
            if absf(center.distance_to(Vector3(q[0],q[1],q[2]))-app.data.radius)>.0001:errors.append("target")
        checks+=1
func shot(seq):
    var id=seq[0]
    app.direction=seq[2]
    app.solo=seq[3]
    app.view=seq[4]
    app.speed=seq[5]
    app.caption=seq[8]
    app.hot=id in ["side360","road"]
    app.labels=not app.solo or id=="fly360"
    app.select(seq[1])
    var room=app.mode==4
    if room:
        app.help.text="Одна мишень      /      Промах     →     прыжок на 180°     →     повторная атака"
    elif app.mode==0:
        app.help.text="Две диагональные опоры     /     без фазы полёта"
    elif app.solo:
        app.help.text="Прыжок     /     высота и поворот заданы движением, камера не вращается"
    else:
        app.help.text="Одинаковый темп     /     после завершения движения конечная поза удерживается"
    var n=roundi((seq[6]+app.total/app.speed+seq[7])*60.)
    details.append([id,frames,n,seq[8],app.speed])
    var margin=99999.
    var selected=[0,roundi(seq[6]*60.),n-1]
    if room:
        for tm in [.78,1.52,2.117,2.56,3.26667,3.49]:selected.append(roundi((seq[6]+tm/app.speed)*60.))
    else:
        for tm in [.24,.49,.78]:selected.append(roundi((seq[6]+tm*app.routes[1].length/app.speed)*60.))
    for j in n:
        if not cinema and not j in selected:continue
        app.apply((j/60.-seq[6])*app.speed)
        if id=="road":app.cameras[1].set_cove(false)
        verify(id)
        for k in 2:
            if not app.views[k].visible:continue
            var actor=app.actors[k];var cam=app.cameras[k].cam
            var bounds=cam.get_viewport().size
            for b in actor.skeleton.get_bone_count():
                var q=cam.unproject_position(actor.skeleton.global_transform*actor.skeleton.get_bone_global_pose(b).origin)
                margin=minf(margin,minf(minf(q.x,bounds.x-q.x),minf(q.y,bounds.y-q.y)))
            if room and id!="close":
                var z=cam.unproject_position(app.target.ball.position)
                var ext=bounds.y*app.target.radius/cam.size
                margin=minf(margin,minf(minf(z.x,bounds.x-z.x),minf(z.y,bounds.y-z.y))-ext)
        if j==0:
            for n0 in 6:await process_frame
        await process_frame
        await RenderingServer.frame_post_draw
        var img=buffer.get_texture().get_image()
        if img.get_size()!=output:errors.append("resolution")
        if cinema:
            if img.save_jpg(folder+"/frames/%05d.jpg"%frames,.97)!=OK:errors.append("save")
            if j in [selected[3],selected[4],selected[5]] or (room and j in [selected[6],selected[7],selected[8]]):
                if img.save_png(folder+"/%s-%03d.png"%[id,j])!=OK:errors.append("poster")
        else:
            img.resize(1280,720,Image.INTERPOLATE_LANCZOS)
            if img.save_png(folder+"/%s-%03d.png"%[id,j])!=OK:errors.append("probe")
        frames+=1
    print("QA ",id," frames ",frames," margin ",roundi(margin))
    if margin<0:errors.append("framing "+id)
func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0];request=args[1]
    cinema=request not in ["proof","ballproof"]
    buffer=SubViewport.new()
    buffer.size=output;buffer.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(buffer)
    app=load("res://lab.tscn").instantiate()
    app.supersample=2
    buffer.add_child(app)
    buffer.canvas_transform=Transform2D.IDENTITY.scaled(Vector2(2,2))
    app.ui.scale=Vector2(2,2)
    var mirror=TextureRect.new()
    mirror.texture=buffer.get_texture()
    mirror.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    mirror.size=Vector2(1920,1080)
    root.add_child(mirror)
    app.paused=true
    for i in 7:await process_frame
    key(KEY_3);key(KEY_SPACE)
    app.apply(.3833333)
    var held=app.actors[1].paw(0)
    for i in 6:await process_frame
    if held!=app.actors[1].paw(0):errors.append("pause")
    key(KEY_RIGHT)
    if absf(app.timer-.4)>.0001:errors.append("step")
    key(KEY_LEFT);key(KEY_R)
    if app.actors[1].phase!="leapRight180":errors.append("mirror")
    key(KEY_TAB)
    if app.views[0].visible or absf(app.total-.75)>.0001:errors.append("solo")
    key(KEY_5);key(KEY_SPACE)
    app.apply(app.data.contact)
    verify("impact")
    key(KEY_R)
    app.control=false
    if cinema:DirAccess.make_dir_absolute(folder+"/frames")
    if request not in ["combo","ballproof"]:
        for scene in TURNS:await shot(scene)
    if request!="turns":
        for scene in COMBO:await shot(scene)
    var fp=FileAccess.open(folder+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"proof":not cinema,"frames":frames,"shots":details,"errors":errors,"samples":checks,"max_yaw_error":max_delta},"  "))
    fp.close()
    mirror.free();buffer.free()
    print("RESULT ","PASS" if not errors else "FAIL"," viewport ",errors.slice(0,6))
    quit(0 if not errors else 1)
