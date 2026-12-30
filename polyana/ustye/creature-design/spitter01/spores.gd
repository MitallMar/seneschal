extends Node3D
# Optional event illustration. The asset itself has no projectile or gameplay rules.
var beads: MultiMesh
var mist: MultiMesh
var velocities=[]
const N=164
const FOG=112
func make_cloud(primitive:Mesh,count:int)->MultiMesh:
    var holder=MultiMeshInstance3D.new()
    add_child(holder)
    holder.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var mm=MultiMesh.new()
    mm.transform_format=MultiMesh.TRANSFORM_3D
    mm.use_colors=true
    mm.mesh=primitive
    mm.instance_count=count
    mm.visible_instance_count=0
    holder.multimesh=mm
    return mm
func setup():
    var dot=SphereMesh.new()
    dot.radius=.5
    dot.height=1.
    dot.radial_segments=6
    dot.rings=3
    var coat=StandardMaterial3D.new()
    coat.vertex_color_use_as_albedo=true
    coat.roughness=.38
    dot.material=coat
    beads=make_cloud(dot,N)
    var quad=QuadMesh.new()
    quad.size=Vector2.ONE
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://mist.gdshader")
    quad.material=mat
    mist=make_cloud(quad,FOG)
    var rng=RandomNumberGenerator.new()
    rng.seed=6221
    for i in N+FOG:
        var a=rng.randf()*TAU
        var size=rng.randf()
        var lag=rng.randf()
        var r=sqrt(rng.randf())
        var lateral=Vector2(cos(a),sin(a))*r
        velocities.append([lag*.237,3.8+1.85*(1.-r)+rng.randf()*.65,lateral,size,rng.randf()])
func display(seconds:float,emissions:Array):
    if seconds<0. or seconds>1.18 or emissions.is_empty():
        visible=false
        return
    visible=true
    var grain_count=0
    var fog_count=0
    for i in N+FOG:
        var a=velocities[i]
        var age=seconds-a[0]
        if age<0.:continue
        var fog=i>=N
        var life=.50+.27*a[4]+(.15 if fog else 0.)
        if age>life:continue
        var frame=clampi(roundi(a[0]*60.),0,emissions.size()-1)
        var tr:Transform3D=emissions[frame]
        var axis=tr.basis.y.normalized()
        var radial:Vector3=tr.basis.x.normalized()*a[2].x+tr.basis.z.normalized()*a[2].y
        var speed:float=a[1]*(.94 if fog else 1.15)
        var vel:Vector3=axis*speed+radial*(1.15 if fog else .88)
        var pos:Vector3=tr.origin+axis*.045+radial*.062+vel*age
        pos.y-=age*age*(1.30 if fog else 2.8)
        var k:float=age/life
        var f:float=clamp(1.-k*k,0.,1.)
        if fog:
            var diameter:float=(.12+age*(.62+a[3]*.9))*(.67+.55*a[4])
            var alpha:float=(.31-.17*a[3])*f*f
            mist.set_instance_transform(fog_count,Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*diameter),pos))
            mist.set_instance_color(fog_count,Color(.83,.73,.41,alpha))
            fog_count+=1
        elif pos.y>.015:
            var r:float=(.005+.014*a[3])*f
            var basis=Basis.looking_at(vel-Vector3.UP*5.6*age,Vector3.UP).scaled_local(Vector3(r,r,r*(2.45-k)))
            beads.set_instance_transform(grain_count,Transform3D(basis,pos))
            beads.set_instance_color(grain_count,Color(.86,.61,.24).lerp(Color(.98,.94,.77),a[4]))
            grain_count+=1
    beads.visible_instance_count=grain_count
    mist.visible_instance_count=fog_count
