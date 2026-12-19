extends SceneTree
const X=preload("res://expedition.gd")
const Driver=preload("res://tests/driver.gd")
func _initialize():
	var a=OS.get_cmdline_user_args()
	var x=X.new(a[0].to_int(),a[1].to_int(),a[2].to_int())
	var d=Driver.new()
	d.execute(x)
	print("events ",d.notes)
	print("metrics ",x.m)
	print("final ",x.s.phase," ",x.s.left," ",x.people.map(func(u):return [u.p,u.job]))
	print(x.s.reports)
	print(x.wild.packs.map(func(g):return [g.id,g.p,g.aggressive,g.state,g.path.size()]))
	for log in x.s.truth:
		print("%d | %d | %s"%log)
	quit()
