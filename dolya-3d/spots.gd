extends MeshInstance3D
# Lab-only guides for encounter design. No collision or navigation.
var st:=SurfaceTool.new()

func _tri(a:Vector3,b:Vector3,c:Vector3):
	st.add_vertex(a)
	st.add_vertex(b)
	st.add_vertex(c)

func _ring(p:Vector3,r:float,width:float):
	for i in 48:
		var a:=Vector3.RIGHT.rotated(Vector3.UP,TAU*i/48.)
		var b:=Vector3.RIGHT.rotated(Vector3.UP,TAU*(i+1)/48.)
		_tri(p+a*r,p+b*r,p+a*(r-width))
		_tri(p+a*(r-width),p+b*r,p+b*(r-width))

func _band(a:Vector3,b:Vector3,w:Vector3):
	_tri(a-w,b-w,a+w)
	_tri(a+w,b-w,b+w)

func build(world):
	name="Sites"
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for key in ["dens","air"]:
		var air:bool=key=="air"
		st.set_color(Color("4ceaff") if air else Color("ffad3d"))
		for site in world.field.plan[key]:
			var p:Vector3=world._on_floor(Vector3(site[0]+.5,0,site[1]+.5)*2.5)+Vector3.UP*.15
			var r:=float(site[2])
			_ring(p,r,.64)
			if not air:
				_ring(p,1.35,1.35)
				continue
			var high:=p+Vector3.UP*float(site[3])
			_ring(high,r,.32)
			for axis in [Vector3.RIGHT,Vector3.BACK]:
				_band(high,p+Vector3.UP*3.,axis*.35)
				_tri(p+Vector3.UP*1.,p+Vector3.UP*4.+axis*1.65,p+Vector3.UP*4.-axis*1.65)
				for s in [-1,1]:
					var offset:Vector3=axis*r*s
					_band(high+offset,p+offset,axis.cross(Vector3.UP)*.11)
	mesh=st.commit()
	cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat:=StandardMaterial3D.new()
	mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo=true
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	mat.no_depth_test=true
	mat.render_priority=3
	material_override=mat
	hide()
