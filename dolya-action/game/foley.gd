extends Node
## Owns only the game's players. No changes to the master bus, output device or OS volume.
const FX = ["click", "sell", "downstairs", "bag", "scan", "find", "aid", "return",
            "step1", "step2", "step3", "step4", "deck1", "deck2", "cloth", "pick1", "pick2",
            "drip1", "drip2", "creak", "draw", "arrow", "slash", "hit1", "hit2", "shield",
            "spell", "frost", "fall"]
const BEDS = ["cave", "pier"]
const CUES = {"click": -22., "sell": -20., "downstairs": -21., "bag": -24.,
              "scan": -23., "find": -21., "aid": -22., "return": -21.}
const WORLD_VOICES = 6
const TOTAL_VOICES = 8
const MAX_FX_DB = -13.
const BED_DB = [-32., -34.]

var enabled = true
var _samples = {}
var _voices = []
var _beds = []
var _levels = [0., 0.]
var _cooldown = {}
var _arrows = []
var _random = RandomNumberGenerator.new()
var _scene = -1
var _pilot = -1
var _last_pos = Vector2.INF
var _step = 0.
var _cloth = 0.
var _pick = 0.
var _progress = -1.
var _ambient = 0.
var _combat = false
var _sole = 0
var _started = false
var _stopped_at = -1

func setup():
    if not _voices.is_empty(): return
    _random.seed = 326219
    for key in FX + BEDS:
        var path = "res://sounds/%s.wav" % key
        if ResourceLoader.exists(path):
            var stream = load(path) as AudioStreamWAV
            if stream != null and stream.get_length() > 0.:
                _samples[key] = stream
                continue
        push_warning("No sound " + path)
    for i in TOTAL_VOICES:
        var player = AudioStreamPlayer.new()
        add_child(player)
        _voices.append(player)
    for key in BEDS:
        var bed = AudioStreamPlayer.new()
        bed.volume_db = -80.
        add_child(bed)
        _beds.append(bed)
        if _samples.has(key):
            var loop = _samples[key].duplicate() as AudioStreamWAV
            loop.loop_begin = 0
            loop.loop_end = roundi(loop.get_length() * loop.mix_rate)
            loop.loop_mode = AudioStreamWAV.LOOP_FORWARD
            bed.stream = loop

func set_enabled(on: bool):
    enabled = on
    if not on:
        if _started and _stopped_at < 0: _stopped_at = Time.get_ticks_msec()
        for p in _voices + _beds: p.stop()
        _levels.fill(0.)
        _arrows.clear()
        _cooldown.clear()
        _scene = -1

func _start(p: AudioStreamPlayer):
    p.play()
    _started = true
    _stopped_at = -1

func _exit_tree():
    # The audio thread owns a playback reference until its next mix. This also applies
    # to the Dummy driver. Wait only at final teardown, never on a mute or scene change.
    if not _started: return
    set_enabled(false)
    var elapsed = AudioServer.get_time_since_last_mix()
    while Time.get_ticks_msec() - _stopped_at < 130:
        OS.delay_msec(3)
        var current = AudioServer.get_time_since_last_mix()
        if current < elapsed: break
        elapsed = current

func cue(key: String):
    if CUES.has(key):
        # A manual bandage also emits a heal event on the next simulation tick.
        _sound(key, CUES[key], "heal" if key == "aid" else "", .33 if key == "aid" else 0., 1., true)

# Two reserved voices keep clicks and discoveries audible over a dense fight.
# Never cut an existing transient short to make room for a new one.
func _sound(key: String, db: float, group: String, gap: float, pitch = 1., ui = false):
    if not enabled or not _samples.has(key) or _cooldown.get(group, 0.) > 0.: return
    for i in range(WORLD_VOICES if ui else 0, TOTAL_VOICES if ui else WORLD_VOICES):
        var p = _voices[i]
        if p.playing: continue
        p.stream = _samples[key]
        p.pitch_scale = pitch * _random.randf_range(.938, 1.065)
        p.volume_db = minf(MAX_FX_DB, db + _random.randf_range(-1., .5))
        _start(p)
        if gap > 0.: _cooldown[group] = gap
        return

