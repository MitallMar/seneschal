extends SceneTree
const L=preload("res://land.gd")
const W=preload("res://wild.gd")
func _initialize():
	var l=L.new()
	var a=W.new(l,3417)
	var b=W.new(l,3417)
	var count=0
	var crossing=0
	var observed={}
	for t in range(0,86400,10):
		a.baseline(t,10)
		b.baseline(t,10)
		for j in a.packs.size():
			var g=a.packs[j]
			if not l.open(g.p) or g.p!=b.packs[j].p:
				print("FAIL ",t," ",g)
				quit(1)
				return
			if not g.roam and g.p!=g.home:
				print("FAIL stationary")
				quit(1)
				return
			if g.roam and g.p.distance_to(L.SITES[1])<10:crossing+=1
			observed[g.state]=1
			count+=1
	print(count," positions, central 10s samples ",crossing," tracks ",a.tracks.size()," states ",observed.keys())
	quit(0 if crossing and observed.has(W.WATER) and observed.has(W.FOOD) and observed.has("новая нора") and W.new(l,3417,"none").packs.size()==0 and W.new(l,3417,"fixed").packs.size()==2 else 1)
