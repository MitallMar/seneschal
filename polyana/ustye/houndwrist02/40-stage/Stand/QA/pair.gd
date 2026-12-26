extends SceneTree
## Capture the actual imported bind arrays and transforms. The numerical pass
## works on those, independently of the Blender sources and controller tracks.
const Actor=preload("res://hound.gd")
var stream:FileAccess
var skins=[]
var ids=[]
var data={"parts":[],"clips":{},"anchors":[],"joins":[]}
var beast
var anchors=PackedFloat32Array()

func _initialize():
    call_deferred("test")

func append_vec(f:PackedFloat32Array,v:Vector3):
    f.append(v.x)
    f.append(v.y)
    f.append(v.z)

func push(f:PackedFloat32Array,mat:Transform3D):
    append_vec(f,mat.basis.x)
    append_vec(f,mat.basis.y)
    append_vec(f,mat.basis.z)
    append_vec(f,mat.origin)

func parts():
    for m in beast.meshes:
        if m.skin==null:continue
        var skin:Skin=m.skin
        var refs=[]
        for i in skin.get_bind_count():
            var id=skin.get_bind_bone(i)
            if id<0:id=beast.skeleton.find_bone(skin.get_bind_name(i))
            assert(id>=0)
            refs.append(id)
        var k=skins.find(skin)
        if k<0:
            k=skins.size()
            skins.append(skin)
            ids.append(refs)
        for i in m.mesh.get_surface_count():
            var a=m.mesh.surface_get_arrays(i)
            var n=a[Mesh.ARRAY_VERTEX].size()
            var b=a[Mesh.ARRAY_BONES]
            var w=a[Mesh.ARRAY_WEIGHTS]
            var part={"skin":k,"vertices":n,"weights":int(b.size()/float(n)),"offset":stream.get_position(),"name":m.name}
            stream.store_buffer(a[Mesh.ARRAY_VERTEX].to_byte_array())
            stream.store_buffer(b.to_byte_array())
            stream.store_buffer(w.to_byte_array())
            data.parts.append(part)
    data.skins=[]
    for s in skins:data.skins.append(s.get_bind_count())
    data.first=stream.get_position()

func sample_pose():
    var sk=beast.skeleton
    var buf=PackedFloat32Array()
    for k in skins.size():
        var skin=skins[k]
        for j in skin.get_bind_count():
            push(buf,sk.global_transform*sk.get_bone_global_pose(ids[k][j])*skin.get_bind_pose(j))
    stream.store_buffer(buf.to_byte_array())
    for p in 4:append_vec(anchors,beast.paw(p))
    append_vec(anchors,beast.fang())
    append_vec(anchors,beast.fang(true))
    append_vec(anchors,beast.marker("Head",Vector3(0.,.748,-1.09)))

const CLIP="leapLeft180"
func audit(control,trial):
    var differences={}
    var tracks=0
    var keys=0
    assert(control.player.get_animation_list()==trial.player.get_animation_list())
    assert(control.triangles==26792 and control.triangles==trial.triangles)
    for k in control.clips:
        var a=control.player.get_animation(k)
        var b=trial.player.get_animation(k)
        assert(a.length==b.length and a.get_track_count()==96 and b.get_track_count()==96)
        for i in a.get_track_count():
            assert(a.track_get_path(i)==b.track_get_path(i) and a.track_get_type(i)==b.track_get_type(i))
            var name_bone=String(a.track_get_path(i)).get_slice(":",1)
            var n=a.track_get_key_count(i)
            assert(n==b.track_get_key_count(i) and n==control.clips[k].root.size())
            tracks+=1
            for j in n:
                keys+=1
                assert(a.track_get_key_time(i,j)==b.track_get_key_time(i,j))
                assert(absf(a.track_get_key_time(i,j)-j/60.)<.000003)
                if a.track_get_key_value(i,j)!=b.track_get_key_value(i,j):
                    assert(k==CLIP and a.track_get_type(i)==Animation.TYPE_ROTATION_3D)
                    assert(name_bone in ["ArmL","ArmR","RadiusL","RadiusR","CarpusL","CarpusR","PawFL","PawFR"])
                    if not differences.has(name_bone):differences[name_bone]=[]
                    differences[name_bone].append(j)
    assert(differences.size()==8 and control.clips.size()==33)
    print("QA imported ",tracks," tracks ",keys," keys with edits in ",differences.size()," tracks")
    return {"tracks":tracks,"keys":keys,"differences":differences}

func test():
    var args=OS.get_cmdline_user_args()
    var control=Actor.new()
    var trial=Actor.new()
    var book=Actor.data()
    root.add_child(control)
    root.add_child(trial)
    control.setup("Original","",book)
    trial.setup(args[1] if args.size()>1 else "Hound","",book)
    var checks=audit(control,trial)
    var f=FileAccess.open(args[0]+"/audit.json",FileAccess.WRITE)
    f.store_string(JSON.stringify(checks,"  "))
    f.close()
    for model in [control,trial]:
        beast=model
        var dir=args[0]+"/"+beast.level
        DirAccess.make_dir_absolute(dir)
        skins=[];ids=[];anchors=PackedFloat32Array()
        data={"parts":[],"clips":{},"anchors":[],"joins":[]}
        stream=FileAccess.open(dir+"/binds.bin",FileAccess.WRITE)
        parts()
        data.hz=240
        data.samples=181
        data.clips[CLIP]=[0,181]
        for k in 181:
            beast.pose(CLIP,k/240.)
            sample_pose()
        data.anchors=stream.get_position()
        stream.store_buffer(anchors.to_byte_array())
        stream.close()
        var fp=FileAccess.open(dir+"/binds.json",FileAccess.WRITE)
        fp.store_string(JSON.stringify(data,"  ",true,true))
        fp.close()
        var face_file=FileAccess.open(dir+"/indices.bin",FileAccess.WRITE)
        var mesh=beast.meshes[0].mesh
        assert(beast.meshes.size()==1 and mesh.get_surface_count()==1)
        face_file.store_buffer(mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].to_byte_array())
        face_file.close()
    control.free()
    trial.free()
    print("RESULT PASS 2 models x 181 poses")
    quit()
