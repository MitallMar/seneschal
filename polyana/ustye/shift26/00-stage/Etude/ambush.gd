extends "res://fork.gd"
## Staged turn-based encounter. No code or state from the live game.
var hunters:Dictionary={}
var watchers:=[]
var ears:=[]
var sign:Node3D
var imprint:Array=[]
var risk:MeshInstance3D
var fox
var staged:={}
const PILE:=Vector2(29.72,-22.38)
const CORNERS:=[-3.85,0.,4.18]
var fighter_points=[]
var decoys:Array=[]
var scene_id:=1
var base_shade:ShaderMaterial
var swing:=0.
var caught:Vector2
var shoulder:Vector2
var vanguard:Vector2
var facing:=0.
var prepare_yaw:=0.
var front_at:=Vector2.ZERO

func stonework():
    for layer in [Vector2(-7.74,-3.6),Vector2(7.5,-4.),Vector2(-2.2,4.52),Vector2(4.96,4.41)]:
        geo("G01",floor_at(DRY+layer),(-12 if layer.y<0 else 175),Vector3(1.03,.82,1.07))
    var local_rock=slate.duplicate() as StandardMaterial3D
    local_rock.albedo_color=Color("c9e6ff")
    local_rock.normal_scale=.78
    local_rock.metallic_specular=.18
    mineral.append(local_rock)
    for j in 3:
        var peak=PILE+Vector2(CORNERS[j],[-.27,0.,.23][j])
        var layer=geo("G03",floor_at(peak+Vector2(-.35,-1.69)),[-7.,5.,-12.][j],Vector3([.81,1.,.92][j],.88,.82))
        var mark=layer.find_child("G03_Sweep",true,false)
        if mark:mark.visible=false
        imprint.append(layers["trail"])
        var item=rock("terraces",floor_at(peak,-.12),Vector3(.192,.082,.289),j*24.,7)
        for ii in 12:
            var a=1.48+ii*.298
            var pos=peak+Vector2(sin(a)*1.62,cos(a)*1.22)
            var rr=.33+.24*(1.+cos(ii*7.37+j*4.83))
            rock("talus" if ii%2 else "terraces",floor_at(pos,-.13),Vector3(.126,.096,.149)*rr,ii*43.3+j*28.,7)
        decoys.append(item)
        for k in [-1,1]:
            var g=rock("terraces" if k<0 else "buttress",floor_at(peak+Vector2(k*1.59,-.13),-.16),Vector3(.116,.091,.167),33.+29.*k+8.*j,7)
            g.scale.y*=.9
    geo("G06",floor_at(DRY+Vector2(6.6,-2.61)),16.,Vector3(.94,.85,.82))
    geo("G05",floor_at(DRY+Vector2(-7.32,-3.44)),12.,Vector3(.76,.67,.67))

func flags():
    super.flags()
    sign=Node3D.new()
    add_child(sign)
    var fill=basic("573e29")
    var rim=basic("b09270")
    for row in 2:
        var st:=SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        for j in 40:
            var u=j/39.
            var theta=lerpf(-1.3,-.17,u)
            var w=(.01+.047*sin(u*PI))*(1. if row==1 else -.56)
            for radius in [1.32,1.32+w]:
                st.add_vertex(Vector3(sin(theta)*radius,.006+row*.003,cos(theta)*radius))
            if j:
                var i=j*2
                for ind in [i-2,i-1,i,i,i-1,i+1]:st.add_index(ind)
        st.generate_normals()
        var m=MeshInstance3D.new()
        m.mesh=st.commit()
        m.material_override=fill if row else rim
        m.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED
        m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        sign.add_child(m)
    risk=impact_patch()

func sector(lower:float,upper:float,lo:float,hi:float):
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for j in 49:
        var angle=lerpf(lower,upper,j/48.)
        for rad in [lo,hi]:
            st.set_uv(Vector2(j/48.,float(rad==hi)))
            st.add_vertex(Vector3(sin(angle)*rad,.018,cos(angle)*rad))
        if j:
            var i=j*2
            for index in [i-2,i-1,i,i,i-1,i+1]:st.add_index(index)
    st.generate_normals()
    var sh=ShaderMaterial.new()
    sh.shader=load("res://wedge.gdshader")
    var obj:=show_mesh(st.commit(),Vector3.ZERO,sh)
    obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    return obj

func install(code:String,file:String,factor:float):
    var h=preload("res://performer.gd").new()
    add_child(h)
    var config=known.F01.duplicate()
    if code=="K02":config=known.F03.duplicate()
    if code in known:config=known[code]
    if not h.start(code,"res://animals/"+file+".glb",config):
        h.free()
        push_error("Enemy kit failed "+code)
        return
    h.name=code
    h.scale=Vector3.ONE*factor
    hunters[code]=h
    h.visible=false
    h.act_at(0.,false)

