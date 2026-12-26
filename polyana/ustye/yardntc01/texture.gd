# Exact decoded mip levels only. Nothing here executes neural inference on a frame.
var index_map:Dictionary={}
func get_map(code:String,key:String)->Texture2D:
    if code in ["raw","bc","hq"]:return load("res://"+code+"/"+key) as Texture2D
    var folder=ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir()
    if index_map.is_empty():
        var index=JSON.parse_string(FileAccess.get_file_as_string(folder+"/manifest/raw_index.json"))
        for material_name in index:
            for slot in index[material_name]:
                index_map[slot.stem+".jpg"]=[material_name,slot]
    var material_name=index_map[key][0]
    var slot=index_map[key][1]
    var fname:String=slot.slot.capitalize()
    var base_path=folder+"/runs/"+code+"/"+material_name+"/"
    var bytes:=PackedByteArray()
    for i in int(slot.mips):
        var filename=base_path+((fname+".png") if i==0 else ("mips/"+fname+".%02d.png"%i))
        var png:=Image.load_from_file(filename)
        if png==null or png.get_width()!=maxi(1,int(slot.width)>>i) or png.get_height()!=maxi(1,int(slot.height)>>i):
            fail("Invalid mip "+filename)
            return null
        png.convert(Image.FORMAT_RGB8)
        bytes.append_array(png.get_data())
    var current:=Image.create_from_data(int(slot.width),int(slot.height),true,Image.FORMAT_RGB8,bytes)
    if current==null or current.get_mipmap_count()+1!=int(slot.mips):fail("Incomplete "+key);return null
    return ImageTexture.create_from_image(current)
func check_switch():
    if ui!=null:ui.visible=false
    choose(4)
    for k in ["raw","bc","hq","n4","n8","raw"]:
        switch_to(k)
        await shot(dest+"/"+k+".png")
    print("SWITCH_OK")
    get_tree().quit()
