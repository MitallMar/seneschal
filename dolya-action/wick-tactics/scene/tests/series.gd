extends SceneTree
var failures=0
var checks=0

func expect(ok,label):
    checks+=1
    if not ok:
        failures+=1
        if failures<=8:print("FAIL ",label)

func _initialize():
    var g=preload("res://ground.gd").new()
    if not g.load_map():quit(1);return
    var e=preload("res://tactics.gd").new()
    if not e.setup(g):quit(2);return
    var wins=0
    var samples=[]
    for trial in 8:
        var layout=trial%2
        var wounded=bool(trial&2)
        var deep=bool(trial&4)
        var results={}
        for seed_id in range(10):
            e.reset(layout,seed_id,deep,wounded)
            e.start()
            e.auto_party=true
            e.settings.stop=false
            for n in 1100:
                e.impacts.clear()
                if e.phase=="over":break
                if not e.run_next():
                    expect(false,"no actor")
                    break
                for u in e.units:
                    if not e.alive(u.id):continue
                    expect(e.map.open(u.pos,u.id),"overlap %d"%u.id)
                    expect(u.hp<=u.max_hp and u.ap>=0 and u.rp>=0 and u.mp>=0,"budget")
            expect(e.phase=="over" and e.finished!="night","finish")
            if e.finished in ["won","single"]:wins+=1
            samples.append([trial,seed_id,e.finished,e.turn,e.mined,e.tally.falls,e.tally.lost,e.tally.wards,e.tally.interrupted,e.tally.escaped])
            results[e.finished]=results.get(e.finished,0)+1
        print("TRIAL ",trial," ",results)
    for n in range(4):
        e.reset(0,n)
        e.start()
        e.request_withdraw()
        for k in 800:
            if e.phase=="over":break
            e.run_next()
        print("EXIT ",e.turn," ",e.finished," escaped=",e.tally.escaped)
        expect(e.finished=="fled" and e.tally.escaped>0,"exit group")
    var file=FileAccess.open("user://series.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(samples))
    file.close()
    print("WICK_SERIES wins=",wins," checks=",checks," failures=",failures)
    quit(1 if failures>0 else 0)
