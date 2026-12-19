extends Node
## Short generated chimes. No external sound files or middleware.
var bank:Dictionary={}
var quiet:=false
var voices:Array=[]
var cursor:=0
func _ready() -> void:
	for i in 5:
		var player:=AudioStreamPlayer.new()
		player.volume_db=-12.0
		add_child(player)
		voices.append(player)
	var notes:={
		"alarm":[294,220,147],"roof":[988,660,494],"shield":[165,330],
		"arrow":[1220],"storm":[196,294,588],"bolt":[1046,1174],"aid":[440,554,660],
		"focus":[587],"stop":[205,165],"go":[440],"pause":[587,392],
		"plan":[740],"resume":[392,587],"light":[587,880,1175],
		"gate":[392,587,740,988],"victory":[494,587,740,880,1175,1480]}
	for key in notes:bank[key]=bell(notes[key],.095 if notes[key].size()>2 else .06)

	for k in ["slash","bite","stone","drop"]:
		bank[k]=strike(128 if k=="slash" else (87 if k=="bite" else 61))

func strike(freq:int):
	var rng=RandomNumberGenerator.new()
	rng.seed=freq
	var stream=AudioStreamWAV.new()
	stream.format=AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate=22050
	var raw=PackedByteArray()
	raw.resize(14000)
	var noise=0.
	for i in 7000:
		var t=float(i)/stream.mix_rate
		noise=lerpf(noise,rng.randf_range(-1,1),.3)
		var pulse=sin(TAU*freq*t*(1.3-t))*exp(-t*18)+noise*exp(-t*12)
		raw.encode_s16(i*2,int(14300*pulse*minf(1,280*t)))
	stream.data=raw
	return stream

func bell(notes:Array,gap:float) -> AudioStreamWAV:
	var stream:=AudioStreamWAV.new()
	stream.format=AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate=22050
	var long_note:=notes.size()>2
	var tail:=1.52 if long_note else .3
	var samples:=ceili((gap*notes.size()+tail)*stream.mix_rate)
	var data:=PackedByteArray()
	data.resize(samples*2)
	for n in samples:
		var v:=.0
		var time:=float(n)/stream.mix_rate
		for j in notes.size():
			var t:=time-gap*j
			if t<0:break
			var a:float=TAU*t*notes[j]
			var tone:=sin(a)+.21*sin(a*2.013)+.118*sin(a*3.861)
			v+=tone*minf(1,t*98)*exp(-t*(4.4 if long_note else 21))
		data.encode_s16(n*2,int(clampf(v*.271,-.89,.89)*32767))
	stream.data=data
	return stream
func toggle() -> void:
	quiet=not quiet
	for p in voices:p.stop()
	cue("focus")
func cue(key:String) -> void:
	if quiet or not bank.has(key):return
	var p:AudioStreamPlayer=voices[cursor]
	p.stream=bank[key]
	p.play()
	cursor=(cursor+1)%voices.size()
