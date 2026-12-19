extends RefCounted
## Pure simulation in ground coordinates (x = east, y = south), time in seconds.
## A dead unit retains its id. The caller owns the event queue and the mining shift.

const PEOPLE = ["Радан", "Рута", "Олеш", "Тала", "Вея", "Сава"]
const HEALTH = [165., 154., 111., 99., 91., 102.]
const REACH = [2.4, 2.45, 2.05, 14., 11., 9.]
const POWER = [21., 19., 16., 21., 19., 12.]
const PERIOD = [.70, .73, .45, .90, 1.06, 1.1]
const SKILLS = [
    ["Блок", "Вызов", "Уворот"],
    ["Прикрыть", "Таран", "Уворот"],
    ["Подсечка", "Выпад", "Уворот"],
    ["Двойной", "Опутать", "Уворот"],
    ["Вспышка", "Иней", "Уворот"],
    ["Лечение", "Оберег", "Уворот"],
]
const COOLDOWN = [[5., 8.], [7., 6.], [5., 4.], [4., 7.], [6., 9.], [7., 11.]]
const DODGE_CD = 2.7
# Offsets in march coordinates. Positive y is the front of the formation.
const SLOTS = [Vector2(-1.54, .55), Vector2(1.54, .55), Vector2(0, 3.25),
               Vector2(1.65, -1.65), Vector2(-1.08, -1.57), Vector2(0, -3.2)]
const COLUMN = [1.4, 2.6, 1.0, 4.95, 3.8, 6.12]
const CONTACT = 13.5
const ENGAGE = 17.
const STEP = 1. / 30.

var heroes: Array = []
var foes: Array = []
var events: Array = []
var active: int = 0
var danger: bool = false
var worker: int = -1
var load_factor: float = 1.
var _g
var _heading = Vector2.UP
var _trail: Array = []
var _slots: Array = []
var _slots_origin := Vector2.INF
var _slots_face := Vector2.ZERO
var _shots: Array = []
var _retreat = 0.
var _cast = -1
var _ordered = -1

func setup(ground, spawn: Vector2):
    _g = ground
    heroes.clear()
    foes.clear()
    events.clear()
    _shots.clear()
    active = 0
    worker = -1
    load_factor = 1.
    _retreat = 0.
    danger = false
    _heading = Vector2.UP
    spawn = _g.nearest(spawn)
    assert(spawn.is_finite())
    _trail = [spawn]
    _slots_origin = Vector2.INF
    for i in PEOPLE.size():
        var pos = spawn if i == 0 else _slot(i, spawn)
        var h = _body(i, PEOPLE[i], pos, HEALTH[i])
        h.merge({
            "goal": Vector2.INF, "target": -1, "post": false, "posted": false,
            "ward": 0., "block": 0.,
            "speed": 5.5 if i == 2 else 5., "evade": 0., "dash": Vector2.ZERO,
        })
        heroes.append(h)

func _body(i: int, title: String, p: Vector2, hp: float) -> Dictionary:
    return {
        "id": i, "name": title, "kind": "hero", "pos": p, "face": Vector2.UP,
        "moving": false, "hp": hp, "max_hp": hp, "hit": 0., "attack": 0.,
        "wind": 0., "guard": false, "cd": [0., 0., 0.], "reload": 0.,
        "path": PackedVector2Array(), "next": 0, "dest": Vector2.INF, "replan": 0.,
    }

