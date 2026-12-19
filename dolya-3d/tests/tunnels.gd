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
	if scene.world.field.meanders:
		var file:=FileAccess.open(out+"/blocked.bin",FileAccess.WRITE)
		file.store_buffer(trail.blocked)
		file.close()
		check(cursor==(110892 if scene.world.field.confluence else 108604),"branch map area")
	else:
		check(cursor>216000 and cursor<=288000,"usable area")
	for track in scene.world.field.tracks:
		var missed:=0
		for p in track:
			c=trail.cell(Vector2(p.x,p.z))
			if trail.blocked[c.y*600+c.x]:
				print("Blocked waypoint ",p)
				missed+=1
		print("Route ",track.size()," blocked ",missed)
		check(missed==0,"route")

# Separate routing from discovery. Only the headless test reveals the map.
func long_walk():
	trail.remember(PackedInt32Array(range(360000)))
	var remaining:Array[Vector2]=[]
	if scene.world.field.meanders:
		for mouths in scene.world.field.plan.mouths.values():
			for m in mouths: remaining.append(Vector2(m[0]+.5,m[1]+.5)*2.5)
		var a:Vector2=trail.point(Vector2i(477,446))
		var b:Vector2=trail.point(Vector2i(470,445))
		check(not trail.clear(a,b) and not trail.clear(b,a),"amethyst corner")
	for track in scene.world.field.tracks:
		var waypoints:=[track[-1],track[0]]
		if scene.world.field.confluence and track==scene.world.field.tracks[0]:
			waypoints=[]
			for cell in [[39,138],[10,111],[42,52],[40,104],[34,117],[57,104],
					[66,56],[96,23],[106,47],[125,106],[176,95],[166,117],[185,142],
					[132,155],[134,133],[166,117],[150,93],[123,65],[134,43],
					[128,18],[150,12],[177,34],[143,34],[134,43],[167,67],[125,106],
					[85,114],[68,127],[102,137],[102,84],[57,104],[61,182],[30,171]]:
				waypoints.append(Vector3(cell[0]+.5,0,cell[1]+.5)*2.5)
		elif scene.world.field.meanders and track==scene.world.field.tracks[0]:
			# One continuous circuit. Enter and leave all three side halls
			# through different passages, then use the other trunk on return.
			waypoints=[]
			for cell in [[39,138],[10,113],[42,52],[42,102],[57,104],
					[66,56],[96,23],[106,47],[121,55],[188,113],[132,155],
					[138,116],[150,90],[135,35],[177,34],[176,61],[125,106],[102,137],
					[61,182],[30,171]]:
				waypoints.append(Vector3(cell[0]+.5,0,cell[1]+.5)*2.5)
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
				if ticks%10==0 and not remaining.is_empty():
					var leader:Vector2=march.squad[0].pos
					for j in range(remaining.size()-1,-1,-1):
						if remaining[j].distance_to(leader)<6.: remaining.remove_at(j)
				for actor in party.actors:
					var v:Vector3=actor.position
					if Rect2(389.,334.,14.,8.).has_point(Vector2(v.x,v.z)): crossed=true
					if not v.is_finite() or not trail.free_at(Vector2(v.x,v.z)):
						if off==0:
							print("Off path at ",v," tick ",ticks)
							for w in march.squad:
								if w.model==actor and not w.orders.is_empty():
									var o:Dictionary=w.orders[0]
									print("position ",w.pos," offset ",w.offset," leg ",o.path[o.next-1] if o.next else o.start," -> ",o.path[o.next])
						off+=1
			if waypoints.size()==4 and p==track[-1]:
				check(crossed,"crossing the isthmus")
			print("Walk to ",target," ticks ",ticks," outside ",off)
			check(not march.moving() and off==0,"long walk")
			check(march.squad.any(func(w): return w.pos.distance_to(target)<.6),"arrival")

	if scene.world.field.meanders:
		print("Unvisited mouths ",remaining)
		check(remaining.is_empty(),"walk through all entrances")

