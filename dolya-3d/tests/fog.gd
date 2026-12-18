extends "res://tests/party.gd"

var sight
var map_hash:int

func distance()->float:
	return Vector2(scene.focus.x,scene.focus.z).distance_to(sight.anchor)

func click(button:Button):
	for pressed in [true,false]:
		var e:=InputEventMouseButton.new()
		e.position=root.get_final_transform()*button.get_global_rect().get_center()
		e.button_index=MOUSE_BUTTON_LEFT
		e.pressed=pressed
		Input.parse_input_event(e)
		await process_frame

func camera_checks():
	await key(KEY_F)
	scene.angle=0
	scene.focus=Vector3(sight.anchor.x,1,sight.anchor.y)
	scene._pose()
	for i in 40: scene._pan(Vector2.RIGHT)
	var previously:=distance()
	scene._pan(Vector2.RIGHT)
	check(distance()>previously and distance()<previously+.7,"braking")
	scene._pan(Vector2.LEFT)
	check(distance()<previously-.3,"return")
	var m:=InputEventMouseMotion.new()
	m.position=Vector2(350,240)
	m.relative=Vector2(8000,-7000)
	m.button_mask=MOUSE_BUTTON_MASK_LEFT
	Input.parse_input_event(m)
	await process_frame
	check(absf(distance()-45.)<.001,"long drag")
	await zoom(MOUSE_BUTTON_WHEEL_DOWN)
	check(distance()<=45.001,"wheel")
	for i in 12:
		scene.angle=i*30
		scene._pan(Vector2(900,120))
		check(absf(distance()-45.)<.001,"boundary "+str(i))
	for i in 4: await key(KEY_MINUS)
	check(sight.radius==30 and distance()<=22.501,"smaller radius clamps camera")
	for i in 7: await key(KEY_EQUAL)
	check(sight.radius==90 and sight.limit()==45.,"max radius")
	for i in 3: await key(KEY_MINUS)
	await key(KEY_F)
	await click(scene.settings.get_child(1))
	check(sight.radius==50,"minus button")
	await click(scene.settings.get_child(3))
	check(sight.radius==60,"plus button")
	await click(scene.fog_button)
	check(not sight.visible,"toggle off")
	await click(scene.fog_button)
	check(sight.visible,"toggle on")

# Independently intersect horizontal rays against wall edges and the actual
# transformed triangles, without using the angular projection code.
func ray_checks():
	var faces:PackedVector3Array=scene.world.shore.mesh.get_faces()
	var walls:PackedVector2Array=scene.world.barriers
	var total:=0
	var hits:=0
	var rocks:=0
	var worst:=0.
	for i in 3:
		var eye:Vector3=scene.party.actors[i].position+Vector3.UP*sight.EYES
		var point:=Vector2(eye.x,eye.z)
		for j in 36:
			var bin:=floori(j*sight.SAMPLES/36.)
			var dir:=Vector2.from_angle((bin+.5)*sight.STEP)
			var end:=point+dir*90.
			var expected:=91.
			for k in range(0,walls.size(),2):
				var cut=Geometry2D.segment_intersects_segment(point,end,walls[k],walls[k+1])
				if cut!=null: expected=minf(expected,point.distance_to(cut))
			var wall:=expected
			for rock in scene.world.shore.get_children():
				var inv:Transform3D=rock.transform.affine_inverse()
				var a:=inv*eye
				var b:=inv*(eye+Vector3(dir.x,0,dir.y)*minf(expected,90.))
				if rock.mesh.get_aabb().intersects_segment(a,b)==null: continue
				for f in range(0,faces.size(),3):
					var p=Geometry3D.segment_intersects_triangle(a,b,faces[f],faces[f+1],faces[f+2])
					if p!=null: expected=minf(expected,eye.distance_to(rock.transform*p))
			if expected<wall: rocks+=1
			if expected<91: hits+=1
			# Rays stop at the largest usable radius. Values above it are equivalent.
			expected=minf(expected,90.)
			var actual:=minf(sight.rows[i][bin],90.)
			worst=maxf(worst,absf(expected-actual))
			check(absf(expected-actual)<.15,"ray %d/%d %.3f %.3f"%[i,j,expected,actual])
			total+=1
	print("Rays ",total," blocked ",hits," rocks ",rocks," max error ",worst)
	check(rocks>0 and hits<total,"test includes rock and open rays")

func pixel(target:Vector3)->float:
	var uv:Vector2=scene.camera.unproject_position(target)/root.get_visible_rect().size
	check(Rect2(0,0,1,1).has_point(uv),"on screen")
	var image:=root.get_texture().get_image()
	var pos:=Vector2i(uv*Vector2(image.get_size()))
	return image.get_pixelv(pos).g

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	sight=scene.party.sight
	map_hash=hash(sight.rows)
	await snap("home")
	check(scene.trial and sight.visible and sight.radius==60,"default fog")
	ray_checks()
	await camera_checks()
	await key(KEY_B)
	await snap("look")
	await key(KEY_F1)
	await snap("bank")
	await key(KEY_G)
	await snap("bank_off")
	await key(KEY_G)
	for i in 3: await key(KEY_MINUS)
	await snap("short")
	for i in 3: await key(KEY_EQUAL)
	scene.focus=Vector3(269,1,178)
	scene.angle=23
	scene.tilt=65
	scene._pose()
	await snap("bend")
	var tile:=Vector3(273.75,.45,171.25)
	var hidden_floor:=pixel(tile)
	await key(KEY_G)
	await snap("bend_off")
	print("Bend ",hidden_floor," vs ",pixel(tile))
	check(hidden_floor<.17 and pixel(tile)>.3,"floor around a bend")
	await key(KEY_G)
	scene.focus=tile
	scene.span=9
	scene.angle=28
	scene._pose()
	await snap("close")
	check(pixel(tile)<.17,"zooming onto hidden floor must not reveal it")
	scene.span=36
	scene.focus=Vector3(290,1,130)
	scene.angle=180
	scene.tilt=65
	scene._pose()
	await snap("shadow")
	var blocked:=Vector3(304,-.28,143)
	var clear:=Vector3(277,-.28,124)
	var shade:=pixel(blocked)
	var lit:=pixel(clear)
	await key(KEY_G)
	await snap("shadow_off")
	var raw:=pixel(blocked)
	print("Behind rocks ",shade," without fog ",raw," open water ",lit)
	check(shade<.17 and raw>.26 and lit>.26,"rock shadow and open water")
	await key(KEY_G)
	scene.focus=Vector3(282,1,108)
	scene._pose()
	var far:=Vector3(303,-.28,99)
	await snap("range")
	var distant:=pixel(far)
	for i in 3: await key(KEY_EQUAL)
	await snap("long")
	print("Open water 60 vs 90 ",distant," ",pixel(far))
	check(distant<.17 and pixel(far)>distant+.06,"distance fade")
	check(hash(sight.rows)==map_hash,"camera did not explore")
	await key(KEY_TAB)
	check(not scene.trial and not sight.is_visible_in_tree(),"lab clear")
	await key(KEY_TAB)
	check(scene.trial and sight.is_visible_in_tree(),"return")
	print("FOG failures=",failures)
	quit(int(failures>0))
