extends SceneTree
# Confirm talon positions against the imported geometry, including quantization.
func _initialize():
    run.call_deferred()

func run():
    var args=OS.get_cmdline_user_args()
    var stage=preload("res://fork.gd").new()
    root.add_child(stage)
    stage.build(false)
    stage.add_beast(args[1])
    var agent=stage.beasts.F04
    var g04=stage.roost
    var rig=agent.bones
    var tips=JSON.parse_string(FileAccess.get_file_as_string("res://animals/"+args[1]+".json"))
    var faces=PackedVector3Array()
    for part in g04.find_children("*","MeshInstance3D",true,false):
        var tr:Transform3D=g04.global_transform.affine_inverse()*part.global_transform
        for p in part.mesh.get_faces():
            faces.append(tr*p)
    var min_gap:=10.
    var max_gap:=-10.
    var max_slip:=0.
    var placed:={}
    var hits=0
    var pre:=[]
    var jump=0.
    for j in 217:
        var time=j/60.
        agent.play_take(time)
        var new_pose:=[]
        for i in rig.get_bone_count():
            var p=rig.global_transform*rig.get_bone_global_pose(i).origin
            if j>0:jump=maxf(jump,pre[i].distance_to(p))
            new_pose.append(p)
        pre=new_pose
        if j>180:continue
        for name in tips:
            var id=rig.find_bone(name)
            var q=tips[name].local
            var point:Vector3=g04.to_local(agent.tip(id,Vector3(q[0],q[1],q[2])))
            if not placed.has(name):placed[name]=point
            max_slip=maxf(max_slip,point.distance_to(placed[name]))
            var nearest:=1.
            for f in range(0,faces.size(),3):
                var p0=faces[f]
                if absf(p0.x-point.x)>3.:continue
                var at=Geometry3D.segment_intersects_triangle(point+Vector3.UP*.04,point-Vector3.UP*.055,p0,faces[f+1],faces[f+2])
                if at!=null:nearest=minf(nearest,point.y-at.y)
            if nearest<1:hits+=1
            min_gap=minf(min_gap,nearest)
            max_gap=maxf(max_gap,nearest)
    print("QA talons ",hits," gaps_mm ",min_gap*1000," ",max_gap*1000," displacement_mm ",max_slip*1000," max_tick ",jump)
    var fail=hits!=181*8 or min_gap<-.001 or max_gap>.0015 or max_slip>.001 or jump>.22
    if fail:push_error("Perch contact")
    quit(1 if fail else 0)
