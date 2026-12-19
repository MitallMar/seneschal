extends SceneTree
# Launch with --headless --audio-driver Dummy --script res://tests/battle_check.gd.
const Battle = preload("res://battle.gd")
const Ground = preload("res://ground.gd")
const DT = 1. / 30.
var g = Ground.new()
var b = Battle.new()
var failures = 0
var checks = 0
var base: Vector2
var lost = 0
var kills = 0
var wounds = 0
var blocked = 0
var direct_hits = 0

func expect(ok, label):
    checks += 1
    if ok: return
    if failures < 10: print("FAIL ", label)
    failures += 1

func validate():
    for u in b.heroes + b.foes:
        expect(g.open(u.pos), ["off ground", u.id, u.pos])
        expect(u.hp >= 0. and u.hp <= u.max_hp, ["hp", u.id])
        expect(not u.moving or u.hp > 0., ["corpse walked",u.id])
        expect(u.face.is_normalized(), ["face", u.id, u.face])

func step(move = Vector2.ZERO, aim = base, fire = false):
    b.tick(DT, move, aim, fire)
    for event in b.events:
        match event.type:
            "kill": kills += 1
            "down": lost += 1
            "hit":
                if event.id < 6: wounds += 1
                else: direct_hits += 1
            "block": blocked += 1
        expect(event.pos.is_finite() and event.to.is_finite(), "event coordinates")
    b.events.clear()

func motion():
    b.setup(g, base)
    for i in 6:
        expect(b.take(i), "take %d" % i)
        var h = b.heroes[i]
        var old = h.pos
        step(Vector2.RIGHT)
        expect(absf(h.pos.distance_to(old) - DT * h.speed) < .003, "WASD")
        step(Vector2.ZERO, old, true)
        expect(h.attack > 0., "basic attack")
        expect(b.skill_names(i).size() == 3, "skill count")
        if i == 5: b.heroes[2].hp -= 12.
        expect(b.skill(0, h.pos, Vector2.ZERO), "Q")
        expect(not b.skill(0, h.pos, Vector2.ZERO), "Q on cooldown")
        expect(b.skill(1, h.pos, Vector2.ZERO), "E")
        expect(b.skill(2, h.pos + Vector2.UP, Vector2.ZERO), "dodge")
        old = h.pos
        for j in 15: step()
        expect(h.pos.distance_to(old) > 2.9, ["dodge distance", h.pos, old])
    validate()
    b.setup(g, base)
    var miner = b.heroes[3]
    b.worker = 3
    var frozen = miner.pos
    expect(not b.take(3), "miner control")
    var post = base + Vector2.RIGHT * 4.
    b.order([1], post)
    b.order([0], base + Vector2.DOWN * 5.)
    for j in 90: step()
    expect(b.heroes[0].goal == Vector2.INF and b.heroes[0].pos.distance_to(base + Vector2.DOWN * 5.) < .15, "arrival")
    expect(b.heroes[1].post and b.heroes[1].pos.distance_to(post) < .4, "hold post")
    expect(miner.pos == frozen and not miner.moving and not miner.attack, "fixed miner")
    b.regroup()
    expect(not b.heroes[1].post, "regroup")
    b.order([0], base)
    step(Vector2.RIGHT)
    expect(b.heroes[0].goal == Vector2.INF, "manual cancels order")

func queued():
    b.setup(g, base)
    b.spawn_pack(base + Vector2.UP * 5., base, 1, 1)
    var enemy = b.foes[0]
    var before = enemy.hp
    b.take(4)
    var cmd = [b.active, 0, enemy.pos, Vector2.ZERO]
    b.take(2)
    b.tick(0., Vector2.UP, enemy.pos, true)
    expect(b.events.is_empty() and enemy.hp == before and not b.heroes[4].cd[0], "pause is inert")
    expect(b.skill_for.callv(cmd), "resolve spell after switching")
    expect(b.active == 2 and b.heroes[4].cd[0] > 0. and not b.heroes[2].cd[0], "caster owns cooldown")
    expect(b.events.size() == 1 and b.events[0].id == 4 and b.events[0].skill == 0, "caster owns effect")
    expect(enemy.hp == before, "projectile has travel time")
    for j in 8: step()
    expect(enemy.hp < before, "spell lands")
    b.heroes[3].hp = 0.
    expect(not b.skill_for(3, 0, enemy.pos, Vector2.ZERO), "downed archer cannot shoot")
    expect(not b.take(3) and b.events.is_empty(), "downed archer has no input")
    b.setup(g, base)
    b.heroes[0].hp -= 10.
    b.heroes[1].hp -= 90.
    expect(b.skill_for(5, 0, base, Vector2.ZERO), "manual heal")
    expect(b.heroes[0].hp == b.heroes[0].max_hp, "manual heal prioritizes chosen target")
    expect(b.heroes[1].hp == b.heroes[1].max_hp - 90., "save alternate target")
    b.setup(g, base)
    b.spawn_pack(base + Vector2.UP * 4., base, 1, 1)
    expect(b.order([0], b.foes[0].pos, 6), "attack order")
    for j in 30: step()
    expect(b.heroes[0].target == 6 and b.heroes[0].pos.distance_to(base) > 1., "pursuit")
    step(Vector2.LEFT)
    expect(b.heroes[0].target < 0, "manual movement breaks pursuit")