func spawn_pack(a: Vector2, b: Vector2, count: int, tier: int):
    a = _g.nearest(a)
    b = _g.nearest(b)
    if not a.is_finite() or not b.is_finite(): return
    tier = clampi(tier, 1, 3)
    var heading = a.direction_to(b) if a.distance_to(b) > .05 else Vector2.DOWN
    var spacing = Vector2(-heading.y, heading.x)
    for i in count:
        var heavy = tier == 3 and i == 0
        var ranged = tier >= 2 and not heavy and i == count - 1
        var at = a + spacing * (1 if i % 2 else -1) * ceilf(i * .5) * 1.5 - heading * (i * .62)
        if not _g.clear(a, at): at = a
        var title = "Матёрая борзая" if heavy else ("Звонарь" if ranged else "Борзая")
        var hp = 685. if heavy else (220. if ranged else (314. if tier == 1 else 290.))
        var f = _body(6 + foes.size(), title, at, hp)
        f.kind = "brute" if heavy else ("listener" if ranged else "hound")
        f.face = heading
        f.merge({
            "tier": tier, "home": at, "end": b + (at - a) if _g.clear(b, b + (at - a)) else b,
            "back": false, "lane": i, "linger": .16 * i, "remote": 0., "coarse": 0.,
            "speed": 3.36 if heavy else (3.15 if ranged else 4.25 + .16 * tier),
            "victim": -1, "alert": 0., "memory": Vector2.INF,
            "taunt": 0., "lure": -1, "stun": 0., "slow": 0.,
            "rage": false, "breakoff": 0., "sprint": 0., "feint": 0., "escape": Vector2.ZERO,
            "wind_to": at, "wind_radius": 1.9 if heavy else (1.6 if ranged else 1.15),
            "wind_time": .95 if heavy else (.88 if ranged else .72),
            "power": 27. if heavy else (13. if ranged else 7. + 2. * tier),
            "reach": 2.25 if heavy else (8.75 if ranged else 1.58),
        })
        foes.append(f)

func skill_names(i: int) -> Array:
    return SKILLS[i].duplicate()

func stop(i: int):
    if i < 0 or i >= heroes.size(): return
    var h = heroes[i]
    h.goal = Vector2.INF
    h.target = -1
    h.post = false
    h.posted = false
    _forget(h)

func take(i: int) -> bool:
    if i < 0 or i >= heroes.size() or heroes[i].hp <= 0. or i == worker: return false
    if i != active:
        stop(active)
        active = i
        _trail = [heroes[i].pos]
        _slots_origin = Vector2.INF
    stop(i)
    return true

func regroup():
    for h in heroes: stop(h.id)
    _retreat = 5. if danger else 0.

func order(ids: Array, goal: Vector2, target: int = -1) -> bool:
    var marked = _foe(target)
    if target >= 0:
        if marked.is_empty(): return false
        goal = marked.pos
    if not goal.is_finite(): return false
    goal = _g.nearest(goal, 4.)
    if not goal.is_finite(): return false
    var accepted = false
    for i in ids:
        if i < 0 or i >= heroes.size() or i == worker or heroes[i].hp <= 0.: continue
        var h = heroes[i]
        stop(i)
        if target >= 0:
            h.target = target
        else:
            h.goal = _slot(i, goal) if ids.size() > 1 and i != active else goal
            h.post = i != active
        accepted = true
    return accepted

func help_up(i: int) -> bool:
    if i < 0 or i >= heroes.size() or heroes[i].hp > 0.: return false
    var source = heroes[active]
    var h = heroes[i]
    if source.hp <= 0. or active == worker or not _g.ray(source.pos, h.pos): return false
    h.evade = 1.4
    _heal(h, h.max_hp * .33)
    return true

func _foe(id: int) -> Dictionary:
    if id >= 6 and id - 6 < foes.size() and foes[id - 6].hp > 0.:
        var f = foes[id - 6]
        # An order cannot track an unseen creature around a corner.
        for h in heroes:
            if h.hp > 0. and _visible(h.pos, f.pos, 21.): return f
    return {}

func _event(type: String, who: Dictionary, amount = 0., to = Vector2.INF, duration = 0., delay = 0.):
    events.append({"type": type, "id": who.id, "pos": who.pos, "amount": float(amount),
                   "to": who.pos if not to.is_finite() else to, "duration": duration,
                   "skill": _cast, "delay": delay})

func _heal(h: Dictionary, amount: float):
    amount = minf(h.max_hp - h.hp, amount)
    if amount <= 0.: return
    h.hp += amount
    _event("heal", h, amount)

