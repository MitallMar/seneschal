extends SceneTree
var game
var fails=0
var checks=0

func expect(ok,label):
    checks+=1
    if not ok:
        print("WICK_FAIL ",label)
        fails+=1

func flush():
    for k in 70:
        if game.jobs.is_empty() or game.prompt:return
        game.step()
    expect(false,"action never resolved")

func command(id,verb,point=Vector2.INF,target=-1):
    expect(game.apply_order(id,verb,point,target),verb)
    flush()

func fresh(deep=false):
    game.settings.ignore=false
    game.settings.prompt=false
    game.reset(0,0,deep)
    game.start()

func skip_to(i):
    for k in 12:
        if i in game.group:
            game.choose(i)
            return
        game.pass_turn(game.active)
    expect(false,"missing hero %d"%i)

func timing():
    fresh()
    var u=game.units[2]
    var dest=game.map.at(.2,7.3)
    command(2,"walk",dest)
    command(2,"tech",game.units[10].pos,10)
    var left=u.mp
    u.rp=0
    expect(absf(left-5.6)<.01 and u.ap==1,"movement and AP independent")
    expect(game.choose(0) and game.choose(2) and u.ap==1 and u.mp==left,"swap")
    expect(not game.choose(5) and not game.postpone(2,0),"no skipping enemy on switch")
    expect(game.postpone(2,6) and game.order.slice(0,3)==[0,6,2],"move after enemy")
    skip_to(2)
    expect(u.ap==1 and u.mp==left and u.rp==0 and u.tech,"no replenishment")
    expect(not game.postpone(2,7),"no second wait")
    game.pass_turn(2)
    skip_to(2)
    expect(game.turn==2 and game.order[2]==2 and u.ap==2 and u.rp==1,"order persists")
    fresh()
    expect(game.postpone(2,11),"move to end")
    skip_to(2)
    game.pass_turn(2)
    expect(game.turn==2 and game.active==0 and game.order[-1]==2,"no double")
    fresh(true)
    expect(game.postpone(2,11,true),"special wait")
    skip_to(2)
    game.pass_turn(2)
    expect(game.turn==2 and game.active==2 and not game.postpone(2,11,true),"one double only")

func prepare_shield():
    fresh()
    var row=game.units
    for v in row:v.rp=0
    row[0].rp=1
    row[0].pos=game.map.at(0.,6.)
    row[0].guard_dir=game.map.across
    var i=0
    for target in [3,4,5]:
        row[target].pos=game.map.at(1.3,4.+i*2.)
        row[target].work=false
        row[6+i].pos=game.map.at(2.84,4.+i*2.)
        i+=1
    game.choose(0)

func protection():
    var row=game.units
    for budget in 3:
        prepare_shield()
        if budget==1:command(0,"reserve")
        elif budget==2:command(0,"all")
        expect(row[0].ap==2-budget and row[0].rp==1+budget,"shield cost")
        for i in 3:game.defence({"id":6+i,"target":3+i})
        expect(game.tally.wards==budget+1 and row[0].rp==0 and game.tally.lost==32*(2-budget),"three attacks "+str(budget))
    prepare_shield()
    game.settings.prompt=true
    game.defence({"id":6,"target":3})
    expect(not game.prompt.is_empty() and row[0].rp==1,"ask")
    expect(game.answer("skip") and row[0].rp==1 and game.tally.lost==32,"refuse")
    game.defence({"id":7,"target":4})
    expect(game.answer("save") and row[0].rp==0 and game.tally.wards==1,"save")
    prepare_shield()
    row[0].guard_dir=-game.map.across
    game.defence({"id":6,"target":3})
    expect(game.tally.wards==0 and game.tally.lost==32,"rear")
    prepare_shield()
    game.settings.ignore=true
    game.defence({"id":7,"target":4})
    expect(game.tally.wards==0,"off")
    prepare_shield()
    game.veteran=true
    row[0].ap=0
    row[0].mp=0.
    row[0].rp=0
    game.defence({"id":7,"target":4})
    expect(game.prompt.get("savior",-1)==0 and game.answer("save"),"master once")
    expect(row[0].ap==0 and row[0].mp==0. and row[0].rp==0 and game.tally.lost==0,"master keeps budgets")
    game.defence({"id":6,"target":3})
    expect(not game.prompt and game.tally.lost>0,"no next master")

