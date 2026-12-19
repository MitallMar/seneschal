extends SceneTree
# Only a visual probe. The fourth shape stands in for a known enemy behind a rock.
var scene
var party
var out:String
const TINT=[Color("d9b677"),Color("82ada0"),Color("b1a2c6"),Color("ff6856")]

func _initialize():
    go.call_deferred()

func snap(label:String):
    for i in 4: await process_frame
    await RenderingServer.frame_post_draw
    var img:=root.get_texture().get_image()
    var ok:=img.save_png(out.path_join(label+".png"))
    assert(ok==OK)

func go():
    out=OS.get_cmdline_user_args()[0]
    scene=load("res://cavern.tscn").instantiate()
    root.add_child(scene)
    scene.set_process(false)
    scene.hud.visible=false
    party=scene.party
    party.march.paused=true
    party.select(-1)
    scene.set_rock_height(false)
    scene.angle=270.
    scene.tilt=42.
    scene.span=16.
    scene._pose()
    var map_data=party.sight.atlas.get_data()
    var known=party.sight.trail.texture.get_image().get_data()
    var layers:=root.find_children("*","SubViewport",true,false).size()
    var mat:=ShaderMaterial.new()
    mat.shader=preload("res://soft.gdshader")
    mat.set_shader_parameter("actors",party.viewport.get_texture())
    mat.render_priority=10
    for i in 3:
        var ring:StandardMaterial3D=party.rings[i].material_override.duplicate()
        ring.albedo_color=TINT[i]
        party.rings[i].material_override=ring
        mat.set_shader_parameter(["guard","scout","mage"][i],ring.albedo_color)
    mat.set_shader_parameter("warning",TINT[3])
    party.screen.material_override=mat
    var hostile:Node3D=party.proxies[0].duplicate()
    hostile.visible=false
    party.viewport.add_child(hostile)
    var mark:=ShaderMaterial.new()
    mark.shader=preload("res://party/mask.gdshader")
    mark.set_shader_parameter("actor",1.)
    for part in hostile.find_children("*","MeshInstance3D",true,false):
        part.material_override=mark
    hostile.position=party.actors[0].position+scene.camera.global_basis.x*3.-Vector3(1.7,0.,0.)
    var pos:Vector2=scene.camera.unproject_position(hostile.position+Vector3.UP)
    print("TARGET ",pos)
    await snap("unknown")
    hostile.visible=true
    await snap("contact")
    hostile.visible=false
    await snap("lost")
    scene.span=32.
    scene._pose()
    hostile.visible=true
    await snap("distance")
    hostile.visible=false
    scene.set_rock_height(true)
    scene.angle=170.
    scene.tilt=49.
    scene.span=14.
    scene._pose()
    await snap("rings")
    var unchanged:bool=map_data==party.sight.atlas.get_data() and known==party.sight.trail.texture.get_image().get_data()
    var now:=root.find_children("*","SubViewport",true,false).size()
    print("MAP same=",unchanged," masks=",layers,"->",now)
    if not unchanged or now!=layers:
        quit(1)
        return
    print("SOFT_OK")
    quit()