func _harm(u: Dictionary, damage: float, source: Dictionary):
    if u.hp <= 0.: return
    if u.id < 6:
        if u.evade > 0.: return
        if u.guard:
            damage *= .18 if u.block > 0. else .47
            _event("block", u, damage, source.pos)
        if u.id < 2: damage *= .87
        if u.posted and u.pos.distance_to(u.goal) < 3.4: damage *= .75
    else:
        if u.alert <= 0. and u.breakoff <= 0.: _alarm(u, source)
    u.hit = 1.
    damage = minf(u.hp, roundf(damage))
    u.hp -= damage
    _event("hit", u, damage)
    if u.hp > 0.:
        if u.kind == "brute" and not u.rage and u.hp < u.max_hp * .45:
            u.rage = true
            u.speed = 4.85
            u.power = 37.
            u.reload = minf(u.reload, .45)
            u.wind_time = .73
        return
    u.wind = 0.
    u.guard = false
    u.moving = false
    if u.id >= 6:
        _event("kill", u)
    else:
        stop(u.id)
        _event("down", u)
        if u.id == active: _inherit()

func _inherit():
    # Keep control near the fallen hero. Never leave a miner as the only possible rescuer.
    var closest = -1
    var dist = INF
    for h in heroes:
        if h.hp <= 0. or h.id == worker: continue
        var d = heroes[active].pos.distance_squared_to(h.pos)
        if d < dist:
            dist = d
            closest = h.id
    if closest < 0 and worker >= 0 and heroes[worker].hp > 0.:
        closest = worker
        worker = -1
    if closest >= 0: take(closest)

# Navigation. A planned polyline is kept until its goal moves or the next segment is obstructed.
func _forget(u: Dictionary):
    u.dest = Vector2.INF
    u.next = 0
    u.path = PackedVector2Array()
    u.replan = 0.

func _walk(u: Dictionary, delta: Vector2, turn = true) -> bool:
    if delta.length_squared() < .0000001: return false
    var p = _g.move_body(u.pos, delta)
    if p.distance_squared_to(u.pos) < .00000001: return false
    if turn: u.face = u.pos.direction_to(p)
    u.moving = true
    u.pos = p
    return true

func _go(u: Dictionary, goal: Vector2, stride: float, slack = .10) -> bool:
    if u.pos.distance_to(goal) <= slack: return true
    if u.dest != goal and (u.dest.distance_to(goal) > 1.65 or u.replan <= 0.):
        u.dest = goal
        u.path = _g.path(u.pos, goal)
        u.next = 0
        u.replan = .14
    if u.next >= u.path.size():
        u.dest = Vector2.INF
        return false
    var to = u.path[u.next]
    var v = to - u.pos
    if v.length_squared() <= stride * stride:
        u.next += 1
    if not _walk(u, v.limit_length(stride)) and v.length() > .02:
        u.dest = Vector2.INF
    return u.pos.distance_to(goal) <= slack

func _vacant(p: Vector2) -> bool:
    for s in _slots:
        if s.distance_squared_to(p) < 1.28: return false
    return true

func _fallback_slot(i: int, anchor: Vector2, offset: Vector2) -> Vector2:
    # Narrow passage: walk single file along the actual track whenever possible.
    if not _trail.is_empty() and anchor.distance_to(_trail[0]) < 1.:
        var index = mini(_trail.size() - 1, roundi(COLUMN[i] / .48))
        if _vacant(_trail[index]): return _trail[index]
    # At rest or against a wall no two characters should try to stand in one spot.
    for radius in [1.48, 2.64, 3.92, 5.18]:
        for step in 16:
            var turn = ceilf(step * .5) * (1 if step % 2 else -1) * TAU / 16.
            var p = anchor + offset.normalized().rotated(turn) * radius
            if _vacant(p) and _g.clear(anchor, p): return p
    return anchor

func _slot(i: int, anchor: Vector2) -> Vector2:
    if _slots_origin == anchor and _slots_face == _heading: return _slots[i]
    _slots_origin = anchor
    _slots_face = _heading
    var side = Vector2(-_heading.y, _heading.x)
    _slots.resize(SLOTS.size())
    _slots.fill(Vector2.INF)
    _slots[active] = anchor
    for j in SLOTS.size():
        if j == active: continue
        var p = anchor + side * SLOTS[j].x + _heading * SLOTS[j].y
        if _g.clear(anchor, p): _slots[j] = p
    for j in SLOTS.size():
        if not _slots[j].is_finite():
            _slots[j] = _fallback_slot(j, anchor, side * SLOTS[j].x + _heading * SLOTS[j].y)
    return _slots[i]