func special():
    fresh()
    var r=game.units
    var bank=game.map
    r[6].pos=bank.at(4.,7.3)
    var close=game.plan(2,"walk",bank.at(-2.,7.3))
    expect(close.ok and close.risk==[6],"opportunity forecast")
    command(2,"sprint")
    command(2,"walk",bank.at(-2.,7.3))
    expect(game.tally.lost==0 and r[6].rp==1,"withdraw safely")
    fresh()
    r[6].pos=bank.at(4.,7.3)
    command(2,"walk",bank.at(-2.,7.3))
    expect(game.tally.wards==1 and game.tally.lost==0 and r[6].rp==0 and r[0].rp==0,"opportunity covered")
    fresh()
    r[6].pos=bank.at(4.,7.3)
    r[0].rp=0
    command(2,"walk",bank.at(-2.,7.3))
    expect(game.tally.lost==18 and r[6].rp==0,"opportunity uncovered")
    fresh()
    r[2].rp=0
    command(2,"watch",r[10].pos)
    var target=r[2].pos+r[2].pos.direction_to(r[10].pos)*1.5
    expect(game.trap_on_path(r[10],[target],[]).get("watch",false),"watch is not rp")
    var was=r[10].hp
    game.jobs.append({"op":"ready","id":10,"by":2,"watch":true})
    flush()
    expect(r[10].hp<was and r[2].watch==Vector2.ZERO and r[2].rp==0,"watch shot")
    fresh()
    r[9].pos=bank.at(8.,6.)
    r[9].wind=true
    r[9].aim=r[3].pos
    r[9].radius=2.42
    command(2,"tech",r[9].pos,9)
    expect(not r[9].wind and game.tally.interrupted==1,"cancel bell")
    fresh()
    var hp=r[3].hp
    r[9].wind=true
    r[9].aim=r[3].pos
    r[9].radius=2.42
    r[3].pos=bank.at(-5.,8.)
    game.shot_zone(9)
    expect(r[3].hp==hp and not r[9].wind,"fixed AOE")
    fresh()
    skip_to(4)
    command(4,"tech",r[6].pos,6)
    expect(r[6].pin and r[4].charges==1 and r[4].ap==0,"frost")
    skip_to(3)
    command(3,"mine")
    game.pass_turn(3)
    skip_to(3)
    command(3,"break")
    expect(game.mined==1 and r[3].ap==2 and not r[3].work,"break keeps progress")
    command(3,"mine")
    expect(game.mined==2,"resume work")
    fresh()
    skip_to(5)
    game.damage(4,200)
    expect(r[4].hp==0,"fall")
    command(5,"tech",r[4].pos,4)
    expect(r[4].hp==42 and r[5].charges==1,"rise")
    command(5,"aid",r[4].pos,4)
    expect(r[4].hp==74 and game.tally.bandages==1,"bandage")
    fresh()
    for i in range(6,12):game.damage(i,999)
    game.outcome()
    expect(game.finished=="won" and game.mined==3,"no incentive to stall")
    fresh()
    r[3].work=false
    for i in range(6,12):game.damage(i,999)
    game.outcome()
    expect(game.finished=="single","one after interrupted mining")
    fresh()
    for i in 6:game.damage(i,999)
    game.outcome()
    expect(game.finished=="lost","defeat")

func _initialize():
    var g=preload("res://ground.gd").new()
    if not g.load_map():quit(1);return
    game=preload("res://tactics.gd").new()
    if not game.setup(g):quit(2);return
    timing()
    protection()
    special()
    print("WICK_RULES checks=",checks," failures=",fails)
    quit(1 if fails else 0)
