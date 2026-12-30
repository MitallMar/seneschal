extends RefCounted
var pockets=[]
var last=[]
func attach(actor, texture):
    for m in actor.find_children("*","MeshInstance3D",true,false):
        if not m.name.begins_with("Bellows"):continue
        var mat=m.mesh.surface_get_material(0)
        var live=ShaderMaterial.new()
        live.shader=preload("res://tension.gdshader")
        live.set_shader_parameter("hide",mat.albedo_texture)
        live.set_shader_parameter("normal_tex",mat.normal_texture)
        live.set_shader_parameter("orm",mat.roughness_texture)
        live.set_shader_parameter("wrinkles",texture)
        m.material_override=live
        var indices=[]
        for k in ["Inflate","Gather","Empty","Unfold"]:
            var idx=m.find_blend_shape_by_name(k)
            assert(idx>=0)
            indices.append(idx)
        pockets.append([m,live,indices])
    assert(pockets.size()==2)
func update():
    last.clear()
    for entry in pockets:
        var w=[]
        for i in entry[2]:w.append(entry[0].get_blend_shape_value(i))
        var state=Vector2(w[0],.54*w[1]+w[2]+.32*w[3])
        last.append([state.x,state.y])
        entry[1].set_shader_parameter("state",state)