func _remember(before: Vector2, now: Vector2, dt: float):
    var motion = now - before
    if motion.length_squared() > .000001:
        _heading = _heading.rotated(clampf(_heading.angle_to(motion), -7. * dt, 7. * dt))
    if now.distance_to(_trail[0]) >= .48:
        _trail.push_front(now)
        if _trail.size() > 16: _trail.pop_back()

func _separate(units: Array):
    # The worker, the player and a winding-up attacker hold their ground.
    for i in units.size():
        var u = units[i]
        if u.hp <= 0.: continue
        for j in range(i):
            var v = units[j]
            if v.hp <= 0. or u.pos.distance_squared_to(v.pos) >= 1.44: continue
            var radius = 1.17 if u.kind == "brute" or v.kind == "brute" else .93
            var d = u.pos - v.pos
            if d.length_squared() >= radius * radius: continue
            var offset = (d.normalized() if d.length_squared() > .000001 else Vector2.RIGHT.rotated(u.id)) * (radius - d.length())
            var fixed_u = u.id == worker or u.id == active or u.wind > 0.
            var fixed_v = v.id == worker or v.id == active or v.wind > 0.
            if not fixed_u: u.pos = _g.move_body(u.pos, offset * (1. if fixed_v else .5))
            if not fixed_v: v.pos = _g.move_body(v.pos, -offset * (1. if fixed_u else .5))

# Attacks and hero skills. Shots take time to reach a point, including hostile spit.
func _aim(h: Dictionary, point: Vector2) -> Vector2:
    var d = point - h.pos
    return d.normalized() if d.length_squared() > .0001 else h.face

func _visible(a: Vector2, b: Vector2, radius: float) -> bool:
    return a.distance_squared_to(b) <= radius * radius and _g.ray(a, b)

func _arrow_end(h: Dictionary, aim: Vector2, reach: float) -> Vector2:
    var face = _aim(h, aim)
    var end = h.pos + face * reach
    var best = INF
    for f in foes:
        if f.hp <= 0.: continue
        var line = f.pos - h.pos
        var along = line.dot(face)
        if along <= 0. or along > reach: continue
        var across = absf(line.cross(face))
        # A small amount of aim assist. Prefer the body on the actual ray.
        if across > .62 + .067 * along: continue
        var score = across + .036 * f.pos.distance_to(aim)
        if score < best and _g.ray(h.pos, f.pos):
            best = score
            end = f.pos
    if best == INF and not _g.ray(h.pos, end):
        var lo = 0.
        var hi = reach
        for j in 9:
            var m = (lo + hi) * .5
            if _g.ray(h.pos, h.pos + face * m): lo = m
            else: hi = m
        end = h.pos + face * lo
    return end

func _shoot(u: Dictionary, target: Vector2, damage: float, radius: float, arrow = false, snare = false, delay = 0.):
    var duration = clampf(u.pos.distance_to(target) / 27., .07, .42)
    if u.id < 6 and u.id != active and u.id != _ordered: damage *= .58
    _event("arrow" if arrow else "magic", u, damage, target, duration, delay)
    _shots.append({"origin": u.pos, "owner": u, "point": target, "life": duration + delay,
                   "damage": damage, "radius": radius, "pin": snare})

func _flight(dt: float):
    for i in range(_shots.size() - 1, -1, -1):
        var s = _shots[i]
        s.life -= dt
        if s.life > 0.: continue
        _shots.remove_at(i)
        var hostile = s.owner.id >= 6
        var targets = heroes if hostile else foes
        for u in targets:
            if u.hp > 0. and _visible(s.point, u.pos, s.radius) and _g.ray(s.origin, u.pos):
                if s.pin and not hostile:
                    u.slow = 3.2
                    _stagger(u, .72)
                _harm(u, s.damage, s.owner)

func _stagger(f: Dictionary, seconds: float):
    f.wind = 0.
    f.stun = maxf(f.stun, seconds * (.45 if f.kind == "brute" else 1.))
    f.reload = maxf(f.reload, f.stun + .18)

