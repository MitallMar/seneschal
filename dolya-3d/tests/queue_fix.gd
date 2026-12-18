extends SceneTree

func _initialize():
    run.call_deferred()

func run():
    var scene=load("res://cavern.tscn").instantiate()
    root.add_child(scene)
    var m=scene.party.march
    var ids=[0,1,2]
    assert(m.issue(ids,Vector2(250,138),false)=="")
    assert(m.issue(ids,Vector2(246,128),true)=="")
    assert(m.issue(ids,Vector2(13,13),false)!="")
    var ends=[]
    for w in m.squad:
        assert(w.orders.size()==2)
        ends.append(w.orders.back().goal)
    for i in 12: m.advance(1./60.)
    m.paused=true
    var state=hash([m.elapsed,m.squad[1].pos,m.squad[1].orders])
    m.advance(1./60.)
    assert(state==hash([m.elapsed,m.squad[1].pos,m.squad[1].orders]))
    m.paused=false
    for i in 2000:
        if not m.moving(): break
        m.advance(1./60.)
    assert(not m.moving())
    for i in 3: assert(m.squad[i].pos==ends[i])
    assert(m.issue([1],Vector2(250,138),false)=="")
    for i in 10: m.advance(1./60.)
    m.stop([1])
    var halted=m.squad[1].pos
    m.advance(1./60.)
    assert(m.squad[1].pos==halted)
    assert(m.issue([1],Vector2(250,138),false)=="")
    for i in 2000:
        if not m.moving(): break
        m.advance(1./60.)
    assert(not m.moving())
    assert(m.issue([1],m.squad[1].pos,false)=="")
    m.advance(1./60.)
    assert(not m.moving())
    print("PASS queue, pause, stop, reissue, zero length")
    quit()
