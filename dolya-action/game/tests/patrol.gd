extends "res://tests/expedition_check.gd"
## Continuous rendered itinerary. Reuse the no-warp gameplay driver, record real GPU frames.
## The separate --verify-action check supplies keyboard and mouse events.
var game
var out=""
var itinerary=[]
var destinations=[]
var index=0
var active_stage="walk"
var elapsed=0
var mining_at=0
var start_ms=0
var snapshots={}
var frames_cpu=[]
var hits=0

func _initialize():
    out=OS.get_environment("DOLYA_ACTION_REVIEW")
    if not out.is_empty():DirAccess.make_dir_recursive_absolute(out)
    call_deferred("_open")

func snap(key):
    if snapshots.has(key) or out.is_empty():return
    snapshots[key]=true
    print("SHOT ",key," ",snappedf(j.time,.1)," s at ",j.hero().pos)
    if DisplayServer.get_name()=="headless":return
    await RenderingServer.frame_post_draw
    check(root.get_texture().get_image().save_png(out.path_join(key+".png"))==OK,key)

func stage_move():
    if b.danger or recover():return true
    if active_stage=="walk":
        var dest=destinations[index]
        var h=j.hero()
        if h.pos.distance_to(dest)<.3:
            print("LEG ",itinerary[index]," ",j.hero().pos," guide ",j.errands.destination," ",roundi(j.errands.distance))
            if itinerary[index]=="high":
                for f in j.nodes:
                    if f.type=="talk":j.use(f)
            index+=1
            if index>=destinations.size():
                active_stage="inspect"
                check(b.take(3),"Tala")
                j.inspect()
                return true
            dest=destinations[index]
        if not h.goal.is_finite():
            var path=g.path(h.pos,dest)
            if path.is_empty():return false
            var q=h.pos+(path[0]-h.pos).limit_length(10.)
            if not j.short_walk(q) or not b.order([b.active],q):return false
    return true

func mine():
    if active_stage=="inspect":
        var seam
        for f in j.nodes:
            if f.id==quarry:seam=f
        if not j.nearby(seam):
            if not j.hero().goal.is_finite():b.order([3],seam.at)
            return
        if mining_at==0:
            mining_at=ticks
            j.inspect()
        if ticks-mining_at<20:return
        j.use(seam)
        check(b.worker==3,"miner")
        j.post_watch()
        active_stage="work"
    elif active_stage=="work" and not b.danger and j.job.is_empty():
        if recover():return
        if not j.fallen.is_empty():return
        check(j.bag.get("rare")==2,"load")
        b.regroup()
        active_stage="retreat"
    elif active_stage=="retreat" and not b.danger and not recover():
        if j.hero().pos.distance_to(g.places.mouth)<3.:
            for f in j.nodes:
                if f.type=="lift":j.use(f)
        elif not j.following:j.homeward()

func _open():
    game=load("res://main.tscn").instantiate()
    game.lab=true
    root.add_child(game)
    game.set_process(false)
    g=game.g
    c=game.c
    await process_frame
    game.down()
    j=game.j
    b=j.b
    check(not c.disk,"memory only")
    for s in ["fork","turn","high","niche","bridge","arch","bank","guard","watch"]:
        itinerary.append(s)
        destinations.append(g.places[s])
    for f in j.nodes:
        if f.id==quarry:
            itinerary.append("seam")
            destinations.append(f.at)
    render_events=true
    dt=1./30.
    start_ms=Time.get_ticks_msec()
    var last_place=0
    while not j.escaped and not j.lost and ticks<13000:
        var begin=Time.get_ticks_usec()
        if active_stage=="walk":
            if not stage_move():
                check(false,"route "+str(index))
                break
        else:mine()
        if j.escaped:break
        var position_before=j.hero().pos
        var who=b.active
        if not tick():
            check(false,"tick")
            break
        if j.b.active==who:check(position_before.distance_to(j.hero().pos)<.85,"no jump")
        game.sync_camera(dt)
        game.render_field(dt)
        game.hud.queue_redraw()
        frames_cpu.append(Time.get_ticks_usec()-begin)
        await process_frame
        if index!=last_place:
            last_place=index
            await snap("at-"+itinerary[index-1])
        if b.danger and j.time<35. and j.hero().attack>.37:await snap("fight")
        if active_stage=="inspect" and mining_at>0:await snap("examined")
        if active_stage=="work":
            if j.job.size() and j.job.progress>.077:await snap("at-work")
            if b.danger and j.hero().attack>.35:
                if hits==0 or hits==45 or hits==105:await snap("defence-"+str(hits))
                hits+=1
        if active_stage=="retreat" and not snapshots.has("record"):
            await snap("loaded")
            game.hud.open("map")
            await process_frame
            await process_frame
            await snap("record")
            game.hud.open("")
        if ticks%1000==0:print("STEP ",ticks," point ",index," hp ",roundi(j.hero().hp)," kills ",j.kills," ms ",Time.get_ticks_msec()-start_ms)
    elapsed=Time.get_ticks_msec()-start_ms
    check(j.escaped and not j.lost and j.bag.get("rare")==2,"complete")
    check(j.met,"scouts")
    if j.escaped:
        game.back(false)
        await process_frame
        await process_frame
        await snap("smith")
        game.hud.press("sell")
        check(c.state.purse==18 and c.state.fund==30,"cash")
    for line in game.hud.faults:check(false,line)
    frames_cpu.sort()
    if not frames_cpu.is_empty():
        print("CPU us per step ",frames_cpu[frames_cpu.size()/2]," p95 ",frames_cpu[floori(frames_cpu.size()*.95)]," p99 ",frames_cpu[floori(frames_cpu.size()*.99)])
    print("PATROL ",ticks," steps / ",snappedf(j.time,.01),"s simulated / ",elapsed,"ms wall; checks ",checks," fails ",faults," kills ",j.kills," control ",changes)
    game.queue_free()
    await process_frame
    quit(1 if faults else 0)
