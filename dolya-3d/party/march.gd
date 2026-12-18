extends RefCounted
const Trail=preload("res://party/trail.gd")
const GAP:=2.2
const SPEED:=3.85
var trail:Trail
var squad:=[]
var paused:=false
var sequence:=0
var passing:={}
var elapsed:=0.

class Walker:
	var model:Node3D
	var proxy:Node3D
	var index:int
	var pos:Vector2
	var offset:=Vector2.ZERO
	var orders:Array[Dictionary]=[]
	var coat:Node3D
	var limbs:=[]
	var starts:=[]
	var phase:=0.
	var gait:=0.
	var travelled:=0.
	var parts:=[]
	var mirrors:=[]

	func _init(id:int,actor:Node3D,mask:Node3D):
		model=actor
		proxy=mask
		index=id
		pos=Vector2(actor.position.x,actor.position.z)
		coat=model.find_child("Coat*",true,false)
		for suffix in ["West","East"]:
			limbs.append([model.find_child("Hip"+suffix+"*",true,false),model.find_child("Boot"+suffix+"*",true,false),model.find_child("Sleeve"+suffix+"*",true,false)])
			starts.append(limbs[-1][1].position)
			parts.append_array(limbs[-1])
		parts.append(coat)
		for part in parts: mirrors.append(mask.get_node(model.get_path_to(part)))

	func start(append:bool)->Vector2:
		return orders.back().goal if append and not orders.is_empty() else pos

	func step(dt:float,speed:float):
		var length:=dt*speed
		var prev:=pos
		if not orders.is_empty():
			var order:Dictionary=orders[0]
			while length>0 and order.next<order.path.size():
				var p:Vector2=order.path[order.next]
				var d:=pos.distance_to(p)
				pos=pos.move_toward(p,length)
				order.left-=minf(d,length)
				if length<d: break
				order.next+=1
				length-=d
			if order.next==order.path.size(): orders.pop_front()
		var walked:=prev.distance_to(pos)
		if walked>.0001:
			var dir:=pos-prev
			model.rotation.y=lerp_angle(model.rotation.y,atan2(dir.x,dir.y),1.-exp(-dt*15.))
			travelled+=walked
			phase+=walked*4.8
		gait=move_toward(gait,1. if walked>.0001 else 0.,dt*8.)

	func pose(trail:Trail,t:float):
		model.position=trail.floor_at(pos+offset)
		animate(t)
		proxy.transform=model.transform
		for i in parts.size(): mirrors[i].transform=parts[i].transform

	func animate(t:float) -> void:
		var idle:=sin(2.42*t+index*2.7)*(1-gait)
		var wave:=sin(phase)*gait
		coat.position.y=.948+.015*idle+.048*absf(wave)
		coat.rotation.y=wave*.077
		coat.rotation.x=.066*gait
		for i in 2:
			var s:=1.0 if i==0 else -1.0
			var knee:=maxf(0.0,cos(phase)*s)*gait
			var theta:=s*wave*.56+.24*knee
			var hip:Node3D=limbs[i][0]
			var boot:Node3D=limbs[i][1]
			var arm:Node3D=limbs[i][2]
			hip.rotation.x=-theta
			var d:Vector3=starts[i]-hip.position
			boot.position=hip.position+d.rotated(Vector3.RIGHT,-theta)
			boot.rotation.x=-theta+.68*knee
			arm.position.y=1.259+.037*absf(wave)+.011*idle
			arm.rotation.x=wave*s*(.21 if i==0 or index==2 else .348)+idle*.035

func setup(party):
	trail=party.sight.trail
	for i in 3: squad.append(Walker.new(i,party.actors[i],party.proxies[i]))

func stop(ids:Array):
	for i in ids: squad[i].orders.clear()

