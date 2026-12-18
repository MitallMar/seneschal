extends RefCounted
const Trail=preload("res://party/trail.gd")
const GAP:=2.2
const SPEED:=3.85
const VIS_STEP:=.195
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
	var prev_vis:=Vector2.ZERO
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
		# Interpolate from the original endpoint to avoid accumulating float drift.
		var length:=dt*speed
		var prev:=pos
		if not orders.is_empty():
			var order:Dictionary=orders[0]
			var path:PackedVector2Array=order.path
			while length>0. and order.next<path.size():
				var i:int=order.next
				var origin:Vector2=order.start if i==0 else path[i-1]
				var segment:=origin.distance_to(path[i])
				var progress:float=order.get("progress",0.)
				var remain:=maxf(0.,segment-progress)
				order.left=maxf(0.,order.left-minf(length,remain))
				if length<remain:
					order.progress=progress+length
					pos=origin.lerp(path[i],order.progress/segment)
					break
				pos=path[i]
				length-=remain
				order.next+=1
				order.progress=0.
			if order.next==path.size(): orders.pop_front()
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
	for w in squad:
		# Remember the last rendered point before the logical step.
		w.prev_vis = w.pos + w.offset
		w.step(dt,speeds[w.index])
	_separate(dt)
	for w in squad: w.pose(trail,elapsed)

# Crossing offsets are cosmetic, bounded to known walkable ground.
func _separate(dt:float):
	var bias:Array[Vector2] = [Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]
	for i in 3:
		var a:Walker = squad[i]
		for j in range(i+1,3):
			var b:Walker = squad[j]
			var d:Vector2 = a.pos-b.pos
			var key:int = i*3+j
			if d.length() > 1.55:
				passing.erase(key)
				continue
			if a.orders.is_empty() and b.orders.is_empty():
				passing.erase(key)
				continue
			if not passing.has(key):
				passing[key] = _sep_axis(a,b,key)
			var axis:Vector2 = passing[key]
			var push:Vector2 = axis*maxf(0.,1.02-absf(axis.dot(d)))*smoothstep(1.55,.9,d.length())
			var share:float = .0
			if not a.orders.is_empty():
				share = 1. if b.orders.is_empty() else .5
			bias[i] += push*share
			bias[j] -= push*(1.-share)
	for wi in 3:
		var w:Walker = squad[wi]
		var lateral:Vector2 = bias[wi].limit_length(.88)
		if lateral.length_squared() > .000001:
			lateral = _clear_bias(w,lateral,dt)
		var desired:Vector2 = w.offset.move_toward(lateral,dt*5.)
		w.offset = _settle(w,desired)
	var safe:float = .80
	var goal:float = safe+.0005
	var apart:bool = true
	for i in 3:
		var a:Walker = squad[i]
		for j in range(i+1,3):
			var b:Walker = squad[j]
			if (a.pos+a.offset).distance_squared_to(b.pos+b.offset) < safe*safe:
				apart = false
				break
		if not apart: break
	if apart: return
	var relaxed:bool = false
	for _it in 16:
		if _it == 8 and not relaxed:
			relaxed = true
			goal = .736
		var changed:bool = false
		for i in 3:
			var a:Walker = squad[i]
			for j in range(i+1,3):
				var b:Walker = squad[j]
				if _project_pair(a,b,i*3+j,goal): changed = true
		if not changed:
			if relaxed: break
			relaxed = true
			goal = .736

# Keep a walker's visual point walkable while limiting its frame-to-frame travel.
func _ahead_positions(w:Walker,dt:float,count:int)->PackedVector2Array:
	var pts:=PackedVector2Array()
	pts.append(w.pos)
	if w.orders.is_empty(): return pts
	var order:Dictionary=w.orders[0]
	var path:PackedVector2Array=order.path
	var idx:int=order.next
	var cur:Vector2=w.pos
	var stride:float=SPEED*dt
	for _k in count:
		var left:float=stride
		while left>0. and idx<path.size():
			var target:Vector2=path[idx]
			var seg:float=cur.distance_to(target)
			if left<seg:
				cur=cur.move_toward(target,left)
				left=0.
			else:
				cur=target
				left-=seg
				idx+=1
		pts.append(cur)
		if idx>=path.size(): break
	return pts

func _bias_ok(off:Vector2,pts:PackedVector2Array)->bool:
	for p in pts:
		if not trail.free_at(p+off) or not trail.clear(p,p+off): return false
	return true

# Shrink lateral bias early when it would cross a wall or a narrow turn ahead.
func _clear_bias(w:Walker,bias:Vector2,dt:float)->Vector2:
	var pts:PackedVector2Array=_ahead_positions(w,dt,8)
	if _bias_ok(bias,pts): return bias
	var lo:float=0.
	var hi:float=1.
	for _i in 7:
		var mid:float=(lo+hi)*.5
		if _bias_ok(bias*mid,pts): lo=mid
		else: hi=mid
	return bias*(lo*.9)