func setup_trap(slot:int=1):
    scene_id=slot
    fox=hunters.K01
    var use_slot=clampi(slot,0,2)
    for k in hunters:hunters[k].visible=k=="K01" and slot>=0
    var pt=PILE+Vector2(CORNERS[use_slot],[-.27,0.,.23][use_slot])
    fox.origin=floor_at(pt)
    fox.rotation.y=deg_to_rad(17.)
    front_at=pt
    for j in decoys.size():decoys[j].visible=j!=slot
    for trace in imprint:trace.visible=false
    sign.position=fox.origin
    risk.position=fox.origin
    risk.rotation.y=fox.rotation.y
    sign.rotation.y=fox.rotation.y
    sign.visible=slot>=0
    if fox.visible:
        for part in fox.model.find_children("*","MeshInstance3D",true,false):
            for i in part.mesh.get_surface_count():
                var paint=part.mesh.surface_get_material(i).duplicate()
                if paint is StandardMaterial3D:
                    paint.albedo_color=Color("f7e0c3")
                    part.set_surface_override_material(i,paint)
    risk.visible=false
    vanguard=DRY+Vector2(-5.3,.46)
    caught=pt+Vector2(.05,1.25)
    shoulder=pt+Vector2(1.62,.92)
    arrange("approach")
    pose(0.)

func arrange(step:String):
    var lead=vanguard
    if step in ["caught","shield","wound"]:lead=caught
    elif step=="flank":lead=shoulder
    elif step=="out":lead=front_at+Vector2(-.61,2.52)
    elif step=="detour":lead=DRY+Vector2(5.23,1.89)
    var p1=vanguard+Vector2(-1.36,-.87)
    var p2=vanguard+Vector2(-2.31,.68)
    var p3=vanguard+Vector2(-3.85,.21)
    if step in ["caught","shield","wound","out"]:
        p1=caught+Vector2(-1.69,.66)
        p2=caught+Vector2(-3.36,.21)
        p3=caught+Vector2(-4.46,1.34)
    if step=="detour":
        p1=lead+Vector2(-1.42,.07)
        p2=lead+Vector2(-2.83,-.27)
        p3=lead+Vector2(-4.23,.12)
    var group:Array[Vector2]=[lead,p1,p2,p3]
    for i in 4:
        var u=company.roster[i]
        u.pos=group[i]
        u.face=group[i].direction_to(front_at) if step!="detour" else Vector2(1,0)
        var f=company.cast.figures[u.id]
        f.dir=atan2(-u.face.x,-u.face.y)
        f.prev=u.pos
        u.packed=step!="flank" and step!="ready"
        u.guard=i==0 and step=="shield"
        u.hit=1. if i==0 and step=="wound" else 0.
        u.attack=.5 if i==0 and step=="flank" else 0.
        f.shield=1. if u.guard else 0.
        f.elapsed=.38
    walkers=group
    company.tick(0.)
    var feet=PackedVector3Array()
    for p in walkers:feet.append(floor_at(p))
    ground_mat.set_shader_parameter("feet",feet)
    lighting(studio_light)
    pack.visible=false
    marks.visible=false
    for light_item in lamp_group:light_item.light_energy*=.84

func pose(t:float):
    swing=t
    if fox.player.has_animation("K01_Ambush"):
        fox.sample("K01_Ambush",clampf(t,0.,1.9),Vector3.ZERO)
    else:fox.act_at(clampf(t-.22,0.,1.6),false)
    var locations=PackedVector3Array()
    locations.append(fox.origin if fox.visible else Vector3(222,0,222))
    for i in 4:locations.append(Vector3(222,0,222))
    ground_mat.set_shader_parameter("bodies",locations)

func wide(span:=16.):
    camera_at(floor_at(DRY+Vector2(-.72,.1),.47),span,0.,49. if span==16. else 54.)

func action_camera():
    camera_at(fox.origin+Vector3(-.19,.27,.54),3.62,-18.,49.)

func impact_patch()->MeshInstance3D:
    # Minkowski envelope of the measured low tooth path and a 23 cm foot radius.
    var cloud:=PackedVector2Array()
    for p in JSON.parse_string(FileAccess.get_file_as_string("res://animals/K01_sweep.json")):
        cloud.append(Vector2(p.x,p.z))
    var hull=Geometry2D.convex_hull(cloud)
    hull.resize(hull.size()-1)
    var envelope=Geometry2D.offset_polygon(hull,.23,Geometry2D.JOIN_ROUND)[0]
    var center:=Vector2.ZERO
    for p in envelope:center+=p
    center/=float(envelope.size())
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for j in envelope.size():
        for p in [center,envelope[j],envelope[(j+1)%envelope.size()]]:
            st.set_uv(Vector2(.5,.5 if p==center else 1.))
            st.add_vertex(Vector3(p.x,.014,p.y))
    st.generate_normals()
    var mat:=ShaderMaterial.new()
    mat.shader=preload("res://wedge.gdshader")
    var area:=show_mesh(st.commit(),Vector3.ZERO,mat)
    area.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for q in [Vector2(.05,1.25),Vector2(-.61,2.52),Vector2(1.62,.92)]:
        var local=Vector3(q.x,0.,q.y).rotated(Vector3.UP,deg_to_rad(-17.))
        var inside=Geometry2D.is_point_in_polygon(Vector2(local.x,local.z),envelope)
        print("QA foot ",q," in sweep = ",inside)
        if inside!=(q.x==Vector2(.05,1.25).x):push_error("Sweep disagrees with placement")
    return area

func pin()->Dictionary:
    var points={}
    for pair in [["shield",fox.origin+Vector3.UP*.47],["lead",floor_at(walkers[0],.1)],["track",fox.origin+Vector3(-1.,0.,1.02)],["off",floor_at(shoulder,.05)],["safe",floor_at(front_at+Vector2(-.61,2.52),.06)]]:
        var xy=cam.unproject_position(pair[1])
        var size=get_viewport().get_visible_rect().size
        points[pair[0]]=[snappedf(xy.x/size.x*100.,.01),snappedf(xy.y/size.y*100.,.01)]
    return points
