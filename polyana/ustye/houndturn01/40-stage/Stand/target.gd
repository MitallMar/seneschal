extends Node3D
## The rolling practice ball uses the same fixed-frequency track as the collision check.
var rotations=[]
var paths=[]
var ball=MeshInstance3D.new()
var halo=MeshInstance3D.new()
var shade=MeshInstance3D.new()
var hz
var contact
var radius
func init(data):
    hz=data.hz
    contact=data.contact
    radius=data.radius
    var surf=SphereMesh.new()
    surf.radius=radius;surf.height=radius*2.;surf.radial_segments=56;surf.rings=32
    ball.mesh=surf
    var body=ShaderMaterial.new()
    body.shader=preload("res://ball.gdshader")
    ball.material_override=body
    add_child(ball)
    var circle=TorusMesh.new()
    circle.inner_radius=.31
    circle.outer_radius=.329
    halo.mesh=circle
    halo.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var glow=StandardMaterial3D.new()
    glow.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    glow.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
    glow.albedo_color=Color("ffdb88")
    halo.material_override=glow
    add_child(halo)
    var plane=PlaneMesh.new();plane.size=Vector2.ONE*1.16
    shade.mesh=plane;shade.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var sh=Shader.new()
    sh.code="shader_type spatial;render_mode unshaded,blend_mix,depth_draw_never,shadows_disabled;void fragment(){ALBEDO=vec3(.006,.009,.02);ALPHA=.75*exp(-dot(UV-.5,UV-.5)*25.);}"
    var m=ShaderMaterial.new();m.shader=sh
    shade.material_override=m
    add_child(shade)
    var q=Quaternion.IDENTITY
    for p in data.positions:
        var x=Vector3(p[0],p[1],p[2])
        if not paths.is_empty():
            var step=x-paths[-1]
            if step.length()>.0000001:q=(Quaternion(Vector3.UP.cross(step).normalized(),step.length()/radius)*q).normalized()
        paths.append(x)
        rotations.append(q)
func sample(t):
    var tick=clampf(t*hz,0.,paths.size()-1.)
    var i=mini(floori(tick),paths.size()-2)
    ball.position=paths[i].lerp(paths[i+1],tick-i)
    ball.quaternion=rotations[i].slerp(rotations[i+1],tick-i)
    shade.position=ball.position+Vector3(0.,.002-radius,0.)
    var dt=t-contact
    halo.visible=dt>=-.00001 and dt<.27
    if halo.visible:
        halo.position=paths[roundi(contact*hz)]+Vector3(0.,.014-radius,0.)
        halo.scale=Vector3.ONE*(1.+dt*4.)
        halo.material_override.albedo_color.a=1.-dt/.27
    ball.material_override.set_shader_parameter("hit",maxf(0.,1.-maxf(dt,0.)*5.) if dt>=-.00001 else 0.)
