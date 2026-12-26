extends Node3D
## Deterministic playback. Guide translations are in Godot metres per cycle.
var model:Node3D
var bones:Skeleton3D
var player:AnimationPlayer
var variant:String
var key:String
var motion:String
var action:String
var origin:=Vector3.ZERO
var step:=Vector3.ZERO
var action_step:=Vector3.ZERO
var brake:=""
var brake_length:=0.
var braking:=Vector3.ZERO
var last_time:=0.0
var skin_triangles:=0
var binding_count:=0
var info:Dictionary
var cycle_length:float
var action_length:float

func start(code:String,filename:String,config:Dictionary)->bool:
    key=code
    variant=filename
    info=config
    motion=config.move
    action=config.act
    step=Vector3(config.sx,0.,config.sz)
    action_step=Vector3(0.,0.,config.get("action_z",0.))
    var resource=load(filename)
    if not resource is PackedScene:return false
    model=resource.instantiate()
    add_child(model)
    var rigs=model.find_children("*","Skeleton3D",true,false)
    var tracks=model.find_children("*","AnimationPlayer",true,false)
    if rigs.size()!=1 or tracks.size()!=1:return false
    bones=rigs[0]
    player=tracks[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    var names=player.get_animation_list()
    if not motion in names or not action in names:
        push_error("Clips expected "+motion+" and "+action+", found "+str(names))
        return false
    if config.has("brake") and config.brake in names:
        brake=config.brake
        brake_length=player.get_animation(brake).length
        braking=Vector3(config.get("stop_x",0.),0.,config.get("stop_z",0.))
    cycle_length=player.get_animation(motion).length
    action_length=player.get_animation(action).length
    for m in model.find_children("*","MeshInstance3D",true,false):
        if not m.skin: continue
        if m.get_node_or_null(m.skeleton)!=bones:return false
        binding_count+=m.skin.get_bind_count()
        for i in m.skin.get_bind_count():
            var bone_name=m.skin.get_bind_name(i)
            if bone_name!="" and bones.find_bone(bone_name)<0:return false
        for j in m.mesh.get_surface_count():
            var a=m.mesh.surface_get_arrays(j)
            if a[Mesh.ARRAY_WEIGHTS]==null or a[Mesh.ARRAY_BONES]==null:return false
            skin_triangles+=int(a[Mesh.ARRAY_INDEX].size()/3.0) if a[Mesh.ARRAY_INDEX]!=null else int(a[Mesh.ARRAY_VERTEX].size()/3.0)
    print("CAL ",key," skeleton=",bones.get_bone_count()," binds=",binding_count," tris=",skin_triangles," clips=",names," times=",cycle_length," / ",action_length)
    return binding_count>0 and skin_triangles>0 and min(cycle_length,action_length)>0.

func sample(clip:String,t:float,offset:Vector3):
    position=origin+basis*offset
    if player.current_animation!=clip:player.play(clip,0.)
    player.seek(t,true)
    player.advance(0.)
    last_time=t

func move_at(elapsed:float):
    var frame=clampf(elapsed/cycle_length,0.,3.)
    var phase=fposmod(frame,1.)
    if frame>=3.:phase=1.
    sample(motion,phase*cycle_length,step*frame)

func brake_at(t:float):
    if brake_length<=0.:return
    var u=clampf(t/brake_length,0.,1.)
    var dist=(2.*u-u*u) if key=="F02" else 1.5*u-.5*u*u*u
    sample(brake,u*brake_length,step*3.+braking*dist)

func act_at(t:float,after_motion:=true):
    var f=clampf(t,0.,action_length)
    sample(action,f,(step*3.+braking if after_motion else Vector3.ZERO)+action_step*smoothstep(.4,1.2,f))

func tip(index:int,where:Vector3)->Vector3:
    return bones.global_transform*(bones.get_bone_global_pose(index)*where)

func traverse(t:float):
    if not player.has_animation("F02_Crawl") or t<=1.2:
        act_at(t)
    elif t<4.4:
        var count=(t-1.2)/.8
        var cycle=floorf(count+.0000001)
        var u=clampf(count-cycle,0.,1.)
        sample("F02_Crawl",.8*u,step*3.+braking+Vector3(0.,0.,.18+.21*(cycle+smoothstep(0.,1.,u))))
    else:
        sample(action,clampf(t-3.2,1.2,1.6),step*3.+braking+Vector3(0.,0.,1.02))

func play_take(seconds:float):
    if key=="K01":
        sample("K01_Ambush",clampf(seconds,0.,1.90),Vector3.ZERO)
        return
    if key.begins_with("M"):
        if seconds<=cycle_length:sample(motion,seconds,Vector3.ZERO)
        elif key!="M3" or seconds<=2.8:sample(action,clampf(seconds-cycle_length,0.,action_length),Vector3.ZERO)
        elif seconds<=4.4:
            var u=seconds-2.8
            var dist=(5.*u*u/3.) if u<=1.2 else 2.4+4.*(u-1.2)
            sample("M3_Ram",u,Vector3(0.,0.,dist))
        else:
            var u=minf(16./30.,seconds-4.4)
            sample("M3_Charge",u,Vector3(0.,0.,4.+4.*u))
        return
    if key=="F05":
        if seconds<=1.6:sample(motion,seconds,Vector3.ZERO)
        elif seconds<=4.:sample(action,seconds-1.6,Vector3.ZERO)
        else:sample("F05_Slap",clampf(seconds-4.,0.,1.6),Vector3.ZERO)
        return
    if key=="F04":
        if seconds<=1.6:sample(motion,seconds,Vector3.ZERO)
        elif seconds<=2.8:sample(action,seconds-1.6,Vector3.ZERO)
        else:
            var launch=clampf(seconds-2.8,0.,.8)
            var q=clampf((launch-.2)/.6,0.,1.)
            sample("F04_Launch",launch,Vector3(0.,-.36,1.45)*q*q)
        return
    var at=seconds-cycle_length*3.
    if at<0.:move_at(seconds)
    elif at<brake_length:brake_at(at)
    else:traverse(at-brake_length)

func duration()->float:
    if key=="F04":return 3.6
    if key=="K01":return 1.90
    if key=="M3":return 4.4+16./30.
    if key.begins_with("M"):return cycle_length+action_length
    if key=="F05":return 5.6
    return cycle_length*3.+brake_length+(4.8 if player.has_animation("F02_Crawl") else action_length)
