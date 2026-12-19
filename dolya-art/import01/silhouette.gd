extends SceneTree
# Diagnostic only. Run on a copy of the default dolya-3d shore. No changes to the game.
var scene
var party
var camera:Camera3D
var out:String
var cover:MeshInstance3D
var attachments:Array[MeshInstance3D]=[]
var owners:Array[int]=[]

func _initialize():
    run.call_deferred()

func frame(label:String):
    for i in 4: await process_frame
    await RenderingServer.frame_post_draw
    var img:=root.get_texture().get_image()
    var ok:=img.save_png(out.path_join(label+".png"))
    assert(ok==OK)

func native(selected:bool)->StandardMaterial3D:
    var m:=StandardMaterial3D.new()
    m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
    m.albedo_color=Color(1,1,1,0)
    m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    m.cull_mode=BaseMaterial3D.CULL_DISABLED
    m.depth_draw_mode=BaseMaterial3D.DEPTH_DRAW_DISABLED
    # Fog is 6. X-Ray adds one to the base priority for its own second pass.
    m.render_priority=10 if selected else 8
    m.stencil_reference=17
    m.stencil_color=Color("d8b576") if selected else Color("939b9a")
    m.stencil_mode=BaseMaterial3D.STENCIL_MODE_XRAY
    return m

func effect(on:bool):
    var gold:=native(true)
    var plain:=native(false)
    for i in attachments.size():
        attachments[i].material_overlay=(gold if owners[i]==0 else plain) if on else null

func pair(label:String):
    effect(false)
    await frame(label+"-off")
    effect(true)
    await frame(label+"-on")

func angle(degrees:float,tilt:float,span:float):
    var a:=deg_to_rad(degrees)
    var t:=deg_to_rad(tilt)
    camera.position=scene.focus+Vector3(sin(a)*cos(t),sin(t),cos(a)*cos(t))*1000.
    camera.look_at(scene.focus)
    camera.size=span

func run():
    out=OS.get_cmdline_user_args()[0]
    scene=load("res://cavern.tscn").instantiate()
    root.add_child(scene)
    scene.set_process(false)
    scene.hud.visible=false
    party=scene.party
    party.march.paused=true
    party.select(0)
    camera=scene.camera
    scene.set_rock_height(false)
    scene.angle=93.
    scene._pose()
    await frame("legacy")
    var knowledge=party.sight.atlas.get_data()
    var memory=party.sight.trail.texture.get_image().get_data()
    # Existing mask is built at startup. Remove it before any comparisons.
    party.screen.free()
    party.viewport.free()
    for i in 3:
        for mesh in party.actors[i].find_children("*","MeshInstance3D",true,false):
            if mesh.mesh is ArrayMesh:
                attachments.append(mesh)
                owners.append(i)
    print("CAVERN actors=",party.actors.size()," meshes=",attachments.size(),
        " mirrors=",root.find_children("*","SubViewport",true,false).size(),
        " fog=",party.sight.visible)
    for a in [93,180,270]:
        angle(a,49.,14.)
        await pair("real"+str(a))
    scene.set_rock_height(true)
    angle(170.,49.,10.)
    var hero:Node3D=party.actors[0]
    var center:=hero.position+Vector3.UP
    print("CENTER ",camera.unproject_position(center))
    await pair("clear")
    cover=MeshInstance3D.new()
    var q:=QuadMesh.new()
    q.size=Vector2(12.,8.)
    cover.mesh=q
    cover.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var stone:=load("res://slate.tres") as Material
    cover.material_override=stone
    root.add_child(cover)
    cover.global_transform=Transform3D(camera.global_basis,center+camera.global_basis.z*9.)
    cover.position.x+=camera.global_basis.x.x*6.
    cover.position.z+=camera.global_basis.x.z*6.
    await pair("half")
    cover.position=center+camera.global_basis.z*9.
    await pair("full")
    # A detachable fixture tests inheritance of the effect. It is not a character asset.
    var bag:=MeshInstance3D.new()
    var test_shape:=BoxMesh.new()
    test_shape.size=Vector3(.59,.62,.44)
    bag.mesh=test_shape
    hero.add_child(bag)
    bag.global_position=center+camera.global_basis.x*.58+camera.global_basis.y*.14
    bag.material_overlay=native(true)
    await frame("worn")
    bag.reparent(root,true)
    bag.global_position-=Vector3.UP*.65
    bag.material_overlay=null
    await frame("dropped")
    var scout:Node3D=party.actors[1]
    var start:=scout.global_position
    scout.global_position=hero.global_position+camera.global_basis.z*.4+camera.global_basis.x*.28
    await frame("overlap")
    scout.global_position=start
    var walker=party.march.squad[0]
    walker.gait=1.
    walker.phase=1.5
    walker.animate(.35)
    await frame("stride")
    cover.visible=false
    scene.set_rock_height(false)
    angle(270.,49.,16.)
    await frame("angle16")
    angle(270.,54.,32.)
    await frame("angle32")
    var same:bool=knowledge==party.sight.atlas.get_data() and memory==party.sight.trail.texture.get_image().get_data()
    print("MAP same=",same)
    if not same or not root.find_children("*","SubViewport",true,false).is_empty():
        quit(1)
        return
    print("SILHOUETTE_OK")
    quit()
