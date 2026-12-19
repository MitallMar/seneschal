extends "res://tests/party.gd"

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	scene.set_trial(false)
	await key(KEY_8)
	await key(KEY_V)
	await snap("controls")
	await key(KEY_F1)
	for shot in [9,8,7,3,4,5,6]:
		await key(KEY_0+shot)
		var pose:Transform3D=scene.camera.transform
		for i in 5:
			await key(KEY_F2+i)
			check(scene.world.style==i+3 and scene.camera.transform==pose,"switch")
			check(not scene.world.shore.visible,"without assets")
			await snap("cam%d_%d"%[shot,i])
		await key(KEY_V)
		await snap("cam%d_rocks"%shot)
		await key(KEY_V)
	await key(KEY_TAB)
	check(scene.trial and scene.world.shore.visible,"party")
	await snap("party")
	await key(KEY_H)
	await snap("high")
	print("VIEWS failures=",failures)
	quit(int(failures>0))
