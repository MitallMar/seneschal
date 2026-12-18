extends SceneTree
const Trail=preload("res://party/trail.gd")
const Probe=preload("res://tests/probe.gd")
var rng=RandomNumberGenerator.new()
var tr
var m
var geo
var probe=Probe.new()
var cells=[]
var cache={}
func _initialize():
    go.call_deferred()

func scan(p):
    if not cache.has(p):
        var result={}
        geo.scan(tr.floor_at(p)+Vector3.UP*1.6,60,result)
        cache[p]=result.cells
    return cache[p]

func explore(samples):
    var visited=PackedByteArray()
    visited.resize(360000)
    var count=0
    var seq=[]
    for frame in samples:
        for p in frame:
            for k in scan(p):
                if not visited[k] and not tr.blocked[k]:
                    visited[k]=1
                    count+=1
        seq.append(count)
    return seq

func go():
    var args=OS.get_cmdline_user_args()
    var out=FileAccess.open(args[0],FileAccess.WRITE)
    var scene=load("res://cavern.tscn").instantiate()
    root.add_child(scene)
    tr=scene.party.sight.trail
    geo=scene.party.sight.geometry
    m=scene.party.march
    var ids=PackedInt32Array()
    for i in 360000:
        if not tr.blocked[i]:
            cells.append(Trail.point(Vector2i(i%600,i/600)))
            ids.append(i)
    tr.remember(ids)
    print("cells ",cells.size())
    var start=Time.get_ticks_msec()
    for pair in range(int(args[1]),int(args[2])):
        rng.seed=905000+pair
        var reject={}
        for attempt in 100:
            cache.clear()
            var a=cells[rng.randi_range(0,cells.size()-1)]
            var axis=Vector2.from_angle(rng.randf()*TAU)*2.2
            var starts=[a,a-axis,a+axis]
            if not tr.free_at(starts[1]) or not tr.free_at(starts[2]) or not tr.clear(a,starts[1]) or not tr.clear(a,starts[2]): continue
            var targets=[]
            var radius=rng.randf_range(12,53)
            for i in 3:
                for j in 35:
                    var p=Trail.point(Trail.cell(a+Vector2.from_angle(rng.randf()*TAU)*radius))
                    if tr.free_at(p) and p not in targets and tr.path(a,p).size()>0:
                        targets.append(p)
                        break
            if targets.size()<3: continue
            var rows=[]
            for split in [false,true]:
                m.stop([0,1,2])
                m.passing.clear()
                m.elapsed=0.
                for i in 3:
                    var w=m.squad[i]
                    w.pos=starts[i]
                    w.offset=Vector2.ZERO
                    w.pose(tr,0.)
                var r=probe.run(m,targets,split,1./60.)
                if r.has("reject"):
                    reject[r.reject]=reject.get(r.reject,0)+1
                    break
                rows.append(r)
            if rows.size()!=2: continue
            for r in rows:
                r.cover=explore(r.samples)
                r.erase("samples")
            out.store_line(JSON.stringify([pair,starts,targets,rows,reject,attempt]))
            if pair%10==0: out.flush()
            break
    out.close()
    print("elapsed ms ",Time.get_ticks_msec()-start)
    quit()
