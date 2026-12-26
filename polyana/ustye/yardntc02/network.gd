# Reader for the specific uncompressed NTEX schema-3 streams from YardNTC01.
# The scene receives ONLY the latent pyramid and the MLP parameters.
extends RefCounted
var grid:Texture2DArray
var weights:PackedVector4Array
var biases:PackedVector4Array
var gains:PackedVector4Array
var mip_params:PackedVector4Array
var channels:int
var name:String
var levels:int
var grid_bytes:int
var rd_format:String
var rd_code:int
var enabled:=false
var full_width:int
var error:=""
func problem(x:String)->bool:
    error=x
    push_error(name+" "+x)
    return false

func load_set(profile:String,id:String)->bool:
    name=id
    var path:="res://sets/"+profile+"/"+id+".ntc"
    var bytes:=FileAccess.get_file_as_bytes(path)
    if bytes.size()<40 or bytes.slice(0,4).get_string_from_ascii()!="NTEX":return problem("bad signature")
    var js:=bytes.decode_u64(8)
    var count:=bytes.decode_u64(16)
    var blob:=bytes.decode_u64(24)
    if js!=40 or ((js+count+3)&~3)!=blob or blob+bytes.decode_u64(32)!=bytes.size():return problem("bad layout")
    var doc:Dictionary=JSON.parse_string(bytes.slice(js,blob).get_string_from_utf8())
    if doc.schemaVersion!=3 or doc.latentShape.numFeatures!=12:return problem("unsupported layout")
    channels=int(doc.numChannels)
    levels=int(doc.numColorMips)
    full_width=int(doc.width)
    for m in doc.colorMips:
        mip_params.append(Vector4(m.width,m.latentMip,m.positionScale,m.positionLod))
    mip_params.resize(12)
    var arrays:Array[PackedByteArray]=[]
    for v in doc.views:
        if v.has("compression"):return problem("compressed view needs other reader")
        var begin:=blob+int(v.offset)
        arrays.append(bytes.slice(begin,begin+int(v.storedSize)))
    var net:Dictionary=doc.mlpVersions[0]
    if net.weightLayout!="RowMajor" or net.activation!="HGELUClamp":return problem("network")
    for item in net.layers:
        if item.weightType!="Int8" or item.biasType!="Int32" or item.scaleType!="Float32":return problem("types")
        var src:=arrays[int(item.weightView)]
        var scale:=arrays[int(item.scaleView)].to_float32_array()
        var bias:=arrays[int(item.biasView)].to_int32_array()
        var n:=int(item.inputChannels)
        for out_id in range(0,int(item.outputChannels),4):
            var start:=n*out_id
            biases.append(Vector4(bias[out_id],bias[out_id+1],bias[out_id+2],bias[out_id+3]))
            gains.append(Vector4(scale[out_id],scale[out_id+1],scale[out_id+2],scale[out_id+3]))
            for i in n:
                var a:=start+i
                weights.append(Vector4(src.decode_s8(a),src.decode_s8(a+n),src.decode_s8(a+n+n),src.decode_s8(a+3*n)))
    if weights.size()!=2048 or gains.size()!=40:return problem("weights")
    var layers:Array[Image]=[]
    var side:=int(doc.latents[0].width)
    for i in 3:
        var data:=PackedByteArray()
        for level in doc.latents:
            var chunk:=arrays[int(level.layerViews[i])]
            if chunk.size()!=int(level.width*level.height)*2:return problem("grid")
            data.append_array(chunk)
        var s:=int(doc.latents[-1].width)>>1
        while s>=1:
            data.resize(data.size()+s*s*2)
            s=s>>1
        grid_bytes+=data.size()
        var im:=Image.create_from_data(side,side,true,Image.FORMAT_RGBA4444,data)
        if not im:return problem("invalid mipmap")
        layers.append(im)
    grid=Texture2DArray.new()
    if grid.create_from_images(layers)!=OK:return problem("failed array upload")
    var rd:=RenderingServer.get_rendering_device()
    if rd!=null:
        var fmt:=rd.texture_get_format(RenderingServer.texture_get_rd_texture(grid.get_rid()))
        rd_code=fmt.format
        rd_format=ClassDB.class_get_enum_constants("RenderingDevice","DataFormat")[fmt.format]
        if fmt.array_layers!=3 or fmt.width!=side:return problem("rd array")
    enabled=true
    print("LIVE ",profile," ",name," ",side," ",rd_format," ",grid_bytes," bytes")
    return true

func assign(m:ShaderMaterial):
    m.set_shader_parameter("codes",grid)
    m.set_shader_parameter("net_w",weights)
    m.set_shader_parameter("net_b",biases)
    m.set_shader_parameter("net_s",gains)
    m.set_shader_parameter("lod_info",mip_params)
    m.set_shader_parameter("last_level",levels-1)