func hidden():
    # Two accessible cells separated by solid rock. Neither the camera nor a prior id is vision.
    for cell in range(g.links.size() - 3):
        if not g.links[cell] or g.tile[cell + 1] != g.ROCK or not g.links[cell + 2]: continue
        if cell % g.w >= g.w - 2: continue
        var here = g.center(cell)
        var there = g.center(cell + 2)
        b.setup(g, here)
        b.take(4)
        for h in b.heroes:
            if h.id == 4: h.pos = here
            else: h.hp = 0.
        b.spawn_pack(there, there, 1, 1)
        expect(not b.order([4], there, 6), "hidden target cannot be tracked")
        expect(not b.skill(0, there, Vector2.ZERO), "no spell through rock")
        for j in 36: step(Vector2.ZERO, there, true)
        expect(not b.danger and b.foes[0].hp == b.foes[0].max_hp, "wall stops projectile and detection")
        return
    expect(false, "no rock fixture")

func rescue():
    b.setup(g, base)
    b.heroes[0].hp = 1.
    # A direct movement order prevents automatic heals and counters for this one windup.
    b.order([1, 2, 3, 4, 5], base + Vector2.UP * 5.)
    b.spawn_pack(base + Vector2.DOWN * 1.1, base, 1, 1)
    for j in 90:
        step()
        if b.active != 0: break
    expect(b.active != 0 and b.heroes[0].hp <= 0., "automatic succession")
    expect(b.help_up(0), "aid")
    expect(b.heroes[0].hp > 0. and not b.help_up(0), "no repeated aid")
    validate()

func road():
    b.setup(g, base)
    var path = ["fork", "turn", "high", "niche", "watch", "gate", "mouth"] if g.info.depth == 1 else ["bend", "ridge", "fork", "up2"]
    for key in path:
        var p = g.places[key]
        expect(b.order([0], p), "order " + key)
        var n = 0
        while n < 30 * 180 and b.heroes[0].goal.is_finite():
            step()
            n += 1
            if n % 15 == 0: validate()
        expect(p.distance_to(b.heroes[0].pos) < .2, ["road", key, b.heroes[0].pos])
        for j in 90: step()
        var max_d = 0.
        for h in b.heroes: max_d = maxf(max_d, p.distance_to(h.pos))
        print("ROAD ", key, " seconds ", snappedf(n * DT, .1), " spread ", snappedf(max_d, .1))
        expect(max_d < 6., ["lost follower", key, max_d])

func escape_loaded():
    if g.info.depth != 1: return
    var fork = g.places.fork
    b.setup(g, fork)
    b.load_factor = .76
    b.spawn_pack(fork + Vector2.UP * 4., fork, 4, 3)
    for j in 30: step()
    expect(b.danger, "contact before escape")
    b.regroup()
    b.order([0], base)
    for j in 900:
        step()
        if not b.danger and not b.heroes[0].goal.is_finite(): break
    expect(not b.danger and b.heroes[0].pos.distance_to(base) < .2, "escape with full bags")
    for h in b.heroes:
        expect(h.hp > 0. and h.pos.distance_to(base) < 12., "escape as a group")
    # Reproduced near the bank. Stopping 10 cm short hides the next reverse segment.
    var corner = Vector2(838.6896, 108.8261)
    var next = Vector2(836.2728, 103.8305)
    b.setup(g, Vector2(838.7105, 108.924))
    expect(not g.clear(b.heroes[0].pos, next) and g.clear(corner, next), "tight return corner")
    b.order([0], corner)
    step()
    expect(g.clear(b.heroes[0].pos, next) and not b.heroes[0].goal.is_finite(), "exact reverse turn")
    b.setup(g, g.places.high)
    for j in 120: step()
    for h in b.heroes: expect(not h.moving, "settled against rock")

func patrols():
    b.setup(g, base)
    for nest in g.info.patrols:
        var tier = {"hound":1, "listener":2, "brute":3}[nest.kind]
        b.spawn_pack(g.vec(nest.home), g.vec(nest.to), nest.spawn.size(), tier)
    validate()
    var start = Time.get_ticks_usec()
    for i in 600:
        step()
        if i % 60 == 0: validate()
    print("PATROL ", b.foes.size(), " foes, mean usec/tick ", (Time.get_ticks_usec() - start) / 600.)
    expect(not b.danger, "no contact at spawn")
    expect(b.foes[0].pos.distance_to(b.foes[0].home) > .25, "patrol moves")