func _arc(h: Dictionary, reach: float, damage: float, cosine: float, stun = 0.):
    if h.id != active and h.id != _ordered: damage *= .58
    _event("slash", h, damage, h.pos + h.face * reach)
    for f in foes:
        if f.hp <= 0. or not _visible(h.pos, f.pos, reach): continue
        if h.face.dot(h.pos.direction_to(f.pos)) < cosine: continue
        if stun > 0.: _stagger(f, stun)
        _harm(f, damage, h)

func _attack(h: Dictionary, point: Vector2):
    h.face = _aim(h, point)
    if h.reload > 0. or h.evade > 0.: return
    var i = h.id
    h.attack = 1.
    # A companion divides attention between attacking and guarding its sector.
    h.reload = PERIOD[i] * (1. if i == active else 1.4)
    if i < 3:
        _arc(h, REACH[i], POWER[i], .20)
    else:
        var end = _arrow_end(h, point, REACH[i])
        _shoot(h, end, POWER[i], 1.5 if i == 4 else 1.05, i == 3)

func _ward(caster: Dictionary, reach: float, seconds: float):
    for ally in heroes:
        if ally.hp > 0. and _visible(caster.pos, ally.pos, reach):
            ally.ward = maxf(ally.ward, seconds)
            ally.guard = true
            _event("block", ally, 0., caster.pos)

func _aid_target(caster: Dictionary, point: Vector2, manual: bool) -> Dictionary:
    var best = INF
    var chosen = {}
    for h in heroes:
        if h.hp <= 0. or h.hp >= h.max_hp or not _visible(caster.pos, h.pos, 11.): continue
        var score = point.distance_to(h.pos) if manual else h.hp / h.max_hp
        if score < best:
            best = score
            chosen = h
    return chosen

func skill(slot: int, aim: Vector2, move: Vector2) -> bool:
    return skill_for(active, slot, aim, move)

# An order given on pause belongs to its recipient even after changing the active hero.
func skill_for(i: int, slot: int, aim: Vector2, move: Vector2) -> bool:
    if slot < 0 or slot > 2 or i < 0 or i >= heroes.size() or i == worker: return false
    if not aim.is_finite(): return false
    var h = heroes[i]
    if h.hp <= 0. or h.cd[slot] > 0. or h.evade > 0.: return false
    if slot == 2:
        stop(i)
        var d = move.normalized() if move.length() > .1 else _aim(h, aim)
        _dodge(h, d)
        return true
    _ordered = i
    var ok = _use(h, slot, aim)
    _ordered = -1
    return ok

func _dodge(h: Dictionary, d: Vector2):
    h.dash = d.normalized()
    h.evade = .38
    h.cd[2] = DODGE_CD
    _cast = 2
    _event("dodge", h, 0., _g.move_body(h.pos, h.dash * 3.15))
    _cast = -1

func _use(h: Dictionary, slot: int, aim: Vector2) -> bool:
    if h.cd[slot] > 0. or h.evade > 0.: return false
    _cast = slot
    var ok = _perform(h, slot, aim)
    _cast = -1
    return ok

func _perform(h: Dictionary, slot: int, aim: Vector2) -> bool:
    var i = h.id
    h.face = _aim(h, aim)
    match i * 2 + slot:
        0:
            h.guard = true
            h.block = 2.25
            _event("block", h)
        1:
            _arc(h, 3.4, 33., -1., .48)
            for f in foes:
                if f.hp > 0. and _visible(h.pos, f.pos, 8.):
                    _alarm(f, h)
                    f.taunt = 3.8
                    f.lure = i
        2:
            _ward(h, 3.8, 2.9)
        3:
            _walk(h, h.face * minf(2.4, maxf(0., aim.distance_to(h.pos) - 1.)))
            _arc(h, 2.85, 32., -.15, 1.6)
        4:
            _arc(h, 2.55, 24., -.4, 1.4)
        5:
            _walk(h, h.face * minf(3.2, maxf(0., aim.distance_to(h.pos) - 1.)))
            _arc(h, 2.3, 43., .05)
        6:
            var end = _arrow_end(h, aim, 16.)
            _shoot(h, end, 24., 1.25, true)
            # Second shaft follows through, aimed at the same spot.
            _shoot(h, end, 24., 1.25, true, false, .12)
        7:
            _shoot(h, _arrow_end(h, aim, 15.), 18., 2.2, true, true)
        8, 9:
            var point = h.pos + (aim - h.pos).limit_length(11.)
            if not _g.ray(h.pos, point): return false
            _shoot(h, point, 42. if slot == 0 else 17., 3.15 if slot == 0 else 4., false, slot == 1)
        10:
            var ally = _aid_target(h, aim, i == active or i == _ordered)
            if ally.is_empty(): return false
            _event("magic", h, 0., ally.pos, .22)
            _heal(ally, 39.)
        11:
            _ward(h, 6.5, 3.4)
    h.cd[slot] = COOLDOWN[i][slot]
    if i >= 2 or slot == 1:
        h.attack = 1.
        h.reload = maxf(h.reload, .36)
    return true

