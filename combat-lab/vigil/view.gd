extends Camera3D
## A single movable camera over Cavern14, no replacement of the world.
var land
var centre=Vector2.ZERO
var watch=Vector2.ZERO
var zoom=25.
var target_zoom=25.
var yaw=0.
var tilt=54.
var follow=true

func setup(lab):
	land=lab
	projection=PROJECTION_ORTHOGONAL
	keep_aspect=KEEP_HEIGHT
	near=.1
	far=750
	current=true
	environment=Environment.new()
	environment.background_mode=Environment.BG_COLOR
	environment.background_color=Color("0a141c")
	environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color=Color("b1cce3")
	environment.ambient_light_energy=.81
	centre=land.HOME
	watch=centre
	sync()

func sync():
	size=zoom
	var anchor=Vector3(centre.x,1.,centre.y)
	var axis=Vector3(0,0,1).rotated(Vector3.RIGHT,-deg_to_rad(tilt)).rotated(Vector3.UP,yaw)
	position=anchor+axis*180.
	look_at(anchor)

func aim(point,span=0.,attached=false):
	watch=point
	follow=attached
	if span>0:target_zoom=clampf(span,10.,89.)

func advance(dt):
	centre=centre.lerp(watch,1.-exp(-dt*11.))
	zoom=lerpf(zoom,target_zoom,1.-exp(-dt*12.))
	sync()

func pan(by):
	var flat=Vector2(by.x,by.y/sin(deg_to_rad(tilt))).rotated(-yaw)*zoom/900.
	watch=(watch+flat).clamp(Vector2(2,2),Vector2(498,498))
	follow=false

func screen(p,h=0.):
	return unproject_position(land.point(p,h))

func ground(q):
	var origin=project_ray_origin(q)
	var v=project_ray_normal(q)
	var p=origin+v*((.45-origin.y)/v.y)
	for _i in 4:
		var flat=Vector2(p.x,p.z)
		var y=land.height(flat)
		if y< -1.6:return flat
		p=origin+v*((y-origin.y)/v.y)
	return Vector2(p.x,p.z)