func clash(tier, count, manual):
    b.setup(g, base)
    kills = 0
    lost = 0
    wounds = 0
    blocked = 0
    direct_hits = 0
    var start = base + Vector2.UP * 5.85
    b.spawn_pack(start, base, count, tier)
    var n = 0
    var warning = false
    var start_time = Time.get_ticks_usec()
    for j in 1800:
        n += 1
        var h = b.heroes[b.active]
        var d = INF
        var aim = base
        for f in b.foes:
            if f.wind > 0.: warning = true
            if f.hp > 0. and h.pos.distance_to(f.pos) < d:
                d = h.pos.distance_to(f.pos)
                aim = f.pos
        if manual and warning and d < 3.:
            b.skill(0, aim, Vector2.ZERO)
            if d < 2.5: b.skill(1, aim, Vector2.ZERO)
        step(Vector2.ZERO, aim, manual)
        if j % 15 == 0: validate()
        if kills == count or h.hp <= 0. and b.heroes[b.active].hp <= 0.: break
    print("CLASH ", tier, " x", count, " input ", manual, " duration ", snappedf(n*DT,.1), " kills ", kills, " fallen ", lost, " hits ", wounds, " blocks ", blocked, " mean usec ", (Time.get_ticks_usec()-start_time)/float(n))
    expect(warning, "enemy windup")
    expect(kills == count, "pack defeated")
    expect(direct_hits > 0, "hit events")
    if tier == 1: expect(lost == 0, "intro fight forgiving")
    if tier == 3: expect(b.foes[0].rage, "wounded brute changes behavior")
    for j in 25: step()
    for f in b.foes: expect(not f.hit, "corpse leaves view")
    validate()

# Optional integration probe. Clear ordinary patrols so the two flanks can be compared
# at equal health and load, then let the actual expedition handle ore, wounds and jobs.
func flank(key: String, guard: bool):
    var trip = load("res://journey.gd").new()
    var ledger = load("res://campaign.gd").new()
    ledger.disk = false
    trip.setup(g, ledger)
    var seam = {}
    for item in trip.nodes:
        if item.id == key: seam = item
    var battle = trip.b
    battle.setup(g, seam.at)
    battle.heroes[3].pos = seam.at
    battle.heroes[0].pos = g.nearest(seam.at + seam.dir * 2.35)
    for h in battle.heroes: h.hp = roundf(h.max_hp * .8)
    trip.footsteps = [seam.at]
    battle.take(3)
    trip.sight()
    trip.inspect()
    trip.use(seam)
    expect(battle.worker == 3 and battle.active == 0, "miner at " + key)
    if guard: trip.post_watch()
    var start = -1.
    var taken = 0.
    var falls = 0
    var collected = -1.
    for j in 2250:
        var h = trip.hero()
        var aim = h.pos
        var distance = INF
        var target = {}
        var move = Vector2.ZERO
        var fire = false
        if battle.danger:
            if start < 0.: start = trip.time
            for f in battle.foes:
                if f.hp <= 0. or f.alert <= 0. or not g.ray(h.pos, f.pos): continue
                var d = h.pos.distance_to(f.pos)
                if d < distance:
                    target = f
                    aim = f.pos
                    distance = d
        if not target.is_empty():
            if distance > Battle.REACH[h.id] - .2: move = h.pos.direction_to(aim)
            else: fire = true
            if distance <= 3.2 and target.wind > .25: battle.skill(0, aim, move)
            if distance < 2.4: battle.skill(1, aim, move)
        trip.tick(DT, move, aim, fire)
        for e in trip.cues:
            if e.type == "hit" and e.id < 6: taken += e.amount
            if e.type == "down": falls += 1
        trip.cues.clear()
        if collected < 0. and trip.bag.has("rare"): collected = trip.time
        if trip.lost or (trip.kills > 0 and trip.kills == battle.foes.size()): break
    print("FLANK ", key, " guard ", guard, " mined ", snappedf(collected,.1),
          " combat ", snappedf(trip.time-start,.1), " seconds, kills ", trip.kills,
          " of ", battle.foes.size(), " damage ", taken, " fallen ", falls)
    expect(start > 2. and battle.foes.size() >= 5, "attack after work starts")
    expect(collected > 0. and seam.empty and trip.bag.get("rare") == 2, "Tala completed shift")
    expect(not trip.lost and trip.kills == battle.foes.size(), "assault survived")

func _initialize():
    if not g.load_map():
        print("FAIL level")
        quit(1)
        return
    base = g.places.mouth if g.info.depth == 1 else g.places.up2
    print("BATTLE depth ", g.info.depth, " start ", base)
    motion()
    queued()
    hidden()
    rescue()
    road()
    escape_loaded()
    patrols()
    clash(1, 3, false)
    clash(1, 3, true)
    clash(2, 4, true)
    clash(3, 5, true)
    if g.info.depth == 1 and "--flank" in OS.get_cmdline_user_args():
        for key in ["dark", "seam"]:
            for guard in [false, true]: flank(key, guard)
    print("BATTLE_RESULT ", checks, " checks failures=", failures)
    quit(1 if failures else 0)