# Companions see through their own eyes. A guard may intercept a threat near a caster.
func _priority(h: Dictionary) -> Dictionary:
    var result = {}
    var best = INF
    var limit = REACH[h.id] + 3.1 if h.post else (8.4 if h.id < 3 else REACH[h.id] + 6.)
    for f in foes:
        if f.hp <= 0. or f.alert <= 0. or not _visible(h.pos, f.pos, limit): continue
        var d = h.pos.distance_to(f.pos)
        if h.post:
            if f.pos.distance_to(h.goal) > REACH[h.id] + 2.8: continue
        elif f.pos.distance_to(heroes[active].pos) > (10. if h.id < 3 else 15.): continue
        if h.id < 2 and f.victim >= 3: d -= 2.
        if f.victim == worker and worker >= 0: d -= 2.5
        if d < best:
            best = d
            result = f
    return result

func _precaution(h: Dictionary, target: Dictionary) -> bool:
    if h.id == 5:
        var ally = _aid_target(h, h.pos, false)
        if not ally.is_empty() and ally.hp < ally.max_hp * .61 and _use(h, 0, ally.pos):
            return true
        if not ally.is_empty() and ally.hp < ally.max_hp * .43 and h.cd[1] <= 0.:
            return _use(h, 1, ally.pos)
    if target.is_empty(): return false
    if target.wind > .37 and h.pos.distance_to(target.wind_to) <= target.wind_radius:
        if h.id < 2 and h.cd[0] <= 0. and not h.guard: return _use(h, 0, target.pos)
        if h.id >= 3 and not h.post and not h.guard and h.cd[2] <= 0.:
            var d = target.pos.direction_to(h.pos)
            if _g.clear(h.pos, h.pos + d * 3.2):
                _dodge(h, d)
                return true
    if h.id < 3 and h.pos.distance_to(target.pos) < 2.3:
        if h.id == 2 and target.wind > 0.: return _use(h, 0, target.pos)
        if h.id == 1 and target.victim >= 3: return _use(h, 1, target.pos)
        if h.id == 0 and target.victim >= 3: return _use(h, 1, target.pos)
    if h.id == 3 and target.kind == "brute": return _use(h, 0, target.pos)
    if h.id == 4 and h.cd[0] <= 0.:
        for f in foes:
            if f.id != target.id and f.hp > 0. and f.pos.distance_to(target.pos) <= 2.9:
                return _use(h, 0, target.pos)
    return false

func _hero(h: Dictionary, dt: float, move: Vector2, aim: Vector2, fire: bool):
    var i = h.id
    if h.hp <= 0. or i == worker: return
    if h.dash != Vector2.ZERO:
        _walk(h, h.dash * minf(dt, maxf(0., h.evade + dt - .14)) * 13.12)
        if h.evade <= .14: h.dash = Vector2.ZERO
        return
    var manual = i == active
    var stride = h.speed * dt * load_factor
    var leader = heroes[active]
    if manual and (move.length_squared() > .0001 or fire):
        if h.goal.is_finite() or h.target >= 0: stop(i)
        _walk(h, move.limit_length(1.) * stride)
        if fire: _attack(h, aim)
        return
    var target = _foe(h.target)
    if target.is_empty(): h.target = -1
    if h.goal.is_finite() and not h.posted:
        # A recorded turn can graze a wall by centimetres. Reach the actual corner
        # before consuming a breadcrumb, or the next segment may be blocked.
        if _go(h, h.goal, stride, .22 if h.post else .0005):
            if manual: stop(i)
            else: h.posted = true
        return
    if manual and target.is_empty(): return
    var follow = not manual and not h.post and target.is_empty()
    if not manual and target.is_empty() and danger: target = _priority(h)
    if not manual and danger and (_retreat <= 0. or h.post) and _precaution(h, target): return
    if not target.is_empty():
        if _visible(h.pos, target.pos, REACH[i]):
            _attack(h, target.pos)
            if not follow or (_retreat <= 0. and h.pos.distance_to(leader.pos) < 6.): return
        elif h.posted:
            if _g.clear(h.pos, target.pos) and h.pos.distance_to(h.goal) < 3.2:
                _go(h, target.pos, stride)
                return
        elif not follow or (_retreat <= 0. and h.pos.distance_to(leader.pos) < 7.):
            _go(h, target.pos, stride)
            return
    if h.posted:
        _go(h, h.goal, stride, .33)
        return
    if follow:
        var dest = _slot(i, leader.pos)
        var distance = dest.distance_to(h.pos)
        var speed = clampf(distance * 2.8, 1., 7.3)
        _go(h, dest, speed * dt * load_factor, .37)

