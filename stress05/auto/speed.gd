extends RefCounted

func run(m, targets: Array, split: bool, dt: float) -> Dictionary:
	var reason: String = ""
	if split:
		for i in 3:
			var target: Vector2 = targets[i]
			reason = m.issue([i], target, false)
			if reason != "":
				return {"reject": reason}
	else:
		var target: Vector2 = targets[0]
		reason = m.issue([0, 1, 2], target, false)
		if reason != "":
			return {"reject": reason}

	var squad: Array = m.squad
	var goals: Array[Vector2] = []
	var starts: Array[Vector2] = []
	var planned: Array[float] = []
	for i in 3:
		var w: Variant = squad[i]
		var order: Dictionary = w.orders.back()
		var goal: Vector2 = order.goal
		var length: float = order.left
		var start: Vector2 = w.pos
		goals.append(goal)
		starts.append(start)
		planned.append(length)

	var samples: Array = []
	var initial: Array = _visuals(squad)
	samples.append(initial)
	var init_stats: Vector2 = _pair_stats(initial)
	var minsep: float = init_stats.x
	var spread: float = init_stats.y
	var seconds: float = 0.0
	var close_s: float = 0.0
	var unsafe_ticks: int = 0
	var ticks: int = 0
	var timeout: bool = false
	var jump:=0.
	var at:=0
	var who:=0
	var before=initial
	var next_sample: float = 5.0
	var last_sample_tick: int = 0

	while ticks < 120000 and m.moving():
		m.advance(dt)
		ticks += 1
		seconds += dt
		var vis: Array = _visuals(squad)
		for n in 3:
			if before[n].distance_to(vis[n])>jump:
				jump=before[n].distance_to(vis[n])
				at=ticks
				who=n
		before=vis
		var visuals_ok: bool = true
		var unsafe: bool = false
		for k in 3:
			var w: Variant = squad[k]
			var mp: Vector3 = w.model.position
			if not _finite3(mp):
				unsafe = true
			var v: Vector2 = vis[k]
			if not _finite2(v):
				visuals_ok = false
				unsafe = true
			else:
				var is_free: bool = m.trail.free_at(v)
				if not is_free:
					unsafe = true
		if unsafe:
			unsafe_ticks += 1
		if visuals_ok:
			var stats: Vector2 = _pair_stats(vis)
			var tick_min: float = stats.x
			var tick_max: float = stats.y
			if tick_min < minsep:
				minsep = tick_min
			if tick_min < 0.72:
				close_s += dt
			if tick_max > spread:
				spread = tick_max
		else:
			minsep = 0.0
		if seconds + 0.000001 >= next_sample:
			samples.append(vis)
			last_sample_tick = ticks
			while next_sample <= seconds + 0.000001:
				next_sample += 5.0

	timeout = m.moving()
	if last_sample_tick != ticks:
		samples.append(_visuals(squad))

	var goal_error: float = 0.0
	for i in 3:
		var w: Variant = squad[i]
		var pos: Vector2 = w.pos
		var err: float = pos.distance_to(goals[i])
		if not is_finite(err):
			goal_error = 1000000000.0
		elif err > goal_error:
			goal_error = err

	var distance: float = 0.0
	for i in 3:
		distance += planned[i]

	var ratio: float = 0.0
	for i in 3:
		var straight: float = starts[i].distance_to(goals[i])
		if is_finite(straight) and straight > 3.0:
			var p: float = planned[i]
			if is_finite(p):
				var r: float = p / straight
				if is_finite(r) and r > ratio:
					ratio = r

	return {
		"jump":jump,"at":at,"who":who,"seconds": _safe(seconds),
		"minsep": _safe(minsep),
		"close_s": _safe(close_s),
		"unsafe_ticks": unsafe_ticks,
		"timeout": timeout,
		"goal_error": _safe(goal_error, 1000000000.0),
		"distance": _safe(distance),
		"ratio": _safe(ratio),
		"spread": _safe(spread),
		"samples": samples
	}

func _visuals(squad: Array) -> Array:
	var out: Array = []
	for i in 3:
		var w: Variant = squad[i]
		var pos: Vector2 = w.pos
		var off: Vector2 = w.offset
		out.append(pos + off)
	return out

func _pair_stats(vis: Array) -> Vector2:
	var a: Vector2 = vis[0]
	var b: Vector2 = vis[1]
	var c: Vector2 = vis[2]
	var d0: float = a.distance_to(b)
	var d1: float = a.distance_to(c)
	var d2: float = b.distance_to(c)
	if not (is_finite(d0) and is_finite(d1) and is_finite(d2)):
		return Vector2(0.0, 0.0)
	return Vector2(minf(d0, minf(d1, d2)), maxf(d0, maxf(d1, d2)))

func _finite2(v: Vector2) -> bool:
	return is_finite(v.x) and is_finite(v.y)

func _finite3(v: Vector3) -> bool:
	return is_finite(v.x) and is_finite(v.y) and is_finite(v.z)

func _safe(v: float, fallback: float = 0.0) -> float:
	return v if is_finite(v) else fallback
