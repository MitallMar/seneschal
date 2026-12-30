extends Node3D
# Each instance owns two materials. No world, input, camera or gameplay logic.
var animation_player: AnimationPlayer
var bags: Array[MeshInstance3D] = []
var keys: Array[PackedInt32Array] = []

func _ready():
    animation_player = $Model.find_children("*","AnimationPlayer",true,false)[0]
    var standard = {}
    for part in $Model.find_children("*","MeshInstance3D",true,false):
        var original = part.mesh.surface_get_material(0)
        if not part.name.begins_with("Bellows"):
            if not standard.has(original):
                var surface = original.duplicate()
                surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
                standard[original] = surface
            part.material_override = standard[original]
            continue
        var live = ShaderMaterial.new()
        live.shader = preload("tension.gdshader")
        live.set_shader_parameter("hide",original.albedo_texture)
        live.set_shader_parameter("normal_tex",original.normal_texture)
        live.set_shader_parameter("orm",original.roughness_texture)
        live.set_shader_parameter("wrinkles",preload("Wrinkle.png"))
        part.material_override = live
        var ids = PackedInt32Array()
        for channel in ["Inflate","Gather","Empty","Unfold"]:
            var index = part.find_blend_shape_by_name(channel)
            assert(index >= 0)
            ids.append(index)
        bags.append(part)
        keys.append(ids)
    assert(bags.size()==2)
    animation_player.mixer_applied.connect(sync_material)
    sync_material()

func sync_material():
    for side in bags.size():
        var m = bags[side]
        var ids = keys[side]
        var filled = m.get_blend_shape_value(ids[0])
        var folded = .54*m.get_blend_shape_value(ids[1])+m.get_blend_shape_value(ids[2])+.32*m.get_blend_shape_value(ids[3])
        m.material_override.set_shader_parameter("state",Vector2(filled,folded))
