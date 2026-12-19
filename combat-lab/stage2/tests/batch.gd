extends SceneTree
const X=preload("res://expedition.gd")
const Driver=preload("res://tests/driver.gd")
const MODES={
	"live":{},"transit":{"world":"transit"},"equal":{"noise":6},"fixed":{"world":"fixed"},"none":{"world":"none"},
	"poor":{"bad":true},"blind":{"posts":false},"no_swap":{"rotate":false},"recon":{"scout_first":true},
	"low":{"route":1},"rookie":{"veterans":false},"flag":{"call":1},"dark":{"lamp":false}
}
func _initialize():
	var l=X.L.new()
	var args=OS.get_cmdline_user_args()
	var file=FileAccess.open(args[0],FileAccess.WRITE)
	var total=0
	var stalled=0
	var start=Time.get_ticks_msec()
	for spec in args.slice(1):
		var data=spec.split("/")
		var mode=data[0]
		var site=int(data[1])
		var plan=int(data[2])
		var seed_value=int(data[3])
		var x=X.new(seed_value,site,plan,MODES[mode],l)
		var d=Driver.new()
		var t0=Time.get_ticks_msec()
		d.execute(x,data[4]=="day")
		var elapsed=Time.get_ticks_msec()-t0
		if d.stalled:stalled+=1
		var m=x.m.duplicate()
		m.merge({"mode":mode,"site":site,"plan":plan,"seed":seed_value,"duration":data[4],
			"seconds":x.s.t,"result":x.s.result,"warning":d.warning,"first":d.first_message,
			"stalled":d.stalled,"ms":elapsed,"hp":x.people.map(func(u):return u.hp),
			"since":d.notes.slice(0,20),"paths":d.reference})
		file.store_line(JSON.stringify(m))
		file.flush()
		total+=1
	print("N=",total," STALLED=",stalled," MS=",Time.get_ticks_msec()-start)
	file.close()
	quit(1 if stalled else 0)
