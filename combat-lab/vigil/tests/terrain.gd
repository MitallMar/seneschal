extends SceneTree
const L=preload("res://land.gd")
func _initialize():
	var t=Time.get_ticks_msec()
	var land=L.new()
	print("field ",land.field.counts," corners ",land.knots.size()," edges ",land.walls.size()," ms ",Time.get_ticks_msec()-t)
	var points=[L.HOME]+L.SITES+L.HIDES+L.NEAR+L.LOW
	for posts in L.POSTS:points.append_array(posts)
	var bad=0
	for p in points:
		if not land.open(p):
			print("CLOSED ",p," cell ",land.cell(p)," nearest ",land.nearest(p))
			bad+=1
			continue
		var path=land.route(L.HOME,p)
		if path.is_empty():
			bad+=1
			print("NO ROUTE ",p)
		var prev=L.HOME
		for v in path:
			if not land.open(v) or not land.clear(prev,v,L.BODY):
				print("BLOCKED ",prev," ",v)
				bad+=1
			var n=ceili(prev.distance_to(v)/.2)
			for i in n:
				var q=prev.lerp(v,float(i)/n)
				if not land.open(q,L.BODY-.002) or land.height(q)<-1.6:
					print("OFF FLOOR ",q)
					bad+=1
					break
			prev=v
	print("HOME TO MINE ",land.route(L.HOME,L.SITES[1]))
	print("results ",points.size()," invalid ",bad," ms ",Time.get_ticks_msec()-t)
	quit(1 if bad>0 else 0)
