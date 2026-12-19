extends SceneTree
const X=preload("res://expedition.gd")
const D=preload("res://tests/driver.gd")

func _initialize():
	var l=X.L.new()
	var args=OS.get_cmdline_user_args()
	var out=args[0]
	var rows=[]
	for spec in args.slice(1):
		var data=spec.split("/")
		var id=int(data[0])
		var site=int(data[1])
		var plan=int(data[2])
		var kind=data[3] if data.size()>3 else "live"
		var flags={"world":kind} if kind in ["fixed","transit","none"] else {}
		if kind=="reverse":flags.reverse=true
		if kind=="vision":flags.sight=false
		if kind=="bad":flags.bad=true
		if kind=="flag":flags.call=1
		if kind=="attack":flags.policy=2
		if kind=="equal":flags.noise=6
		if kind=="low":flags.route=1
		if kind=="auto":flags.policy=1
		if kind=="rookie":flags.veterans=false
		if kind in ["recon","switch"]:flags.scout_first=true
		if kind=="sensitive":flags.sensitive=true
		if kind=="silent":flags.lamp=false
		if kind=="fixed_guard":flags.rotate=false
		if kind=="stand_ground":flags.fallback=false
		if kind=="old_posts":flags.old_posts=true
		if kind=="dark":flags.lamp=false
		if kind=="off_duty":flags.posts=false
		if kind=="full_load":flags.payload=16000
		var d=D.new()
		if kind in ["switch","withdraw","hide"]:d.response_mode=kind
		var x=X.new(id,site,plan,flags,l)
		var start=Time.get_ticks_msec()
		d.execute(x)
		var m=x.m
		var elapsed=Time.get_ticks_msec()-start
		var sample={"case":spec,"seed":id,"site":site,"plan":plan,"mode":kind,"stalled":d.stalled,
			"seconds":x.s.t,"final_site":x.s.site,"result":x.s.result,"events":d.notes,"ms":elapsed,"paths":d.reference,
			"first":d.first_message,"hp":x.people.map(func(u):return u.hp),
			"witnessed":d.warning,"expiry":x.s.t>=259200,
			"returned":x.s.result in ["Груз доставлен","Возврат без груза"],
			"settled":x.wild.packs.any(func(g):return g.occupied),
			"positions":x.people.map(func(u):return u.p),"same_field":x.land.field.seed_value}
		sample.merge(m)
		var f=FileAccess.open(out.path_join("trip-"+spec.replace("/","-")+".json"),FileAccess.WRITE)
		f.store_string(JSON.stringify({"summary":sample,"reports":x.s.feed,"reasons":x.s.truth,"tracks":x.wild.causes},"  "))
		f.close()
		print(spec," ",x.s.result," ",x.s.t,"s first ",m.first_alarm," / ",m.first_attack," meetings ",m.encounters," battles ",m.skirmishes," pause ",m.auto," wounded ",m.wounds," loss ",m.lost," g ",m.delivered," ms ",elapsed)
		if d.stalled:
			print("STALLED ",x.s.phase," ",x.s.t," ",d.notes.slice(-6)," ",x.people.map(func(u):return [u.p,u.job,u.path.size()]))
			rows.append(sample)
			continue
		rows.append(sample)
	quit(1 if rows.any(func(r):return r.stalled or r.expiry) else 0)
