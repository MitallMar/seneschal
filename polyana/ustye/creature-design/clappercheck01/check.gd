extends SceneTree
# Diagnostic only. Two identical copies of the imported surface are assembled in
# memory. Swap two triangle indices and invert the normals on the five shells.
const Capture=preload("res://godot_capture.gd")
var output
var actor
var camera
var player
var part
var groups=[]
var mesh_a
var mesh_b
var summary={}
func _initialize():
    run.call_deferred()

func label_components(arr):
    var vs=arr[Mesh.ARRAY_VERTEX]
    var ids=arr[Mesh.ARRAY_INDEX]
    var graph={}
    for i in range(0,ids.size(),3):
        for j in 3:
            var a=vs[ids[i+j]]
            var b=vs[ids[i+((j+1)%3)]]
            if not graph.has(a):graph[a]=[]
            graph[a].append(b)
    var owner={}
    for v in graph:
        if owner.has(v):continue
        var n=groups.size()
        var todo=[v]
        var patches=[]
        owner[v]=n
        while not todo.is_empty():
            var a=todo.pop_back()
            for b in graph[a]:
                if owner.has(b):continue
                owner[b]=n
                todo.append(b)
        groups.append(patches)
    for i in range(0,ids.size(),3):
        groups[owner[vs[ids[i]]]].append(i)
    print("SHELLS ",groups.size())

func copy_mesh(arr,mat):
    var fresh=ArrayMesh.new()
    fresh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
    fresh.surface_set_material(0,mat)
    return fresh

func inspect():
    var m=part.mesh
    if m.get_surface_count()!=1:return false
    var arr=m.surface_get_arrays(0)
    var mat=m.surface_get_material(0)
    mesh_a=copy_mesh(arr,mat)
    label_components(arr)
    var vs=arr[Mesh.ARRAY_VERTEX]
    var ids=arr[Mesh.ARRAY_INDEX]
    var normals=arr[Mesh.ARRAY_NORMAL]
    var report=[]
    var flipped={}
    for group in groups:
        var vol=0.
        for i in group:
            var a=vs[ids[i]]
            var b=vs[ids[i+1]]
            var c=vs[ids[i+2]]
            # Godot surfaces use clockwise front faces.
            vol+=a.dot(c.cross(b))/6.
        if group.size()!=704:
            if vol<=0.:return false
            continue
        if vol>=0.:return false
        report.append(vol)
        for i in group:
            var a=ids[i]
            ids[i]=ids[i+1]
            ids[i+1]=a
            for j in 3:
                var index=ids[i+j]
                if not flipped.has(index):
                    flipped[index]=true
                    normals[index]=-normals[index]
    print("REVERSED ",report)
    if report.size()!=5 or groups.size()!=41 or ids.size()!=31620:return false
    arr[Mesh.ARRAY_INDEX]=ids
    arr[Mesh.ARRAY_NORMAL]=normals
    mesh_b=copy_mesh(arr,mat)
    summary={"groups":groups.size(),"volumes":report,"flipped_vertices":flipped.size(),"triangles":ids.size()/3,
        "cull":mat.cull_mode,"actions":player.get_animation_list(),"camera":49}
    return mat.cull_mode==BaseMaterial3D.CULL_BACK

func lamp(pos,energy,tint):
    var l=DirectionalLight3D.new()
    root.add_child(l)
    l.position=pos
    l.look_at(Vector3.ZERO,Vector3.UP)
    l.light_energy=energy
    l.light_color=tint

func take(mesh,key,t):
    part.mesh=mesh
    player.play("M6_Snap")
    player.seek(t/30.,true)
    player.advance(0)
    for j in 3:await RenderingServer.frame_post_draw
    var img=root.get_texture().get_image()
    var name="%s-%02d"%[key,t]
    var data=Capture.snapshot(camera,"M6 v01",name,t,t/30.,{"light":"studio","warmup":3,"post":"off","exposure":1,"lod":0,"clip":"M6_Snap","msaa":4},["M6_Surface"])
    if not Capture.save(output.path_join(name+".png"),img,data):
        push_error("failed capture")
        quit(3)
func run():
    output=OS.get_cmdline_user_args()[0]
    root.transparent_bg=true
    root.msaa_3d=Viewport.MSAA_4X
    camera=Camera3D.new()
    camera.name="Clapper"
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.size=2.41
    camera.near=.04
    camera.far=25.
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color(0,0,0,0)
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_energy=.39
    env.ambient_light_color=Color("#efebeb")
    camera.environment=env
    root.add_child(camera)
    camera.current=true
    var center=Vector3(0,.61,0)
    camera.position=center+6.*Vector3(0,sin(deg_to_rad(49.)),cos(deg_to_rad(49.)))
    camera.look_at(center,Vector3.UP)
    lamp(Vector3(-2,4,2.4),1.32,Color("#ffe6d2"))
    lamp(Vector3(2.8,1.9,-2),.9,Color("#ffd6aa"))
    lamp(Vector3(1,.2,2),.26,Color("#c2defd"))
    actor=load("res://M6.glb").instantiate()
    root.add_child(actor)
    part=actor.find_children("*","MeshInstance3D",true,false)[0]
    player=actor.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    if not inspect():
        push_error("unexpected topology or material")
        quit(4)
        return
    var initial=part.mesh
    for t in [0,15,27,30,33,45,75,90]:
        await take(initial,"import",t)
        await take(mesh_a,"before",t)
        await take(mesh_b,"after",t)
    var file=FileAccess.open(output.path_join("check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(summary,"  ",false,true))
    file.close()
    print("CHECK OK")
    actor.free()
    quit()