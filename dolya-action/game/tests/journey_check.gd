extends SceneTree
var g=preload("res://ground.gd").new()
var ledger=preload("res://campaign.gd").new()
var Journey=preload("res://journey.gd")
var j
var checks=0
var faults=0
var output=[]
func check(ok,msg):
    checks+=1
    if not ok:
        faults+=1
        if faults<12:print("FAIL ",msg)

func step(dt=.05):
    j.tick(dt,Vector2.ZERO,j.hero().pos+Vector2.UP,false)
    j.cues.clear()

func at(p):
    for h in j.b.heroes:
        h.pos=p
        j.b.stop(h.id)
    j.sight()

func sample(id):
    for f in j.nodes:
        if f.id==id:return f
    return {}

func _initialize():
    ledger.disk=false
    check(g.load_map(),"level")
    j=Journey.new()
    j.setup(g,ledger)
    check(j.b.foes.size()==62,"packs")
    j.b.foes.clear()
    check(j.notes.is_empty(),"no start reveal")
    for f in j.nodes:
        if f.type=="sample" and f.kind=="rare":
            check(not f.live and not f.known,"no distant treasure")
            at(f.pos-f.dir*2.)
            j.inspect()
            check(not f.live and not f.known,"rock")
            j.scan=0.
            at(f.at)
            check(f.live and not f.known,"hint")
            j.inspect()
            check(f.known and j.notes.has(f.id),"scan")
            j.scan=0.
    var seam=sample("seam")
    at(seam.at)
    j.b.take(3)
    j.use(seam)
    check(j.b.worker==3 and j.b.active!=3,"release")
    for i in 12:step()
    j.cancel_job()
    var progress=seam.progress
    step()
    check(progress>0 and seam.progress==progress and j.b.worker==-1,"pause mining")
    at(seam.at)
    j.b.take(3)
    j.use(seam)
    j.wave_timer=-1.
    for i in 331:step()
    check(j.b.worker==-1 and seam.empty and j.bag.get("rare")==2,"completion")
    j.use(seam)
    check(j.b.worker==-1 and j.bag.get("rare")==2,"once")
    check(j.collect("iron",12)==4 and j.carrying.x==26,"weight")
    check(j.collect("rare",1)==0,"overload")
    j.drop("iron")
    check(j.carrying.x==20 and j.drops.size()==1,"leave")
    at(seam.at)
    j.use(j.drops[0])
    check(j.carrying.x==26 and j.drops[0].qty==0,"retrieve")
    j.b.heroes[2].hp=0.
    at(g.places.mouth)
    j.use(j.focus)
    check(j.b.heroes[2].hp>0,"help")
    j.use(j.focus)
    check(j.escaped,"extraction")
    ledger.arrive(j,false)
    check(ledger.price(ledger.state.cargo)==168,"quote")
    ledger.sell()
    check(ledger.state.purse==26 and ledger.state.fund==38,"shares")
    ledger.sell()
    check(ledger.state.fund==38,"double sale")
    ledger.service("home")
    ledger.service("hire")
    ledger.service("rest")
    check(ledger.state.purse==18 and ledger.state.hired and ledger.state.rested,"town")
    j=Journey.new()
    j.setup(g,ledger)
    check(j.limit.x==42 and sample("seam").empty and sample("seam").known,"revisit")
    j.b.foes.clear()
    for where in ["fork","turn","high","niche","bridge","arch","bank","guard","watch"]:
        j.b.order([j.b.active],g.places[where])
        for k in 800:
            step()
            if not j.hero().goal.is_finite():break
        check(j.hero().pos.distance_to(g.places[where])<1.,"walk "+where)
    print("OUT ",j.time,"s trace points ",j.footsteps.size()," cells ",j.visited.size())
    j.homeward()
    for i in 3200:
        step()
        if not j.following:break
    check(j.hero().pos.distance_to(g.places.mouth)<3.,["return",j.hero().pos,j.logbook.slice(0,4)])
    ledger.arrive(j,true)
    j=Journey.new()
    j.setup(g,ledger)
    check(not sample("seam").empty and not ledger.state.hired and j.limit.x==26,"recovery")
    print("JOURNEY checks ",checks," fails ",faults)
    quit(1 if faults else 0)