func _air(scene: int, dt: float):
    if scene != _scene:
        _scene = scene
        _ambient = _random.randf_range(1.7, 4.) if scene == 0 else _random.randf_range(5., 12.)
        _pilot = -1
        _combat = false
        _progress = -1.
        _arrows.clear()
    for i in _beds.size():
        var p = _beds[i]
        if not p.stream: continue
        _levels[i] = move_toward(_levels[i], 1. if i == scene else 0., dt * .63)
        if _levels[i] <= 0.:
            if p.playing: p.stop()
        else:
            p.volume_db = maxf(-80., BED_DB[i] + linear_to_db(_levels[i]))
            if not p.playing: _start(p)
    _ambient -= dt
    if _ambient <= 0.:
        if scene == 1:
            _sound("creak", -33., "shore", 4., .87)
            _ambient = _random.randf_range(10., 23.)
        else:
            if not _combat:
                _sound("drip1" if _random.randf() < .61 else "drip2", -28., "drop", .3)
            _ambient = _random.randf_range(3.2, 10.1)

func _march(trip, h, dt: float):
    if h.id != _pilot:
        _pilot = h.id
        _last_pos = h.pos
        _step = .98
        _cloth = _random.randf_range(.25, .6)
    var distance = _last_pos.distance_to(h.pos)
    _last_pos = h.pos
    if h.moving and h.hp > 0. and distance < 2.:
        _step += distance
        _cloth -= dt
        if _step > 1.62:
            _step -= 1.62
            _sole = (_sole + _random.randi_range(1, 3)) % 4
            var plank = trip.g.get_kind(h.pos) == trip.g.DECK
            var key = ("deck" + str(1 + _sole % 2)) if plank else ("step" + str(1 + _sole))
            _sound(key, -24. if _combat else -20.5, "foot", .16)
        if _cloth <= 0.:
            _sound("cloth", -32., "rub", .4)
            _cloth = _random.randf_range(.95, 2.6)
    if trip.job.is_empty():
        _progress = -1.
        return
    var progress = float(trip.job.progress)
    if _progress < 0. or progress < _progress:
        _pick = .24
    if progress > _progress:
        _pick -= dt
        if _pick <= 0.:
            var loss = minf(18., h.pos.distance_to(trip.job.at) * .81)
            _sound("pick1" if _random.randf() < .52 else "pick2", -18. - loss, "mine", .5)
            _pick = _random.randf_range(.84, 1.32)
    _progress = progress

func _event(e: Dictionary, hero):
    var loss = minf(17., maxf(0., hero.pos.distance_to(e.pos) - 1.8) * .86)
    var own = e.id == hero.id
    match e.type:
        "hit":
            var key = "hit1" if _random.randf() < .5 else "hit2"
            _sound(key, (-15. if own else -19.5) - loss, "hurt" if own else "hit", .11)
        "kill", "down":
            _sound("fall", -17. - loss, "fall", .25)
        "slash":
            _sound("slash", (-17. if own else -22.) - loss, "swing", .115, .86 if e.id >= 6 else 1.)
        "dodge":
            _sound("cloth", -23. - loss, "rub", .15)
        "arrow":
            var delay = e.get("delay", 0.)
            if delay > 0. and _arrows.size() < 3: _arrows.append([delay, loss])
            else: _sound("arrow", -16. - loss, "bow", .09)
        "block":
            if e.amount > 0.: _sound("shield", -17. - loss, "clang", .16)
            elif own: _sound("draw", -20., "draw", .4)
        "magic":
            if e.id == 5 and e.get("skill", -1) == 0: return
            var frost = e.id == 4 and e.get("skill", -1) == 1
            _sound("frost" if frost else "spell", -20. - loss, "spell", .23, .79 if e.id >= 6 else 1.)
        "heal":
            _sound("aid", -23. - loss, "heal", .33)

func update_sound(trip, events: Array, dt: float):
    if not enabled or _voices.is_empty() or dt <= 0.: return
    for group in _cooldown:
        _cooldown[group] = maxf(0., _cooldown[group] - dt)
    _air(1 if trip == null else 0, dt)
    if trip == null: return
    if trip.b.danger and not _combat: _sound("draw", -23., "draw", .95)
    _combat = trip.b.danger
    var hero = trip.hero()
    for k in range(_arrows.size() - 1, -1, -1):
        var shot = _arrows[k]
        shot[0] -= dt
        if shot[0] <= 0.:
            _sound("arrow", -16. - shot[1], "bow", .08)
            _arrows.remove_at(k)
    for e in events: _event(e, hero)
    _march(trip, hero, dt)
