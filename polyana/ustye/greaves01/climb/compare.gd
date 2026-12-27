extends "res://stage.gd"

# Render the same fixed world, same clock and same camera on both sides.
# This scene only changes the camera, reference marks and timing of playback.
var overlay
var track = []
var plans = []
var side = 0
var info
var proof = []
var ground = []

class Marks extends Node2D:
    var mode
    var curves
    var index
    var which
    var center
    var other
    func _draw():
        if mode == "pelvis":
            var tint = Color("ffc06e") if which == 0 else Color("81efde")
            var line = PackedVector2Array()
            for pt in curves[which]:
                line.append(pt)
            draw_polyline(line,Color(tint,.25),2,true)
            if index > 0:
                draw_polyline(line.slice(0,index+1),tint,3,true)
            draw_line(Vector2(30,center.y),Vector2(930,center.y),Color(tint,.55),1.5,true)
            draw_circle(center,12,Color("101c20"),true,-1,true)
            draw_circle(center,8,tint,true,-1,true)
        if mode == "wrist":
            draw_arc(center,24,0.,TAU,48,Color("0c1519b0"),7,true)
            draw_arc(center,24,0.,TAU,48,Color("ffe1a3"),3,true)

func box(pos,dims,tint):
    var m=MeshInstance3D.new()
    m.mesh=BoxMesh.new()
    m.mesh.size=dims
    var mat=StandardMaterial3D.new()
    mat.albedo_color=Color(tint)
    mat.roughness=.92
    m.material_override=mat
    root.add_child(m)
    m.position=pos
    ground.append(m)

func floor_scene():
    box(Vector3(0,-.8,-1),Vector3(120,1.6,120),"203137")
    box(Vector3(0,.5,2.1),Vector3(1.7,1.,2.68),"514941")
    box(Vector3(0,.99,.760),Vector3(1.702,.020,.006),"be945c")
    box(Vector3(.85,.99,2.1),Vector3(.003,.020,2.68),"be945c")
    for j in 9:
        box(Vector3(.851,.1+j*.1,.842),Vector3(.003,.004,.164 if j==4 else .084),"a49175")

func text_at(x,y,w,h,sz,tint):
    var l=Label.new()
    l.position=Vector2(x,y)
    l.size=Vector2(w,h)
    l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    l.add_theme_color_override("font_color",Color(tint))
    l.add_theme_font_size_override("font_size",sz)
    overlay.add_child(l)
    return l

func strip(x,y,w,h,color):
    var p=ColorRect.new()
    p.position=Vector2(x,y)
    p.size=Vector2(w,h)
    p.color=Color(color)
    overlay.add_child(p)

func at(frame):
    clock=frame/60.
    update_pose()

func joint(key):
    return skeleton.global_transform*skeleton.get_bone_global_pose(skeleton.find_bone(key)).origin

func xyz(v):
    return [v.x,v.y,v.z]

func camera(row):
    var center=Vector3(row.focus[0],row.focus[1],row.focus[2])
    var alpha=deg_to_rad(row.az)
    var beta=deg_to_rad(row.el)
    cam.size=row.size
    cam.position=center+Vector3(sin(alpha)*cos(beta),sin(beta),cos(alpha)*cos(beta))*6.
    cam.look_at(center)
    cam.force_update_transform()

func launch():
    var args=OS.get_cmdline_user_args()
    out=args[0]
    plans=JSON.parse_string(FileAccess.get_file_as_string(out.path_join("plan.json")))
    cast=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    setup()
    hud.visible=false
    floor_scene()
    person=0
    action=CLIPS.find("Climb")
    view=4
    low=false
    shoes=true
    worn=true
    overlay=CanvasLayer.new()
    root.add_child(overlay)
    var marks=Marks.new()
    overlay.add_child(marks)
    strip(0,0,960,78,"101d22")
    strip(0,1008,960,72,"101d22")
    strip(0,0,2,1080,"0e181c")
    strip(958,0,2,1080,"0e181c")
    var heading2=text_at(0,0,960,78,33,"f3c27b")
    var caption=text_at(0,1008,960,72,25,"e2ebe9")
    for col in 2:
        source=col==0
        load_actor()
        heading2.text="ИСХОДНОЕ ДВИЖЕНИЕ" if source else "С ОГРАНИЧЕНИЯМИ"
        heading2.add_theme_color_override("font_color",Color("f3c27b") if source else Color("81dfd2"))
        var tint=Color("f3c27b") if source else Color("81dfd2")
        var curves=[PackedVector2Array(),PackedVector2Array()]
        for row in plans:
            if row.mode=="pelvis":
                camera(row)
                for k in 2:
                    var p=row.hips[k]
                    curves[k].append(cam.unproject_position(Vector3(p[0],p[1],p[2])))
        marks.curves=curves
        var hip_index=0
        for row in plans:
            at(row.frame)
            camera(row)
            var hip=joint("Pelvis")
            var hand=joint("Hand.L")
            marks.mode=row.mode
            marks.which=col
            marks.index=hip_index
            marks.center=cam.unproject_position(hand if row.mode=="wrist" else hip)
            if row.mode=="pelvis":hip_index+=1
            marks.queue_redraw()
            for ob in ground:ob.visible=true
            var frame_name="%04.1f"%row.frame
            var field="Общий план" if row.mode=="full" else ("Таз" if row.mode=="pelvis" else "Левое запястье")
            var suffix=""
            if row.mode=="pelvis":
                suffix="   ·   высота %.1f см"%(hip.y*100.)
            if row.mode=="wrist":
                suffix="   ·   опора" if row.frame<=17 else "   ·   отрыв"
            caption.text=(field+"    /    кадр "+frame_name+suffix+"    /    ×1/"+str(int(row.slow))).replace(".",",")
            await process_frame
            await RenderingServer.frame_post_draw
            var img=root.get_texture().get_image()
            var file=out.path_join("%d_%04d.png"%[col,int(row.id)])
            if img.save_png(file)!=OK:
                push_error(file)
                quit(2)
                return
            proof.append({"side":col,"key":row.id,"frame":clock*60,"cam":str(cam.global_transform),"field":cam.size,"hip":xyz(hip),"wrist":xyz(hand)})
    var f=FileAccess.open(out.path_join("poses.json"),FileAccess.WRITE)
    f.store_string(JSON.stringify(proof))
    f.close()
    print("CLIMB_OK ",proof.size())
    quit()
