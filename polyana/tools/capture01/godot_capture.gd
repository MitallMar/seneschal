extends RefCounted

# Godot 4.8. Save only an unwarped viewport at its actual rendering size.
static func rows(m: Projection) -> Array:
    var result := []
    for i in range(4):
        result.append([m.x[i], m.y[i], m.z[i], m.w[i]])
    return result

static func coords(v: Vector3) -> Array:
    return [v.x,v.y,v.z]

static func snapshot(c: Camera3D, scene_id: String, take: String, frame: int, seconds: float, conditions: Dictionary, objects: Array) -> Dictionary:
    var vp := c.get_viewport()
    var size := vp.get_texture().get_size()
    if vp.get_camera_3d() != c or not c.is_inside_tree() or c.projection == Camera3D.PROJECTION_FRUSTUM or vp.get_visible_rect().size != size:
        return {}
    var m := c.get_camera_transform()
    return {
        "schema":"seneshal.frame/1", "engine":"godot",
        "engine_version":Engine.get_version_info()["string"], "world":"XYZ m",
        "camera_space":"right/up/back", "depth":"-1..1",
        "projection_type":"orthographic" if c.projection == Camera3D.PROJECTION_ORTHOGONAL else "perspective",
        "view":rows(Projection(m.affine_inverse())), "projection":rows(c.get_camera_projection()),
        "camera":str(c.name),"scene":scene_id,"take":take,"source":"ViewportTexture",
        "frame":frame,"seconds":seconds,"conditions":conditions,"objects":objects,
        "size":[int(size.x),int(size.y)],"viewport":[0,0,int(size.x),int(size.y)],
        "optics":{"keep":c.keep_aspect, "fov":c.fov,"size":c.size,"near":c.near,"far":c.far,
            "pose":[coords(m.basis.x),coords(m.basis.y),coords(m.basis.z),coords(m.origin)]}
    }

static func save(png: String, image: Image, meta: Dictionary) -> bool:
    if meta.is_empty() or FileAccess.file_exists(png) or FileAccess.file_exists(png+".frame.json"):
        return false
    if [image.get_width(),image.get_height()] != meta.size or image.save_png(png) != OK:
        return false
    var d := meta.duplicate(true)
    d["image"]=png.get_file()
    d["sha256"]=FileAccess.get_sha256(png)
    var file:=FileAccess.open(png+".frame.json",FileAccess.WRITE)
    if not file or d.sha256.is_empty():
        return false
    file.store_string(JSON.stringify(d,"  ",false,true))
    file.close()
    return true

static func vec(a: Array) -> Vector3:
    return Vector3(a[0],a[1],a[2])

static func restore(c: Camera3D,png: String) -> bool:
    var d=JSON.parse_string(FileAccess.get_file_as_string(png+".frame.json"))
    if not d is Dictionary or d.schema!="seneshal.frame/1" or d.engine!="godot" or d.sha256!=FileAccess.get_sha256(png) or d.image!=png.get_file():
        return false
    var a=d.optics
    var m=a.pose
    c.h_offset=0
    c.v_offset=0
    c.keep_aspect=int(a.keep)
    if d.projection_type=="orthographic":
        c.set_orthogonal(a.size,a.near,a.far)
    else:
        c.set_perspective(a.fov,a.near,a.far)
    c.global_transform=Transform3D(Basis(vec(m[0]),vec(m[1]),vec(m[2])),vec(m[3]))
    return true
