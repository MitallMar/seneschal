extends Node3D
## A single copy of the exact glTF rig. Each method replaces only the animation tracks.
var model:Node3D
var sk:Skeleton3D
var pl:AnimationPlayer
var skin:Skin
var ids:PackedInt32Array
var clip:String
var mode:String
var method:String
var src:Dictionary
var book:Dictionary
var index:Dictionary
var independent:bool
var extra:AnimationLibrary
var active:String
var reference_material:Material
var mesh:MeshInstance3D
var bind_names:Array=[]

static func read_json(path:String)->Dictionary:
    var parsed=JSON.parse_string(FileAccess.get_file_as_string(path))
    assert(parsed is Dictionary,"Missing or invalid data "+path)
    return parsed

func setup(library:Dictionary, motion:Dictionary):
    index=library
    book=motion
    model=load("res://Hound/Hound.glb").instantiate()
    add_child(model)
    sk=model.find_children("*","Skeleton3D",true,false)[0]
    pl=model.find_children("*","AnimationPlayer",true,false)[0]
    pl.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    pl.playback_default_blend_time=0.
    extra=AnimationLibrary.new()
    pl.add_animation_library("Solve",extra)
    mesh=model.find_children("*","MeshInstance3D",true,false)[0]
    mesh.extra_cull_margin=6.
    reference_material=mesh.get_active_material(0)
    skin=mesh.skin
    assert(skin.get_bind_count()==32 and sk.get_bone_count()==32)
    for i in 32:
        var bone=skin.get_bind_bone(i)
        if bone<0:bone=sk.find_bone(skin.get_bind_name(i))
        assert(bone>=0)
        ids.append(bone)
        bind_names.append(str(sk.get_bone_name(bone)))
    return self

func load_track(name_k:String, case_k:String, method_k:String):
    if [clip,mode,method]==[name_k,case_k,method_k]:
        return
    clip=name_k
    mode=case_k
    method=method_k
    src=book.clips[clip]
    var meta=index.cases[mode][clip]
    independent=meta.world and method!="ref"
    pl.stop()
    if extra.has_animation("candidate"):
        extra.remove_animation("candidate")
    active=clip
    if method!="ref":
        var stream=FileAccess.open("res://data/"+mode+"/"+clip+".bin",FileAccess.READ)
        assert(stream)
        var count=int(meta.keys)
        var size_bytes=count*32*7*4
        assert(stream.get_length()==size_bytes*index.methods.size())
        stream.seek(int(meta.offset[method]))
        var values=stream.get_buffer(size_bytes).to_float32_array()
        stream.close()
        var take:Animation=pl.get_animation(clip).duplicate(true)
        assert(take.get_track_count()==96 and values.size()==count*32*7)
        for t in take.get_track_count():
            var id=index.bones.find(str(take.track_get_path(t).get_subname(0)))
            var kind=take.track_get_type(t)
            assert(id>=0 and take.track_get_key_count(t)==count)
            for k in count:
                var a=(k*32+id)*7
                match kind:
                    Animation.TYPE_POSITION_3D:
                        take.track_set_key_value(t,k,Vector3(values[a],values[a+1],values[a+2]))
                    Animation.TYPE_ROTATION_3D:
                        take.track_set_key_value(t,k,Quaternion(values[a+3],values[a+4],values[a+5],values[a+6]).normalized())
                    Animation.TYPE_SCALE_3D:
                        take.track_set_key_value(t,k,Vector3.ONE)
            assert(abs(take.track_get_key_time(t,count-1)*60.-float(count-1))<.00005)
        extra.add_animation("candidate",take)
        active="Solve/candidate"
    pl.play(active,0.)
    seek(0.)

func path_at(frame:float)->Transform3D:
    var keys=src.root
    var i=clampi(floori(frame),0,keys.size()-2)
    var a=keys[i]
    var b=keys[i+1]
    var f=clampf(frame-float(i),0.,1.)
    return Transform3D(Basis(Vector3.UP,lerpf(a[3],b[3],f)), Vector3(lerpf(a[1],b[1],f),0.,lerpf(a[2],b[2],f)))

func seek(frame:float):
    var parent=path_at(frame)
    transform=Transform3D.IDENTITY if independent else parent
    pl.seek(clampf(frame/60.,0.,src.duration),true)
    return parent

func bind_pose(i:int)->Transform3D:
    return sk.global_transform*sk.get_bone_global_pose(ids[i])*skin.get_bind_pose(i)
