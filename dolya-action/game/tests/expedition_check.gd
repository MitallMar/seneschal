extends SceneTree
# Loaded first layer and actual expedition simulation, with no writes to the player's save.
# The driver knows the itinerary and vein in advance. It never warps, removes a patrol,
# adjusts health directly or awards loot. This probes continuity, not human play time.
const Ground = preload("res://ground.gd")
const Journey = preload("res://journey.gd")
const Ledger = preload("res://campaign.gd")
var g = Ground.new()
var j = Journey.new()
var c = Ledger.new()
var b
var hz = 30
var dt = 1. / 30.
var quarry = "seam"
var to_guard = true
var stage = "start"

var render_events = false
var previous = false
var previous_active = 0
var hp_loss = 0.
var heals = 0.
var changes = 0
var wounds = 0
var helped = 0
var ticks = 0
var contact = 0.
var encounters = []
var change_cd = 0.
var faults = 0
var checks = 0
var outbound_kills = 0
var recall_started = false

func check(ok, label):
    checks += 1
    if ok: return
    faults += 1
    if faults <= 8: print("FAIL ", stage, " ", label)

func nearest(h):
    var target = {}
    var d = INF
    for f in b.foes:
        if f.hp <= 0. or f.alert <= 0. or not g.ray(h.pos, f.pos): continue
        if h.pos.distance_to(f.pos) < d:
            target = f
            d = h.pos.distance_to(f.pos)
    return target

func tick() -> bool:
    if j.lost or j.escaped: return false
    var h = j.hero()
    var aim = h.pos
    var movement = Vector2.ZERO
    var fire = false
    change_cd -= dt
    if b.danger:
        var target = nearest(h)
        # When a melee fighter cannot reach across a bend, pick up a bow or staff.
        if b.active < 3 and change_cd <= 0. and (target.is_empty() or not g.clear(h.pos, target.pos)):
            for k in [4, 3, 5]:
                var candidate = b.heroes[k]
                if candidate.hp > 0. and k != b.worker and not nearest(candidate).is_empty() and b.take(k):
                    h = j.hero()
                    target = nearest(h)
                    change_cd = 4.
                    break
        if not target.is_empty():
            var d = h.pos.distance_to(target.pos)
            aim = target.pos
            if d > b.REACH[b.active] - .2: movement = h.pos.direction_to(aim)
            else: fire = true
            if (d <= 3.2 and target.wind > .25) or b.active >= 3: b.skill(0, aim, movement)
            if d < 2.4 or b.active >= 3: b.skill(1, aim, movement)
        if h.hp <= h.max_hp * .37 and j.meds > 0: j.bandage()
        contact += dt
    elif previous:
        encounters.append(snappedf(contact, .1))
        contact = 0.
        b.regroup()
    previous = b.danger
    j.tick(dt, movement, aim, fire)
    ticks += 1
    for event in j.cues:
        if event.type == "hit" and event.id < 6: hp_loss += event.amount
        if event.type == "heal": heals += event.amount
        if event.type == "down": wounds += 1
    if not render_events: j.cues.clear()
    if previous_active != b.active: changes += 1
    previous_active = b.active
    if ticks % hz == 0:
        for ally in b.heroes:
            check(g.open(ally.pos) and ally.hp >= 0. and ally.hp <= ally.max_hp, ally.id)
    if contact > 90.:
        print("STALL ", stage, " at ", j.hero().pos, " aiming at ", aim)
        return false
    return not j.lost

func state(key):
    var hp = []
    for h in b.heroes: hp.append(roundi(h.hp))
    print("STAGE ", key, " t", snappedf(j.time, .1), " kills ", j.kills, " hp ", hp,
          " fallen ", wounds, " aid ", helped, " cargo ", j.bag, " wraps ", j.meds,
          " track ", j.footsteps.size(), " hero ", j.hero().name, " at ", j.hero().pos)

func recover() -> bool:
    if b.danger or not j.job.is_empty(): return false
    for f in j.fallen:
        if j.nearby(f):
            j.use(f)
            check(b.heroes[f.i].hp > 0., "help failed")
            helped += 1
            j.sight()
            return true
        if not j.hero().goal.is_finite() and f.pos.distance_to(j.hero().pos) < 24.:
            b.order([b.active], f.at)
            return true
    if b.active != 0 and b.heroes[0].hp > 0:
        b.take(0)
        return true
    return false

