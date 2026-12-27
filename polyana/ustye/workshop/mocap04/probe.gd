extends SceneTree
# Dump ACTUAL skeleton poses, binds and imported vertex buffers, including between keys.
var out: String
var cfg: Dictionary

func _initialize():
    run.call_deferred()

func pack_transform(a: PackedFloat32Array, t: Transform3D):
    for v in [t.basis.x,t.basis.y,t.basis.z,t.origin]:
        a.append(v.x)
        a.append(v.y)
        a.append(v.z)

func check(id: String, meta: Dictionary):
    var actor: Node3D=load("res://"+id+".glb").instantiate()
    var parent=Node3D.new()
    root.add_child(parent)
    parent.add_child(actor)
    parent.scale=Vector3.ONE*float(meta.scale)
    var sk: Skeleton3D=actor.find_children("*","Skeleton3D",true,false)[0]
    var pl: AnimationPlayer=actor.find_children("*","AnimationPlayer",true,false)[0]
    pl.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    var names=cfg.names
    var ids=[]
    assert(sk.get_bone_count()==names.size())
    for bone in names:
        var j=sk.find_bone(bone)
        assert(j>=0)
        ids.append(j)
    for i in ids.size():
        var p=sk.get_bone_parent(ids[i])
        assert((ids.find(p) if p!=-1 else -1)==int(cfg.parent[i]))
    var geo=PackedFloat32Array()
    var inv=PackedFloat32Array()
    var triangles=0
    var meshes=actor.find_children("*","MeshInstance3D",true,false)
    assert(meshes.size()==1)
    var mesh: MeshInstance3D=meshes[0]
    assert(mesh.skin and mesh.get_node_or_null(mesh.skeleton)==sk)
    var skin=mesh.skin
    assert(skin.get_bind_count()==names.size())
    var owners=[]
    for i in skin.get_bind_count():
        var bone=skin.get_bind_bone(i)
        if skin.get_bind_name(i)!=&"":
            bone=sk.find_bone(skin.get_bind_name(i))
        assert(ids.has(bone))
        owners.append(ids.find(bone))
    for i in names.size():
        assert(owners.has(i))
        pack_transform(inv,skin.get_bind_pose(owners.find(i)))
    for k in mesh.mesh.get_surface_count():
        var ar=mesh.mesh.surface_get_arrays(k)
        var verts: PackedVector3Array=ar[Mesh.ARRAY_VERTEX]
        var indices=ar[Mesh.ARRAY_INDEX]
        triangles+=int((indices.size() if indices!=null else verts.size())/3.)
        var w: PackedFloat32Array=ar[Mesh.ARRAY_WEIGHTS]
        var joints: PackedInt32Array=ar[Mesh.ARRAY_BONES]
        var width=int(w.size()/float(verts.size()))
        for i in verts.size():
            var link=-1
            for j in range(i*width,(i+1)*width):
                if w[j]>.0000001:
                    assert(link==-1 and absf(w[j]-1.)<.000001)
                    link=owners[joints[j]]
            assert(link>0)
            var v=verts[i]
            geo.append_array(PackedFloat32Array([v.x,v.y,v.z,link]))
    var file=FileAccess.open(out.path_join(id+".bin"),FileAccess.WRITE)
    file.store_buffer(inv.to_byte_array())
    file.store_buffer(geo.to_byte_array())
    var result={"triangles":triangles,"vertices":int(geo.size()/4.),"clips":{}}
    var keys=pl.get_animation_list()
    assert(keys.size()==meta.clips.size())
    for clip in keys:
        assert(meta.clips.has(clip))
        var anim=pl.get_animation(clip)
        var count=roundi(anim.length*30.)
        var route=meta.clips[clip]
        assert(int(route.keys)==count+1)
        var tracks={}
        for i in anim.get_track_count():
            var name_k=String(anim.track_get_path(i))+":"+str(anim.track_get_type(i))
            var times=[]
            for j in anim.track_get_key_count(i):
                times.append(anim.track_get_key_time(i,j))
            tracks[name_k]=times
        var arr=PackedFloat32Array()
        pl.play(clip,0.)
        for k in count*4+1:
            var u=k/float(count*4)
            var f=1.5*u-.5*u*u*u if route.curve=="cubic" else u
            actor.position=Vector3(route.dx*f,0.,0.)
            pl.seek(anim.length*u,true)
            pl.advance(0.)
            pack_transform(arr,sk.global_transform)
            for i in ids:
                pack_transform(arr,sk.get_bone_global_pose(i))
        file.store_buffer(arr.to_byte_array())
        result.clips[clip]={"n":count*4+1,"duration":anim.length,"tracks":tracks}
    file.close()
    parent.free()
    return result

func run():
    out=OS.get_cmdline_user_args()[0]
    cfg=JSON.parse_string(FileAccess.get_file_as_string("res://plan.json"))
    var data={}
    for id in cfg.models:
        data[id]=check(id,cfg.models[id])
        print("IMPORT ",id," ",data[id].triangles," ",data[id].clips.keys())
    var file=FileAccess.open(out.path_join("measured.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(data,"",false,true))
    file.close()
    print("MOCAP04 OK ",data.size())
    quit()
