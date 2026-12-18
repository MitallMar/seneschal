extends "res://tests/fog.gd"

func sample_strip(image:Image)->PackedFloat32Array:
	var values:=PackedFloat32Array()
	for i in range(-60,61):
		var p:=Vector3(280.,-.28,124.+i*.1)
		var uv:Vector2=scene.camera.unproject_position(p)/root.get_visible_rect().size
		values.append(image.get_pixelv(Vector2i(uv*Vector2(image.get_size()))).g)
	return values

func jump(values:PackedFloat32Array)->float:
	var result:=0.
	for i in range(1,values.size()):
		result=maxf(result,absf(values[i]-values[i-1]))
	return result

func frame()->Image:
	await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	sight=scene.party.sight
	var party=scene.party
	await snap("arrival")
	check(scene.soft_fog and sight.visible,"new mode by default")
	await key(KEY_SPACE)
	var before:=hash([sight.rows,sight.trail.seen,scene.finds.clock,party.march.elapsed])
	await click(scene.veil_button)
	check(not scene.soft_fog and sight.visible,"button old")
	await click(scene.veil_button)
	check(scene.soft_fog,"button new")
	await key(KEY_F1)
	for i in 2:
		scene.follow=false
		scene.focus=[Vector3(268,1,171),Vector3(284,1,134)][i]
		scene.span=34.
		scene.angle=[23.,180.][i]
		scene.tilt=58.
		scene._pose()
		await snap("soft"+str(i))
		await key(KEY_T)
		check(not scene.soft_fog,"key old")
		await snap("classic"+str(i))
		await key(KEY_T)
		check(scene.soft_fog,"key new")
	check(before==hash([sight.rows,sight.trail.seen,scene.finds.clock,party.march.elapsed]),"toggle respects pause and memory")
	await key(KEY_F)
	await key(KEY_SPACE)
	check(party.march.issue(party.ids(),Vector2(250,138),false)=="","start walk")
	await key(KEY_T)
	check(party.march.moving(),"toggle preserves order")
	await key(KEY_T)
	var start:float=party.march.elapsed
	var timeout:=Time.get_ticks_msec()+12000
	while party.march.moving() and Time.get_ticks_msec()<timeout:
		await process_frame
	check(not party.march.moving() and party.march.elapsed>start,"walk completes")
	await key(KEY_SPACE)
	# Known angular discontinuity across flat water. Only change the material inputs.
	scene.follow=false
	scene.focus=Vector3(280.,-.28,124.)
	scene.span=16.
	scene.tilt=65.
	scene.angle=0.
	scene._pose()
	var synthetic:=Image.create_empty(8192,3,false,Image.FORMAT_RF)
	synthetic.fill(Color(91.,0,0))
	synthetic.fill_rect(Rect2i(0,0,4096,3),Color(5.,0,0))
	var eye:=Vector2(258.,124.)
	sight.fog.set_shader_parameter("ranges",ImageTexture.create_from_image(synthetic))
	sight.fog.set_shader_parameter("eyes",PackedVector2Array([eye,eye,eye]))
	sight.fog.set_shader_parameter("memory_map",ImageTexture.create_from_image(Image.create_empty(2,2,false,Image.FORMAT_R8)))
	await snap("edge")
	var soft:=sample_strip(await frame())
	await key(KEY_T)
	await snap("edge_old")
	var classic:=sample_strip(await frame())
	await key(KEY_T)
	var worst:=0.
	for i in range(61,121): worst=maxf(worst,soft[i])
	print("Peak step green per 10 cm ",jump(classic)," -> ",jump(soft)," hidden max ",worst," open ",soft[0])
	check(jump(classic)>.085 and jump(soft)<jump(classic)*.65,"soft lateral edge")
	check(worst<.17 and soft[0]>.24,"behind edge opaque, open water visible")
	# Sweep the shadow through the same patch. Compare adjacent rendered samples.
	var temporal:=[]
	for mode in [false,true]:
		sight.fog.set_shader_parameter("soft_fog",mode)
		var sequence:=PackedFloat32Array()
		for i in range(-4,37):
			var moved:=eye+Vector2(0,i*.1)
			sight.fog.set_shader_parameter("eyes",PackedVector2Array([moved,moved,moved]))
			sequence.append(sample_strip(await frame())[60])
		temporal.append(jump(sequence))
	print("Moving edge peak ",temporal)
	check(temporal[1]<temporal[0]*.65,"soft crossing in motion")
	print("VEIL failures=",failures)
	quit(int(failures>0))