func _settle(w:Walker,desired:Vector2)->Vector2:
	if _offset_ok(w,desired): return desired
	var center:Vector2 = w.prev_vis - w.pos
	var best:=Vector2.ZERO
	var found:=false
	var diff:Vector2 = desired - center
	var span:float = diff.length()
	if span > VIS_STEP:
		var clamped:Vector2 = center + diff*(VIS_STEP/span)
		if _offset_ok(w,clamped): return clamped
	if _offset_ok(w,w.offset):
		best = w.offset
		found = true
	# Slide toward the logical point first: it is always walkable and close to the old view.
	for k in range(1,17):
		var line_off:Vector2 = center*(1.-float(k)/16.)
		if _offset_ok(w,line_off):
			if not found or desired.distance_squared_to(line_off) < desired.distance_squared_to(best):
				best = line_off
				found = true
			break
	# Local ring search around the previous visual point within the travel budget.
	var radii:Array[float] = [VIS_STEP,VIS_STEP*.8,VIS_STEP*.6,VIS_STEP*.4,VIS_STEP*.2]
	for r in radii:
		for d in 16:
			var ring_off:Vector2 = center + Vector2.RIGHT.rotated(float(d)*TAU/16.)*r
			if not _offset_ok(w,ring_off): continue
			if not found or desired.distance_squared_to(ring_off) < desired.distance_squared_to(best):
				best = ring_off
				found = true
	if found: return best
	# No budget-feasible point: keep the walker on free ground rather than jump blindly.
	var fallback:Vector2 = w.offset
	while fallback.length_squared() > .000001 and not _plain_ok(w,fallback):
		fallback *= .8
	if not _plain_ok(w,fallback): fallback = Vector2.ZERO
	return fallback

func _sep_axis(a:Walker,b:Walker,key:int)->Vector2:
	var ld:Vector2 = a.pos-b.pos
	var diff:Vector2 = _direction(a)-_direction(b)
	var n:Vector2
	if diff.length_squared() > .000001:
		n = diff.orthogonal().normalized()
		if ld.length_squared() > .000001 and n.dot(ld) < 0.: n = -n
	elif ld.length_squared() > .000001:
		n = ld.normalized()
	else:
		var dir:Vector2 = _direction(a)
		if dir.length_squared() < .000001: dir = _direction(b)
		if dir.length_squared() > .000001:
			n = dir.orthogonal().normalized()
		else:
			n = Vector2(1.,0.).rotated(float(key)*2.0943951)
	if n.length_squared() < .5: n = Vector2(1.,0.)
	return n

func _offset_ok(w:Walker,off:Vector2)->bool:
	var p:Vector2 = w.pos+off
	if p.distance_squared_to(w.prev_vis) > VIS_STEP*VIS_STEP+.000001: return false
	return _plain_ok(w,off)

func _plain_ok(w:Walker,off:Vector2)->bool:
	if off.length_squared() > 1.02*1.02+.000001: return false
	var p:Vector2 = w.pos+off
	return trail.free_at(p) and trail.clear(w.pos,p)

func _project_pair(a:Walker,b:Walker,key:int,goal:float)->bool:
	var d:Vector2 = (a.pos+a.offset)-(b.pos+b.offset)
	var dist:float = d.length()
	if dist >= goal-.0001: return false
	var n:Vector2
	if dist > .0001:
		n = d/dist
	elif passing.has(key):
		n = passing[key]
		if n.length_squared() < .5: n = _sep_axis(a,b,key)
		else: n = n.normalized()
	else:
		n = _sep_axis(a,b,key)
	var am:bool = not a.orders.is_empty()
	var bm:bool = not b.orders.is_empty()
	var primary:float = .0
	if am: primary = 1. if not bm else .5
	var shares:Array[float] = [primary]
	var extra:Array[float] = [1.-primary,.5,.25,.75,1.,0.,.125,.375,.625,.875]
	for s in extra:
		var sf:float = s
		if not shares.has(sf): shares.append(sf)
	var t:Vector2 = n.orthogonal()
	if passing.has(key):
		var ax:Vector2 = passing[key]
		if t.dot(ax) < 0.: t = -t
	var dirs:Array[Vector2] = [n,n.rotated(PI/8),n.rotated(-PI/8),n.rotated(PI/4),n.rotated(-PI/4),n.rotated(PI/3),n.rotated(-PI/3),t,-t]
	if passing.has(key):
		var ax2:Vector2 = passing[key]
		if ax2.length_squared() > .5:
			ax2 = ax2.normalized()
			if ax2.dot(n) > .05 and ax2.distance_squared_to(n) > .0001:
				dirs.append(ax2)
	var targets:Array[float] = [goal]
	if goal > .723: targets.append(.722)
	for target in targets:
		for dir in dirs:
			for share in shares:
				var c:float = dir.dot(n)
				var s2:float = maxf(0.,1.-c*c)
				var q:float = target*target-dist*dist*s2
				if q <= 0.: continue
				var m:float = sqrt(q)-dist*c
				if m <= 0.: continue
				var oa:Vector2 = a.offset+dir*(m*share)
				var ob:Vector2 = b.offset-dir*(m*(1.-share))
				if not _offset_ok(a,oa) or not _offset_ok(b,ob): continue
				var nd:Vector2 = (a.pos+oa)-(b.pos+ob)
				if nd.length_squared() < target*target-.0001: continue
				a.offset = oa
				b.offset = ob
				return true
	return false

func _direction(w:Walker)->Vector2:
	if w.orders.is_empty(): return Vector2.ZERO
	var o:Dictionary=w.orders[0]
	return w.pos.direction_to(o.path[o.next])