func go(key, target) -> bool:
    stage = key
    for k in 190 * hz:
        if not b.danger and not recover():
            var h = j.hero()
            if h.pos.distance_to(target) < .3:
                state(key)
                return true
            if not h.goal.is_finite():
                var path = g.path(h.pos, target)
                if path.is_empty(): return false
                var q = h.pos + (path[0] - h.pos).limit_length(10.)
                if not j.short_walk(q) or not b.order([b.active], q): return false
        if not tick(): return false
    return false

func run() -> bool:
    var seam = {}
    var lift = {}
    for item in j.nodes:
        if item.id == quarry: seam = item
        if item.id == "lift": lift = item
    if seam.is_empty() or lift.is_empty(): return false
    check(not seam.live and not seam.known, "rare hidden at entrance")
    var path = ["fork", "turn", "high", "niche", "bridge", "arch"]
    if quarry == "seam": path.append_array(["bank", "guard", "watch"])
    for key in path:
        if not go(key, g.places[key]): return false
    if not go(quarry, seam.at): return false
    outbound_kills = j.kills
    check(outbound_kills > 0 and hp_loss > 0. and not encounters.is_empty(), "ordinary combat")
    stage = "mining"
    if not b.take(3): return false
    j.inspect()
    if not j.nearby(seam):
        b.order([3], seam.at)
        for k in 10 * hz:
            if not tick(): return false
            if j.nearby(seam) or b.danger: break
    j.inspect()
    check(seam.known and j.notes.has(quarry), "survey")
    j.use(seam)
    if j.job.is_empty(): return false
    check(b.worker == 3 and b.active != 3, "miner assigned")
    if to_guard: j.post_watch()
    for k in 150 * hz:
        if not tick(): return false
        if not b.danger and j.job.is_empty():
            if recover(): continue
            if j.fallen.is_empty(): break
    state("mined")
    check(j.kills > outbound_kills and not b.danger, "repel attack")
    check(j.bag.get("rare") == 2 and seam.empty and b.worker < 0, "collected")
    if not j.bag.has("rare"): return false
    stage = "return"
    b.regroup()
    for k in 220 * hz:
        if not tick(): return false
        if b.danger or recover(): continue
        if j.hero().pos.distance_to(g.places.mouth) < 3.:
            j.use(lift)
            if j.escaped: break
        elif not j.following:
            j.homeward()
            if not j.following:
                print("RECALL ERROR ", j.logbook.slice(0, 3))
                return false
            recall_started = true
    check(recall_started and j.escaped and not j.lost, "trace and extraction")
    for h in b.heroes:
        check(h.hp > 0. and h.pos.distance_to(g.places.mouth) < 12., "rescue " + h.name)
    if not j.escaped: return false
    stage = "surface"
    c.arrive(j, false)
    var quote = c.price(c.state.cargo)
    check(quote == 112 and c.state.cargo.get("rare") == 2, "delivery")
    c.sell()
    check(c.state.purse == 18 and c.state.fund == 30 and c.state.cargo.is_empty(), "seven shares")
    c.sell()
    check(c.state.purse == 18 and c.state.fund == 30, "no double sale")
    print("SALE ", quote, " wallet ", c.state.purse, " fund ", c.state.fund)
    return true

func _initialize():
    c.disk = false
    if not g.load_map() or g.info.depth != 1:
        print("FAIL layer I required")
        quit(1)
        return
    j.setup(g, c)
    b = j.b
    var args = OS.get_cmdline_user_args()
    if "--dark" in args: quarry = "dark"
    if "--no-watch" in args: to_guard = false
    if "--60" in args: hz = 60
    elif "--20" in args: hz = 20
    dt = 1. / hz
    check(b.foes.size() == 62, "initial population")
    var success = run()
    check(success, "expedition incomplete")
    state("end")
    print("EXPEDITION_RESULT ", quarry, " guard ", to_guard, " hz ", hz, " contacts ", encounters,
          " damage ", hp_loss, " healed ", heals, " control changes ", changes, " ticks ", ticks,
          " checks ", checks, " failures=", faults)
    quit(1 if faults else 0)