# Compute all orders first. One unreachable member leaves the old queues intact.
func issue(ids:Array,target:Vector2,append:bool)->String:
	if not trail.known(target): return "Здесь ещё не были"
	if not trail.free_at(target): return "Выберите свободное место на тропе"
	var end:=Trail.point(Trail.cell(target))
	var pending:=[]
	for i in ids:
		var w:Walker=squad[i]
		var first:=w.start(append)
		var path:=trail.path(first,end)
		if path.is_empty(): return "Нет пути по разведанной земле"
		pending.append({"id":i,"start":first,"path":path,"left":_length(first,path)})
	pending.sort_custom(func(a,b): return a.left<b.left)
	var reserved:=PackedVector2Array()
	for rank in pending.size():
		var order:Dictionary=pending[rank]
		var first:Vector2=order.start
		var path:PackedVector2Array=order.path
		if rank>0:
			# Use the same bends as the vanguard once the paths meet.
			var lead:Dictionary=pending[0]
			for j in lead.path.size():
				if trail.clear(first,lead.path[j]):
					path=lead.path.slice(j)
					break
			var back:=rank*GAP
			while not path.is_empty():
				var a:Vector2=path[-2] if path.size()>1 else first
				var last:=path[-1]
				if last.distance_to(a)>back:
					path[-1]=last.move_toward(a,back)
					break
				back-=last.distance_to(a)
				path.remove_at(path.size()-1)
			if path.is_empty(): path.append(first)
		var dest:=path[-1]
		if not _available(dest,reserved,ids):
			# A short order, a tight turn or an occupied destination.
			var best:=INF
			var alternate:=PackedVector2Array()
			for y in range(-4,5):
				for x in range(-4,5):
					var p:=Trail.point(Trail.cell(dest)+Vector2i(x,y))
					var score:=p.distance_to(dest)+.15*p.distance_to(first)
					if score>=best or not trail.free_at(p) or not _available(p,reserved,ids): continue
					var candidate:=trail.path(first,p)
					if candidate.is_empty(): continue
					best=score
					alternate=candidate
			if alternate.is_empty(): return "Нет места для построения"
			path=alternate
		reserved.append(path[-1])
		order.path=path
		order.goal=path[-1]
		order.left=_length(first,path)
		order.next=0
		order.batch=sequence
		order.rank=rank
	if not append: stop(ids)
	for order in pending: squad[order.id].orders.append(order)
	sequence+=1
	return ""

func _available(p:Vector2,reserved:PackedVector2Array,ids:Array)->bool:
	for other in reserved:
		if p.distance_to(other)<1.55: return false
	for w in squad:
		if not w.index in ids and p.distance_to(w.start(true))<1.12: return false
	return true

func _length(a:Vector2,path:PackedVector2Array)->float:
	var sum:=0.
	for p in path:
		sum+=a.distance_to(p)
		a=p
	return sum

func moving()->bool:
	for w in squad:
		if not w.orders.is_empty(): return true
	return false

func advance(dt:float):
	if paused: return
	elapsed+=dt
	var speeds:=[SPEED,SPEED,SPEED]
	# Close ranks gradually. Let a lagging companion catch up after a longer detour.
	for w in squad:
		if w.orders.is_empty(): continue
		var order:Dictionary=w.orders[0]
		for peer in squad:
			if peer.orders.is_empty(): continue
			var other:Dictionary=peer.orders[0]
			if other.batch!=order.batch: continue
			var lag:float=other.left-order.left
			if lag>0.: speeds[w.index]=minf(speeds[w.index],maxf(1.45,SPEED-lag*1.1))
	for w in squad: w.step(dt,speeds[w.index])
	_separate(dt)
	for w in squad: w.pose(trail,elapsed)

# Crossing offsets are cosmetic, bounded to known walkable ground.
func _separate(dt:float):
	var bias:=[Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]
	for i in 3:
		for j in range(i+1,3):
			var a:Walker=squad[i]
			var b:Walker=squad[j]
			var d:=a.pos-b.pos
			var key:=i*3+j
			if d.length()>1.55:
				passing.erase(key)
				continue
			if not passing.has(key):
				var side:=(_direction(a)-_direction(b)).orthogonal().normalized()
				if side.is_zero_approx(): side=d.normalized()
				if side.dot(d)<0: side=-side
				passing[key]=side
			var axis:Vector2=passing[key]
			var push:=axis*maxf(0.,1.02-absf(axis.dot(d)))*smoothstep(1.55,.9,d.length())
			var share:=.0 if a.orders.is_empty() else (1. if b.orders.is_empty() else .5)
			bias[i]+=push*share
			bias[j]-=push*(1.-share)
	for w in squad:
		var offset:Vector2=w.offset.move_toward(bias[w.index].limit_length(.88),dt*5.)
		while offset.length()>.01 and (not trail.free_at(w.pos+offset) or not trail.clear(w.pos,w.pos+offset)):
			offset*=.65
		w.offset=offset if offset.length()>.01 else Vector2.ZERO

func _direction(w:Walker)->Vector2:
	if w.orders.is_empty(): return Vector2.ZERO
	var o:Dictionary=w.orders[0]
	return w.pos.direction_to(o.path[o.next])
