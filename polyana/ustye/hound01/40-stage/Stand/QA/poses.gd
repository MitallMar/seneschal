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

func test():
    var args=OS.get_cmdline_user_args()
    beast=Actor.new()
    root.add_child(beast)
    beast.setup(args[1],"",Actor.data(args[2] if args.size()>2 else "motion"))
    var precision=4 if args.size()<4 else int(args[3])
    stream=FileAccess.open(args[0]+"/binds.bin",FileAccess.WRITE)
    parts()
    var count=0
    data.hz=precision*beast.book.fps
    for key in beast.clips:
        var d=beast.clips[key]
        var steps=roundi(d.duration*data.hz)
        data.clips[key]=[count,steps+1]
        for i in steps+1:
            beast.pose(key,i/float(data.hz))
            sample_pose()
            count+=1
        if key in ["walk","run","trot"]:compare(key,key)
    for first in beast.clips:
        if not beast.clips[first].has("states"):continue
        for second in beast.clips:
            if first==second and first in ["walk","run","trot"]:continue
            if beast.clips[first].states[1]==beast.clips[second].states[0]:compare(first,second)
    data.samples=count
    data.anchors=stream.get_position()
    stream.store_buffer(anchors.to_byte_array())
    stream.close()
    var fp=FileAccess.open(args[0]+"/binds.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify(data,"\t",true,true))
    fp.close()
    print("RESULT PASS samples=",count," at ",data.hz," Hz, skins ",data.skins)
    beast.free()
    quit()

func compare(a,b):
    var end=beast.pose(a,beast.clips[a].duration)
    var sk=beast.skeleton
    var tail=[]
    for i in sk.get_bone_count():
        tail.append(sk.global_transform*sk.get_bone_global_pose(i))
    beast.pose(b,0.,end)
    var max_gap=0.
    var max_angle=0.
    var bone=""
    for i in tail.size():
        var head=sk.global_transform*sk.get_bone_global_pose(i)
        var gap=head.origin.distance_to(tail[i].origin)
        if gap>max_gap:
            bone=sk.get_bone_name(i)
            max_gap=gap
        var diff=tail[i].basis.orthonormalized().get_rotation_quaternion().angle_to(head.basis.orthonormalized().get_rotation_quaternion())
        max_angle=maxf(max_angle,rad_to_deg(diff))
    data.joins.append([a,b,max_gap*1000.,max_angle,bone])
    if max_gap>.001 or max_angle>.5: print("VERIFY ",a," -> ",b," gap %.3f mm rot %.2f° "%[max_gap*1000.,max_angle],bone)
