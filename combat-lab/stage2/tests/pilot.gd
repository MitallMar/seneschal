extends SceneTree
const X=preload("res://expedition.gd")
func _initialize():
	var l=X.L.new()
	for i in 4:
		var x=X.new(3417,1,i,{},l)
		var start=Time.get_ticks_msec()
		x.order("go")
		for n in 50:
			x.s.paused=false
			x.run(29000)
			print(i," ",x.s.t," ",x.s.stop," ",x.s.phase," ",x.s.goods," ",x.m.harm)
			if x.s.result!="" or not x.s.paused:break
			if x.s.phase=="hold":
				if not x.s.saved.is_empty():x.order("resume")
				else:x.order("back")
			elif x.s.stop=="Ближняя угроза":
				x.order("fight")
				x.order("shield")
			elif x.s.phase=="hide":x.order("resume")
			elif x.s.stop=="Нужна перевязка":x.order("aid")
			elif x.s.stop.begins_with("Предупреждение"):
				var r=x.s.reports[x.s.alert_id]
				if r.p.distance_to(x.watch.centre(x))>=27:x.order("hide")
				else:
					x.order("fight")
					x.order("shield")
		print("ms ",Time.get_ticks_msec()-start," ",x.m)
		print("truth ",x.s.truth.slice(0,12))
	quit()
