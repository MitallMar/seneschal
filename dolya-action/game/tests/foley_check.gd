extends SceneTree
# Run only in a dedicated --audio-driver Dummy process. Probe the game signal in memory.
const Foley = preload("res://foley.gd")
var checks = 0
var faults = 0
var meter = AudioEffectCapture.new()
var f = Foley.new()

class FloorProbe:
    const DECK = 5
    var deck = false
    func get_kind(_p): return DECK if deck else 1

class TripProbe:
    var g = FloorProbe.new()
    var b = {"danger": false}
    var job = {}
    var lead = {"id": 0, "pos": Vector2.ZERO, "moving": false, "hp": 150.}
    func hero(): return lead

func check(ok, label):
    checks += 1
    if ok: return
    faults += 1
    print("FAIL ", label)

func _initialize():
    var dummy = "Dummy" in OS.get_cmdline_args()
    if AudioServer.has_method("get_driver_name"):
        dummy = AudioServer.call("get_driver_name") == "Dummy"
    if not dummy:
        print("FAIL --audio-driver Dummy required")
        quit(1)
        return
    call_deferred("_exercise")

func signal_level(label, audible):
    var n = meter.get_frames_available()
    var peak = 0.
    var energy = 0.
    if n > 0:
        var frames = meter.get_buffer(n)
        for sample in frames:
            peak = maxf(peak, maxf(absf(sample.x), absf(sample.y)))
            energy += sample.length_squared()
    var rms = sqrt(energy / (2 * maxi(n, 1)))
    print("MIX ", label, " frames ", n, " peak ", snappedf(peak, .00001), " rms ", snappedf(rms, .00001))
    check(n > 0 and peak < .90, "capture range " + label)
    check(rms > .00001 if audible else peak < .000001, "audibility " + label)

func playing(players):
    var count = 0
    for p in players:
        if p.playing: count += 1
    return count

func _exercise():
    root.add_child(f)
    f.setup()
    f.setup()
    check(f._samples.size() == 31, "all samples")
    check(f._voices.size() == 8 and f._beds.size() == 2, "bounded player pool")
    for key in f.FX + f.BEDS:
        if not f._samples.has(key):
            check(false, key)
            continue
        var clip = f._samples[key]
        check(clip.mix_rate == 24000 and clip.get_length() > .1, key)
        check(clip.stereo == (key in f.BEDS), key + " channels")
    for p in f._beds:
        check(p.stream and p.stream.loop_mode == AudioStreamWAV.LOOP_FORWARD and p.stream.loop_end > 200000, "loop")

    # The test bus exists only inside this engine process, and is destroyed on exit.
    var bus = AudioServer.bus_count
    AudioServer.add_bus()
    AudioServer.set_bus_name(bus, "FoleyProbe")
    meter.buffer_length = 4.
    AudioServer.add_bus_effect(bus, meter)
    for p in f._voices + f._beds: p.bus = "FoleyProbe"
    f.update_sound(null, [], 2.)
    await create_timer(.27).timeout
    check(f._beds[1].playing and not f._beds[0].playing, "pier")
    signal_level("town", true)
    f._beds[1].seek(f._beds[1].stream.get_length() - .11)
    await create_timer(.45).timeout
    check(f._beds[1].playing and f._beds[1].get_playback_position() < 1., "pier loop")
    var trip = TripProbe.new()
    f.update_sound(trip, [], .32)
    check(playing(f._beds) == 2, "crossfade")
    f.update_sound(trip, [], 2.)
    check(f._beds[0].playing and not f._beds[1].playing, "cave")
    f._beds[0].seek(f._beds[0].stream.get_length() - .11)
    await create_timer(.45).timeout
    check(f._beds[0].playing and f._beds[0].get_playback_position() < 1., "cave loop")
    meter.clear_buffer()
    trip.lead.moving = true
    trip.lead.pos = Vector2.RIGHT
    trip.job = {"at": Vector2.RIGHT, "progress": .05}
    f.update_sound(trip, [], .28)
    check(f._cooldown.has("foot") and f._cooldown.has("mine"), "steps and ore")
    trip.g.deck = true
    trip.lead.pos = Vector2.RIGHT * 2.45
    f.update_sound(trip, [], .33)
    var wood = false
    for p in f._voices:
        if p.stream == f._samples["deck1"] or p.stream == f._samples["deck2"]: wood = true
    check(wood, "wooden deck")
    await create_timer(.72).timeout
    signal_level("walking", true)
    trip.lead.moving = false
    trip.b.danger = true
    trip.job.clear()
    var burst = []
    for action in ["slash", "arrow", "hit", "magic", "block", "dodge", "kill", "heal"]:
        burst.append({"type": action, "id": 0, "pos": trip.lead.pos, "amount": 12.})
    burst.append({"type": "arrow", "id": 3, "pos": trip.lead.pos, "delay": .12})
    f.update_sound(trip, burst, 0.)
    check(f._arrows.is_empty(), "pause")
    f.update_sound(trip, burst, .04)
    f.cue("click")
    f.cue("sell")
    check(playing(f._voices) == 8, "eight voices")
    for p in f._voices: check(p.volume_db <= f.MAX_FX_DB, "peak policy")
    check(f._arrows.size() == 1, "delayed arrow")
    f.update_sound(trip, [], .15)
    check(f._arrows.is_empty(), "arrow released")
    await create_timer(.5).timeout
    signal_level("combat", true)
    for key in f.CUES:
        f.set_enabled(false)
        f.set_enabled(true)
        f.cue(key)
        check(f._voices[6].stream == f._samples[key] and f._voices[6].playing, key)
    f.set_enabled(false)
    f.set_enabled(true)
    f.cue("aid")
    trip.b.danger = false
    f.update_sound(trip, [{"type":"heal", "id":0, "pos":trip.lead.pos}], .035)
    check(playing(f._voices) == 1, "one bandage sound")
    f.set_enabled(false)
    f.cue("bag")
    f.update_sound(trip, burst, .1)
    check(playing(f._voices + f._beds) == 0, "muted state")
    await create_timer(.1).timeout
    meter.clear_buffer()
    await create_timer(.2).timeout
    signal_level("muted", false)
    f.set_enabled(true)
    f.update_sound(null, [], .5)
    check(playing(f._beds) == 1, "resumed")
    f.set_enabled(false)
    f.free()
    AudioServer.remove_bus(bus)
    print("FOLEY_RESULT ", checks, " checks failures=", faults)
    quit(1 if faults else 0)
