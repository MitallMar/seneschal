extends "res://tests/expedition_check.gd"
# Exercise both branches with the same party, visible loads, and movement.
var job=1

func _initialize():
    c.disk=false
    if not g.load_map() or g.info.depth!=1:
        quit(1)
        return
    var args=OS.get_cmdline_user_args()
    if "--west" in args:job=2
    if "--60" in args:hz=60
    if "--20" in args:hz=20
    dt=1./hz
    c.state.path_id=job
    j.setup(g,c)
    b=j.b
    var success=outing()
    check(success,"incomplete")
    state("end")
    print("ERRAND_RESULT ",job," hz ",hz," contacts ",encounters," changes ",changes," ticks ",ticks," checks ",checks," failures=",faults)
    quit(1 if faults else 0)

func settle():
    for k in hz*120:
        if not tick():return false
        if not b.danger and j.job.is_empty() and not j.errands.pursuing:
            if recover():continue
            if j.fallen.is_empty():return true
    return false

func outing():
    for name_key in j.errands.PATHS[job]:
        if not go(name_key,g.places[name_key]):return false
        if name_key=="shelf":
            var seam={}
            for f in j.nodes:
                if f.id=="iron_f":seam=f
            if not go("iron",seam.at):return false
            if not b.take(3):return false
            if not j.nearby(seam):
                b.order([3],seam.at)
                for k in hz*15:
                    if not tick():return false
                    if j.nearby(seam):break
            j.inspect()
            j.use(seam)
            if not settle():return false
            check(j.bag.get("iron")==2,"iron cargo")
    if job==2:
        j.use(j.errands.guard)
        check(j.errands.delivered and not j.bag.has("iron"),"handover")
        j.use(j.errands.guard)
        check(not j.bag.has("iron"),"no duplicate")
    else:
        var remaining=j.meds
        j.use(j.errands.guide)
        check(j.errands.helped and j.meds==remaining-1,"bandage")
        j.use(j.errands.guide)
        check(j.meds==remaining-1,"no duplicate")
        if not settle():return false
    stage="return"
    b.regroup()
    for k in 320*hz:
        if not tick():return false
        if b.danger or recover():continue
        if j.hero().pos.distance_to(g.places.mouth)<3.:
            j.homeward()
            if j.escaped:break
        elif not j.following:
            j.homeward()
            if not j.following:
                print("RECALL ERROR ",j.logbook.slice(0,3))
                return false
    check(j.escaped and not j.lost,"exit")
    if not j.escaped:return false
    if job==1:check(j.errands.follower.pos.distance_to(g.places.mouth)<=12.,"escort returned")
    c.arrive(j,false)
    var bonus=11 if job==1 else 14
    check(c.state.fund==14+bonus and c.state.purse==2+bonus,"paid")
    var other=Journey.new()
    other.setup(g,c)
    check(other.meds==4 if job==1 else other.b.heroes[0].max_hp==175,"bonus next expedition")
    j.errands.reward(j,false)
    check(c.state.fund==14+bonus and c.state.purse==2+bonus,"not twice")
    return true