# Patrols keep moving beyond the camera. Distant agents spend time in coarser steps.
func _patrol(f: Dictionary, dt: float):
    if f.linger > 0.:
        f.linger -= dt
        return
    if f.home.distance_to(f.end) < .75: return
    if _go(f, f.home if f.back else f.end, dt * (1.45 + .035 * (f.lane % 3)), .38):
        f.linger = 1.15 + f.lane * .31
        f.back = not f.back

func _alarm(f: Dictionary, h: Dictionary):
    f.alert = 3.2
    f.victim = h.id
    f.memory = h.pos
    danger = true

func _victim(f: Dictionary) -> Dictionary:
    var best = INF
    var choice = {}
    var reach = ENGAGE if f.alert > 0. else CONTACT
    for h in heroes:
        if h.hp <= 0. or not _visible(f.pos, h.pos, reach): continue
        if f.taunt > 0. and h.id == f.lure: return h
        var distance = f.pos.distance_to(h.pos)
        if f.kind == "hound" and f.lane % 3 != 0:
            # One runner takes the healer's side, the other presses the mage.
            var rear = 5 if f.lane % 3 == 1 else 4
            if h.id == rear: distance -= 4. + f.tier * .95
            elif h.id >= 3: distance -= 1.4
        if h.id == worker: distance -= 1.6
        if h.id == f.victim: distance -= 1.95
        if distance < best:
            best = distance
            choice = h
    return choice

func _strike(f: Dictionary):
    f.wind = 0.
    f.attack = 1.
    f.reload = 1.37 if f.kind == "hound" else (1.24 if f.rage else 2.45)
    if f.kind == "listener":
        _shoot(f, f.wind_to, f.power, f.wind_radius)
        return
    _event("slash", f, f.power, f.wind_to)
    for h in heroes:
        if h.hp <= 0. or not _visible(f.wind_to, h.pos, f.wind_radius): continue
        if _visible(f.pos, h.pos, f.reach + f.wind_radius): _harm(h, f.power, f)
    if f.kind != "hound" or f.feint > 0. or f.taunt > 0.: return
    var crowd = 0
    var center = Vector2.ZERO
    for h in heroes:
        if h.hp > 0. and _visible(f.pos, h.pos, 3.1):
            crowd += 1
            center += h.pos
    if crowd < 2: return
    # After committing to a bite, jump out of the cluster before the second pass.
    var outward = f.pos.direction_to(center / crowd) * -1.
    var tangent = .63 if (f.lane % 2) else -.63
    for turn in [tangent, -tangent, 0.]:
        var way = outward.rotated(turn)
        if _g.clear(f.pos, f.pos + way * 3.55):
            f.escape = way
            f.feint = 6.
            _event("dodge", f, 0., f.pos + way * 3.55)
            break

