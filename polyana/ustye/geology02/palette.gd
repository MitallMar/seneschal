extends "res://blocks.gd"
var classic:=false
var softened:=true
var weather:=.85
var original_nodes:=[]
var surfaces:=[]
var prototypes:={}
var smooth_rocks:={}
var reference:=[]
var fresh:=[]
var water_reference:Material
var water_new:Material
var soil_reference:Material
var soil_new:Material

func copy_material(old:ShaderMaterial,shader:Shader,parameters:Array)->ShaderMaterial:
    var m:=ShaderMaterial.new()
    m.shader=shader
    for p in parameters:m.set_shader_parameter(p,old.get_shader_parameter(p))
    return m

func store_basin():
    for obj in get_children():
        if obj is Node3D and obj!=cam:original_nodes.append(obj)
    for k in rocks:
        var mesh:Mesh=rocks[k]
        prototypes[mesh]=k
        smooth_rocks[k]=preload("res://smoothed.gd").soften(mesh)
    for k in palette.size():
        reference.append(palette[k])
        fresh.append(copy_material(palette[k],preload("res://marl.gdshader"),
            ["tint","facies","face","detail","grit","neck","strata"]))
    for obj in original_nodes:
        if obj is MeshInstance3D or obj is MultiMeshInstance3D:
            var id:=reference.find(obj.material_override)
            if id<0:continue
            var key:String=prototypes.get(obj.mesh,"") if obj is MeshInstance3D else ""
            surfaces.append([obj,id,key])
    water_reference=water_mat
    soil_reference=soil
    water_new=copy_material(water_mat,preload("res://pool.gdshader"),["grit","source","clock"])
    soil_new=copy_material(soil,preload("res://silt.gdshader"),["sand","shale","normal_s","normal_g"])
    paint_basin()

func paint_basin():
    for k in 8:
        palette[k]=reference[k] if classic else fresh[k]
        fresh[k].set_shader_parameter("softness",weather if softened else .0)
    arch_mat=palette[7]
    soil=soil_reference if classic else soil_new
    water_mat=water_reference if classic else water_new
    water_mat.set_shader_parameter("clock",still_time)
    water_mesh.material_override=water_mat
    get_node("Basin").material_override=soil
    for row in surfaces:
        row[0].material_override=palette[row[1]]
        if row[2]!="":
            row[0].mesh=smooth_rocks[row[2]] if softened and not classic else rocks[row[2]]
    surface_update()
