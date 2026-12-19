extends "res://tests/march.gd"

func connectivity():
	var cells:PackedByteArray=trail.blocked.duplicate()
	var available:=cells.count(0)
	var c:Vector2i=trail.cell(march.squad[0].pos)
	var queue:=PackedInt32Array([c.y*600+c.x])
	cells[queue[0]]=1
	var cursor:=0
	while cursor<queue.size():
		var i:=queue[cursor]
		cursor+=1
		for j in [i-1,i+1,i+600,i-600]:
			if cells[j]: continue
			cells[j]=1
			queue.append(j)
	print("Accessible ",cursor," of ",available," area ",cursor/3600.,"%")
	check(cursor==available,"stranded walkable samples")
	check(cursor>216000 and cursor<=288000,"usable area")
	for track in scene.world.field.tracks:
		var missed:=0
		for p in track:
			c=trail.cell(Vector2(p.x,p.z))
			if trail.blocked[c.y*600+c.x]: missed+=1
		print("Route ",track.size()," blocked ",missed)
		check(missed==0,"route")

# Separate routing from discovery. Only the headless test reveals the map.
func long_walk():
	trail.remember(PackedInt32Array(range(360000)))
	for track in scene.world.field.tracks:
		var waypoints:=[track[-1],track[0]]
		if scene.world.field.chambers and track[-1].x>350:
			waypoints=[Vector3(396.25,0,361.25),track[-1],Vector3(396.25,0,361.25),track[0]]
		for p in waypoints:
			var target:=Vector2(p.x,p.z)
			var why:String=march.issue(party.ids(),target,false)
			check(why.is_empty(),"long order "+why)
			if not why.is_empty(): return
			var ticks:=0
			var crossed:=false
			var off:=0
			while march.moving() and ticks<30000:
				march.advance(1./60.)
				ticks+=1
				for actor in party.actors:
					var v:Vector3=actor.position
					if Rect2(389.,334.,14.,8.).has_point(Vector2(v.x,v.z)): crossed=true
					if not v.is_finite() or not trail.free_at(Vector2(v.x,v.z)): off+=1
			if waypoints.size()==4 and p==track[-1]:
				check(crossed,"crossing the isthmus")
			print("Walk to ",target," ticks ",ticks," outside ",off)
			check(not march.moving() and off==0,"long walk")
			check(march.squad.any(func(w): return w.pos.distance_to(target)<.6),"arrival")

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	party=scene.party
	trail=party.sight.trail
	march=party.march
	check(scene.world.field.tunnels and not scene.trial,"tunnels")
	connectivity()
	if scene.world.field.chambers:
		check(scene.world.field.counts==[13041,25620,722,468,149],"landmarks")
		print("Shore rocks ",scene.world.shore.get_child_count())
		check(scene.world.shore.get_child_count()>0,"lake outcrops")
	if DisplayServer.get_name()=="headless":
		long_walk()
		quit(int(failures>0))
		return
	await snap("map")
	await key(KEY_Z)
	check(scene.legend.visible,"zone view")
	await snap("zones")
	await key(KEY_Z)
	for i in range(1,9):
		await key(KEY_1+i)
		await snap("view"+str(i+1))
	await key(KEY_TAB)
	check(scene.trial,"walk mode")
	await snap("crew")
	if scene.world.field.chambers:
		await key(KEY_G)
		await snap("cape")
		await key(KEY_G)
	await walk_to(march.squad[0].pos+Vector2(5,-1))
	await finish()
	check(terrain_errors==0 and collisions==0,"party positions")
	var pos:Vector2=march.squad[0].pos
	await key(KEY_TAB)
	await key(KEY_M)
	check(not scene.world.field.tunnels and scene.world.field.counts[1]==10978,"lake")
	await snap("lake")
	await key(KEY_Z)
	await snap("lake-zones")
	await key(KEY_TAB)
	check(scene.trial and not scene.legend.visible,"lake party")
	await key(KEY_TAB)
	await key(KEY_M)
	check(scene.party==party and scene.world.field.tunnels,"restore")
	if scene.world.field.chambers:
		await key(KEY_N)
		check(scene.world.field.tunnels and not scene.world.field.chambers,"10a")
		await key(KEY_N)
		check(scene.party==party and scene.world.field.chambers,"11")
	await key(KEY_TAB)
	check(pos==march.squad[0].pos,"party retained")
	await walk_to(pos+Vector2(-5,1))
	await finish()
	print("Walk samples ",samples," terrain errors ",terrain_errors," collisions ",collisions)
	check(terrain_errors==0 and collisions==0,"restored party")
	print("TUNNELS failures=",failures)
	quit(int(failures>0))
