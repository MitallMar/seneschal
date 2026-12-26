extends Node3D
## Ground compass. Angle is the continuous yaw of the imported motion path.
var mesh_line=MeshInstance3D.new()
var paint=StandardMaterial3D.new()
var ring=ImmediateMesh.new()
func _ready():
    paint.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.vertex_color_use_as_albedo=true
    paint.cull_mode=BaseMaterial3D.CULL_DISABLED
    paint.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
    mesh_line.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    mesh_line.mesh=ring
    add_child(mesh_line)
func point(rad:float,yaw:float):
    return Vector3(-sin(yaw)*rad,.003,-cos(yaw)*rad)
func tri(a,b,c,hue):
    ring.surface_set_color(hue)
    ring.surface_add_vertex(a)
    ring.surface_add_vertex(b)
    ring.surface_add_vertex(c)
func strip(a,b,c,d,hue):
    tri(a,b,c,hue);tri(a,c,d,hue)
func show_angle(yaw:float,total:float):
    if not visible:return
    var ticks=roundi(rad_to_deg(absf(total))/3.)
    var gold=Color("f7c37def")
    var dim=Color("c5d5e066")
    ring.clear_surfaces()
    ring.surface_begin(Mesh.PRIMITIVE_TRIANGLES,paint)
    var r=1.285
    for i in ticks:
        var a=total*i/ticks
        var b=total*(i+1)/ticks
        var live=absf(b)<=absf(yaw)+.0001
        var rr=.012 if live else .004
        strip(point(r-rr,a),point(r+rr,a),point(r+rr,b),point(r-rr,b),gold if live else dim)
    for i in range(0,ticks+1,15):
        var a=total*i/ticks
        strip(point(r-.045,a-.006),point(r+.045,a-.006),point(r+.045,a+.006),point(r-.045,a+.006),dim)
    tri(point(r-.097,yaw-.045),point(r+.052,yaw),point(r-.097,yaw+.045),gold)
    ring.surface_end()
