extends "res://tests/party.gd"

func run():
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	var f=scene.finds
	var march=scene.party.march
	var trail=f.trail
	var mask:PackedByteArray=trail.blocked.duplicate()
	var flood:=PackedInt32Array([f._id(f.Trail.cell(march.squad[0].pos))])
	mask[flood[0]]=2
	var idx:=0
	while idx<flood.size():
		var at:=flood[idx]
		for step in [1,-1,600,-600]:
			if mask[at+step]==0:
				mask[at+step]=2
				flood.append(at+step)
		idx+=1
	var reachable:=0
	for s in f.sites:
		var id:int=f._id(f.Trail.cell(s.p))
		if mask[id+1]==2: reachable+=1
		check(mask[id]==1,"no crossing outcrop")
	print("Reachable ",reachable," / ",f.sites.size())
	check(reachable==f.sites.size(),"all sites reachable")
	for i in 12:
		var s=f.sites[i]
		print(i," type ",s.kind," ",s.p," ",s.seen," ",s.known," ",f.display.anchor(s))
	var a=f.sites[0]
	check(not a.known and a.seen,"player can see first")
	f.policy=0
	f._scan(true)
	check(not a.known,"ignore")
	f.policy=1
	f._scan(true)
	check(a.known and a.who==1,"scout reports")
	f.advance(10.2)
	check(not f.display.marked(a) and a.known,"expires without repeats")
	f.display.alt=true
	check(f.display.marked(a),"recall")
	f.display.alt=false
	check(march.issue([0],Vector2(250,138),false)=="","route")
	f.policy=3
	a.known=false
	f._scan(true)
	check(march.paused and march.moving(),"automatic pause keeps orders")
	scene._pause()
	f.policy=2
	a.known=false
	f._scan(true)
	check(not march.moving() and not march.paused,"halt clears route")
	f.policy=1
	f.choose(a)
	f.begin()
	check(not f.job.is_empty(),"approach")
	f.cancel()
	check(f.job.is_empty() and not a.checked and not march.moving(),"cancel approach")
	a.checked=true
	f.pickaxe=false
	f.begin()
	check(f.job.is_empty(),"pickaxe required")
	var shard:Dictionary=f.sites.filter(func(s): return s.kind==3)[0]
	shard.checked=true
	f.choose(shard)
	f.begin()
	check(not f.job.is_empty(),"shards without tools")
	f.cancel()
	f.pickaxe=true
	check(f.bag.add("A",1,75,560,5)==5 and f.bag.add("A",1,75,560,5)==3,"stack and partial")
	check(f.bag.rows.size()==1 and f.bag.add("B",2,30,160,2)==2,"exact fill")
	check(f.bag.mass()==4800 and f.bag.add("B",2,30,160,1)==0,"no overload")
	f.bag.drop(-1)
	f.bag.drop(1)
	f.bag.drop(1)
	check(f.bag.mass()==4480 and f.bag.rows.size()==1,"drop and remove")
	f.choose(a)
	f.begin()
	check(f.job.is_empty() and a.left==6,"full bag does not deplete")
	f.bag.drop(0)
	f.begin()
	for i in 180:
		march.advance(.05)
		f.advance(.05)
	check(a.left==5 and f.bag.mass()==4480 and f.bag.rows[-1].quality==3,"partial extraction")
	f.bag.rows.clear()
	f.choose(a)
	f.actor=2
	f.begin()
	check(not f.job.is_empty() and f.job.total==8.,"mage duration")
	check(march.issue([1],Vector2(250,138),false)=="","independent scout")
	var old:Vector2=march.squad[1].pos
	for i in 30:
		march.advance(.05)
		f.advance(.05)
	check(not f.job.is_empty() and old.distance_to(march.squad[1].pos)>1.,"scout walks during work")
	for i in 220:
		march.advance(.05)
		f.advance(.05)
	check(f.bag.rows.size()==1 and f.bag.rows[0].quality==1 and f.bag.rows[0].count==2,"mage yield")
	print("PROSPECT failures=",failures)
	quit(int(failures>0))
