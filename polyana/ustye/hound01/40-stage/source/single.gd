extends Node3D
## Minimal Godot viewer. The only model is the packed GLB. No external textures.
const Actor=preload("res://hound.gd")
var animal
var sequence
var timer=0.
var camera

func _ready():
    animal=Actor.new()
    add_child(animal)
    animal.setup("M","",Actor.data())
    var source=animal.meshes[0].mesh.surface_get_material(0)
    assert(source.albedo_texture.get_width()==2048)
    assert(source.normal_enabled and source.normal_texture.get_width()==2048)
    assert(source.roughness_texture.get_width()==2048)
    var light=DirectionalLight3D.new()
    light.light_energy=1.6
    light.rotation_degrees=Vector3(-50.,-121.,0.)
    light.shadow_enabled=true
    add_child(light)
    var fill=DirectionalLight3D.new()
    fill.light_color=Color("acc6e0")
    fill.light_energy=.78
    fill.rotation_degrees=Vector3(-44.,43.,0.)
    add_child(fill)
    var plane=MeshInstance3D.new()
    plane.mesh=PlaneMesh.new()
    plane.mesh.size=Vector2(70.,70.)
    plane.material_override=StandardMaterial3D.new()
    plane.material_override.albedo_color=Color("3c4651")
    add_child(plane)
    camera=Camera3D.new()
    add_child(camera)
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.size=2.32
    camera.current=true
    sequence=animal.route(["alert","start","run","run","stop","prepare","miss"])
    print("READY embedded ",animal.triangles," / ",animal.player.get_animation_list().size())

func _process(delta):
    timer=fposmod(timer+delta,sequence.length)
    animal.sample(sequence,timer)
    var target=animal.position+Vector3.UP*.56
    camera.position=target+Vector3(-3.3,2.1,-3.1)
    camera.look_at(target)

func _input(e):
    if e.is_action_pressed("ui_cancel"):get_tree().quit()
