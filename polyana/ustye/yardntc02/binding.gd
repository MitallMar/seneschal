const Network=preload("res://network.gd")
var spatial_shader:Shader
var visual:Dictionary={}
var net_sizes:Dictionary={}

func make_package(code:String)->Dictionary:
    var package:Dictionary={}
    if code.begins_with("n"):
        var prefix:=code.left(2)
        if library.has(prefix):return library[prefix]
        for id in surface_notes:
            var props:Dictionary=surface_notes[id]
            if not props.has("base"):continue
            var k:String=props.base.get_slice("_",0)
            if package.has(k):continue
            var net:=Network.new()
            if not net.load_set(prefix,k):fail("Could not load "+k);return {}
            package[k]=net
        if package.size()!=14:fail("incomplete network set")
        library[prefix]=package
        return package
    var folder:=code
    var hashes:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://hashes.json"))
    for name in hashes:
        var path="res://"+folder+"/"+name
        var image:=load(path) as Texture2D
        if not image:fail("Missing "+path);return {}
        package[name]=image
    return package

func asset_status():
    var layers:=0
    var bytes:=0
    var info:Dictionary={}
    for k in tex:
        var net=tex[k]
        bytes+=net.grid_bytes
        if net.rd_format!="DATA_FORMAT_B4G4R4A4_UNORM_PACK16" and RenderingServer.get_rendering_device()!=null:fail(net.rd_format)
        layers+=1
        info[k]=[net.rd_format,net.grid_bytes,net.full_width,net.levels]
    report["networks"]=layers
    report["live_bytes"]=bytes
    report["compressed_inputs"]=info
    report["uniform_bytes_per_material"]=(2048+40+40+12)*16
    report["live_surface_materials"]=visual.size()
    print("SHADER_DECODING ",profile," sets ",layers," grid bytes ",bytes," 2D building maps ",0)
    if layers!=14 or visual.size()!=20:fail("network count "+str(visual.size()))

func bind(code:String,props:Dictionary,mat:StandardMaterial3D)->Material:
    if mtl.has(code):return mtl[code]
    if not props.has("base"):return material(code,props,mat)
    var obj:Material
    if profile.begins_with("n"):
        var id:String=props.base.get_slice("_",0)
        var sh:=ShaderMaterial.new()
        if spatial_shader==null:spatial_shader=load("res://nt.gdshader")
        sh.shader=spatial_shader
        tex[id].assign(sh)
        sh.set_shader_parameter("bump_strength",float(props.strength))
        sh.set_shader_parameter("samples_per_fragment",4 if profile.ends_with("f") else 1)
        sh.set_shader_parameter("has_orm",props.has("orm"))
        sh.set_shader_parameter("solid_roughness",mat.roughness)
        obj=sh
        mtl[code]=obj
    else:
        obj=material(code,props,mat)
    visual[code]=obj
    return obj

var originals:Dictionary={}
var attached:Array=[]
var mode_materials:Dictionary={}
func setup_viewer():
    mode_materials[profile]=mtl
    for i in get_children():
        if not i.name.begins_with("Lot_"):continue
        for mesh in i.find_children("*","MeshInstance3D",true,false):
            for sid in mesh.mesh.get_surface_count():
                var original:StandardMaterial3D=mesh.mesh.surface_get_material(sid)
                var code:=original.resource_name
                if not surface_notes[code].has("base"):continue
                if not originals.has(code):originals[code]=original.duplicate()
                attached.append([mesh,sid,code])

func switch_to(code:String):
    if not library.has(code):library[code]=make_package(code)
    profile=code
    tex=library[profile]
    if not mode_materials.has(profile):
        mtl={}
        visual={}
        for key in originals:
            var tmp:StandardMaterial3D=originals[key].duplicate()
            bind(key,surface_notes[key],tmp)
        mode_materials[profile]=mtl
    mtl=mode_materials[profile]
    for entry in attached:entry[0].set_surface_override_material(entry[1],mtl[entry[2]])
    if mode=="view":refresh()
func compare_test():
    choose(4)
    for code in ["bc","hq","n4","n8","n8f","bc"]:
        switch_to(code)
        await shot(dest+"/"+code+".png")
    print("SWITCH_OK ",attached.size())
    get_tree().quit()