func passages():
	var f=scene.world.field
	if f.confluence:
		check(f.counts==[25331,13638,769,143,119],"confluence fixture")
	elif f.meanders:
		check(f.counts==[25619,13350,769,143,119],"branch fixture")
	else:
		check(f.counts==[13178,25830,607,237,148],"passage fixture")
	var file:=FileAccess.open(out+"/edges.csv",FileAccess.WRITE)
	var walls:PackedVector2Array=scene.world.barriers
	for i in range(0,walls.size(),2):
		file.store_line("%.5f,%.5f,%.5f,%.5f"%[walls[i].x,walls[i].y,walls[i+1].x,walls[i+1].y])
	file.close()
	print("Edges ",walls.size()/2," shore rocks ",scene.world.shore.get_child_count())
	for group in ["air","dens"]:
		for v in f.plan[group]:
			var p:=Vector2(v[0]+.5,v[1]+.5)*2.5
			for i in 32:
				var c:Vector2i=trail.cell(p+Vector2.RIGHT.rotated(i*TAU/32.)*float(v[2]))
				check(not trail.blocked[c.y*600+c.x],group+" radius "+str(p))
	var openings:=0
	for room in f.plan.mouths.values():
		check(room.size() in ([2,5,6] if f.confluence else ([2,6] if f.meanders else [2,3])),"mouth count")
		for entry in room:
			var c:Vector2i=trail.cell(Vector2(entry[0]+.5,entry[1]+.5)*2.5)
			check(not trail.blocked[c.y*600+c.x],"mouth passable "+str(c))
			openings+=1
	check(openings==(27 if f.confluence else (28 if f.meanders else 39)),"all openings")
	check(not scene.world.get_node("Sites").visible,"markers hidden")

func check_clearance():
	var probes:=0
	for site in scene.world.field.plan.air:
		var center:=Vector2(site[0]+.5,site[1]+.5)*2.5
		for i in 65:
			var p:=center+Vector2.RIGHT.rotated(TAU*i/32.)*(0. if i==64 else (4.5 if i<32 else 9.))
			var ground:Vector3=trail.floor_at(p)
			var ray:=PhysicsRayQueryParameters3D.create(ground+Vector3.UP*float(site[3]),ground-Vector3.UP)
			var hit:Dictionary=scene.get_world_3d().direct_space_state.intersect_ray(ray)
			check(not hit.is_empty() and ground.distance_to(hit.position)<.03,"vertical clearance")
			probes+=1
	print("Vertical clearance probes ",probes)

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	party=scene.party
	trail=party.sight.trail
	march=party.march
	check(scene.world.field.tunnels and not scene.trial,"tunnels")
	connectivity()
	if scene.world.field.passages: passages()
	if scene.world.field.chambers:
		check(scene.world.field.counts==[13041,25620,722,468,149],"landmarks")
		print("Shore rocks ",scene.world.shore.get_child_count())
		check(scene.world.shore.get_child_count()>0,"lake outcrops")
	if DisplayServer.get_name()=="headless":
		long_walk()
		quit(int(failures>0))
		return
	await snap("map")
	if scene.world.field.meanders:
		await key(KEY_R)
		check(scene.world.lines.visible,"route overlay")
		await snap("routes")
		if scene.world.field.confluence:
			await key(KEY_7)
			await snap("shared")
			await key(KEY_1)
		await key(KEY_R)
	if scene.world.field.passages:
		await key(KEY_L)
		await snap("sites")
		await key(KEY_L)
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
	if scene.world.field.passages:
		check(not scene.world.get_node("Sites").visible,"hidden in play")
		check_clearance()
	if scene.world.field.chambers or scene.world.field.passages:
		await key(KEY_G)
		await snap("cape")
		await key(KEY_G)
	var start:Vector2=march.squad[0].pos
	var dest:Vector2=start+(Vector2(8,3) if scene.world.field.passages else Vector2(5,-1))
	await walk_to(dest)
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
	var first:int=scene.world.field.network_id()
	for step in range(1,6):
		await key(KEY_N)
		check(scene.world.field.network_id()==posmod(first-1-step,5)+1,"switch network")
	check(scene.party==party,"restore from network")
	await key(KEY_TAB)
	check(pos==march.squad[0].pos,"party retained")
	await walk_to(start if scene.world.field.passages else pos+Vector2(-5,1))
	await finish()
	print("Walk samples ",samples," terrain errors ",terrain_errors," collisions ",collisions)
	check(terrain_errors==0 and collisions==0,"restored party")
	print("TUNNELS failures=",failures)
	quit(int(failures>0))
