extends SceneTree
const L=preload("res://land.gd")
const W=preload("res://wild.gd")
func _initialize():
	var l=L.new()
	var a=W.new(l,3417)
	var b=W.new(l,3417)
	var off=0
	var steps=0
	var near={}
	var prev={}
	var no_route=0
	var min_d=INF
	var hunts=0
	var start=Time.get_ticks_msec()
	for g in a.packs:
		prev[g.id]=g.p
		for i in g.legs.size():
			var p=g.legs[i-1]
			var q=g.legs[i]
			if not l.open(p) or l.route(p,q).is_empty():
				print("NO PATH ",g.id," ",p," -> ",q)
				no_route+=1
		print("spawn ",g.id," ",g.p," ",g.state," next ",g.rest," ",g.legs[(g.index+1)%g.legs.size()])
	for t in range(1,86401):
		a.baseline(t,1)
		b.baseline(t,1)
		for j in a.packs.size():
			var g=a.packs[j]
			if g.p!=b.packs[j].p or prev[j].distance_to(g.p)>1.53 or not g.roam and g.p!=g.home:off+=1
			if g.p==prev[j]:continue
			steps+=1
			if not l.open(g.p,L.BODY-.002):off+=1
			if g.kind==0:
				min_d=minf(min_d,g.p.distance_to(L.SITES[1]))
				if g.p.distance_to(L.SITES[1])<10 and not near.has(g.id):near[g.id]=t
			prev[j]=g.p
	for e in a.causes:
		if e[2]=="охота на скребка":hunts+=1
	print("MOVED ",steps," near ",near," min ",min_d," off ",off," no path ",no_route,
		" occupied ",a.packs.filter(func(g):return g.occupied).size()," hunts ",hunts," ms ",Time.get_ticks_msec()-start)
	quit(1 if off or no_route or near.is_empty() else 0)