func _enemy(f: Dictionary, dt: float):
    f.stun = maxf(0., f.stun - dt)
    f.slow = maxf(0., f.slow - dt)
    f.taunt = maxf(0., f.taunt - dt)
    f.alert = maxf(0., f.alert - dt)
    f.feint = maxf(0., f.feint - dt)
    if f.stun > 0.: return
    if f.breakoff > 0.:
        f.breakoff -= dt
        _go(f, f.home if f.back else f.end, dt * f.speed)
        return
    if f.feint > 5.5 and f.taunt <= 0.:
        _walk(f, f.escape * 7.1 * dt, false)
        return
    if f.wind > 0.:
        f.wind += dt / f.wind_time
        if f.wind >= 1.: _strike(f)
        return
    var target = _victim(f)
    var stride = f.speed * dt * (.39 if f.slow > 0. else 1.)
    if target.is_empty():
        if f.alert > 0.:
            _go(f, f.memory, stride)
        else:
            f.victim = -1
            _patrol(f, dt)
        return
    _alarm(f, target)
    if f.pos.distance_to(target.pos) <= f.reach:
        f.sprint = 0.
        f.face = _aim(f, target.pos)
        if f.reload <= 0.:
            f.wind = .001
            f.wind_to = target.pos
        return
    f.sprint += dt
    if f.sprint > 8. or minf(f.home.distance_to(f.pos), f.end.distance_to(f.pos)) > 52.:
        # A pursuit can be broken even by a heavily laden party.
        f.sprint = 0.
        f.breakoff = 3.5
        f.victim = -1
        f.alert = 0.
        return
    var goal = target.pos
    # Second and third hounds split off in open terrain, but fall into line at a bottleneck.
    if f.kind == "hound" and f.lane % 3 != 0 and f.taunt <= 0. and f.pos.distance_to(goal) > 4.:
        var across = f.pos.direction_to(goal).rotated(PI * .5)
        var flank = goal + across * (1.85 if f.lane % 3 == 1 else -1.85)
        if _g.clear(f.pos, flank): goal = flank
    _go(f, goal, stride)

func _age(u: Dictionary, dt: float):
    u.moving = false
    u.attack = maxf(0., u.attack - dt / .38)
    u.hit = maxf(0., u.hit - dt / .19)
    u.reload = maxf(0., u.reload - dt)
    u.replan = maxf(0., u.replan - dt)
    if u.id < 6:
        u.ward = maxf(0., u.ward - dt)
        u.block = maxf(0., u.block - dt)
        u.guard = u.block > 0. or u.ward > 0.
        u.evade = maxf(0., u.evade - dt)
        for k in 3: u.cd[k] = maxf(0., u.cd[k] - dt)

func tick(dt: float, move: Vector2, aim: Vector2, fire: bool):
    if dt <= 0. or heroes.is_empty(): return
    if not aim.is_finite(): aim = heroes[active].pos + heroes[active].face
    var count = maxi(1, ceili(dt / STEP))
    for j in count:
        _advance(dt / count, move, aim, fire)

func _advance(dt: float, move: Vector2, aim: Vector2, fire: bool):
    _retreat = maxf(0., _retreat - dt)
    var local = []
    for h in heroes:
        _age(h, dt)
        if h.hp > 0.: local.append(h)
    if local.is_empty():
        danger = false
        return
    if heroes[active].hp <= 0.: _inherit()
    _flight(dt)
    var leader = heroes[active]
    var before = leader.pos
    _hero(leader, dt, move, aim, fire)
    _remember(before, leader.pos, dt)
    for h in heroes:
        if h.id != active: _hero(h, dt, move, aim, fire)
    danger = false
    for f in foes:
        if f.hp <= 0.:
            # Give the view one short fall animation, then retire the body.
            f.hit = maxf(0., f.hit - dt / .52)
            continue
        if f.alert <= 0. and f.wind <= 0. and f.stun <= 0.:
            f.remote -= dt
            if f.remote > 0.:
                f.coarse += dt
                continue
            var near = false
            for h in heroes:
                if h.hp > 0. and f.pos.distance_squared_to(h.pos) < 28. * 28.:
                    near = true
                    break
            if not near:
                f.remote = .42 + (f.id % 9) * .029
                _age(f, dt + f.coarse)
                _patrol(f, dt + f.coarse)
                f.coarse = 0.
                continue
            f.coarse = 0.
        _age(f, dt)
        _enemy(f, dt)
        local.append(f)
        if f.alert > 0. or f.wind > 0.: danger = true
    _separate(local)
