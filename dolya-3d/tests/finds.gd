extends "res://tests/march.gd"

var system
var ui

func wait_work():
	var timeout:=Time.get_ticks_msec()+9000
	while not system.job.is_empty() and Time.get_ticks_msec()<timeout:
		await process_frame
	check(system.job.is_empty(),"finished work")

func press(b:Button):
	await process_frame
	await process_frame
	await click(b.get_global_rect().get_center())

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	party=scene.party
	march=party.march
	trail=party.sight.trail
	system=scene.finds
	ui=system.display
	await snap("arrival")
	var types:={}
	var blocked:=0
	for s in system.sites:
		types[s.kind]=true
		if not s.seen and s.p.distance_to(march.squad[0].pos)<49.:
			blocked+=1
			check(not s.known and not s.obj.visible,"hidden by walls")
	print("Sites ",system.sites.size()," blocked ",blocked)
	for i in mini(12,system.sites.size()):
		var s=system.sites[i]
		print(i," ",s.kind," ",s.p," ",s.seen," ",s.known," ",ui.anchor(s))
	check(types.size()==6 and blocked>0,"six types and hidden sites")
	var blank=system.sites[1]
	check(blank.kind==5 and blank.seen and not blank.known,"unreported false lead")
	await zoom(MOUSE_BUTTON_WHEEL_DOWN)
	await click(scene.camera.unproject_position(blank.obj.position+Vector3.UP*.15))
	check(system.selected==blank and not blank.known,"player investigates before crew")
	await snap("glint")
	await key(KEY_ESCAPE)
	await key(KEY_F)
	check(ui.rock.get_global_rect().end.x<root.get_visible_rect().size.x,"toolbar fits")
	var eyes:=hash(party.sight.rows)
	await key(KEY_H)
	await snap("high")
	check(not scene.low_rock and eyes==hash(party.sight.rows),"high walls preserve sight")
	await key(KEY_H)
	await key(KEY_V)
	await snap("outline")
	var site=system.sites[0]
	await click(scene.camera.unproject_position(site.obj.position+Vector3.UP*.43))
	await snap("inspect")
	check(ui.tab=="site" and system.selected==site,"click druse")
	if not ui.primary:
		quit(1)
		return
	await key(KEY_SPACE)
	await press(ui.primary)
	check(not system.job.is_empty(),"inspect ordered")
	await key(KEY_SPACE)
	Engine.time_scale=4.
	await wait_work()
	check(site.checked,"examined")
	await snap("assay")
	await press(ui.primary)
	for i in 12: await process_frame
	await key(KEY_SPACE)
	var t:float=system.clock
	var state:=hash(system.job)
	await snap("paused")
	check(state==hash(system.job) and system.clock==t and not system.job.is_empty(),"pause work")
	await key(KEY_SPACE)
	await wait_work()
	check(system.bag.mass()==2240 and site.left==2,"yield")
	await key(KEY_I)
	await snap("cargo")
	var dropper:Button
	for b in ui.panel.find_children("*","Button",true,false):
		if b.text=="−1": dropper=b
	check(dropper!=null,"discard control")
	if dropper: await press(dropper)
	check(system.bag.mass()==1680,"discard one")
	await key(KEY_I)
	system.choose(blank)
	await press(ui.primary)
	await wait_work()
	check(blank.checked and blank.left==0 and system.bag.mass()==1680,"empty rock grants no loot")
	await snap("empty")
	await key(KEY_R)
	await snap("policy")
	await press(ui.box.get_child(4))
	check(system.policy==3,"pause selected")
	await key(KEY_ESCAPE)
	await key(KEY_TAB)
	await key(KEY_TAB)
	check(system.bag.mass()==1680,"lab preserves bag")
	print("FINDS failures=",failures)
	quit(int(failures>0))
