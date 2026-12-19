extends SceneTree
## Follow only the indicated bearing (with and without eight-direction quantization).
## Ignore combat in this test so a navigation stall can be isolated.
var g=preload("res://ground.gd").new()
var ledger=preload("res://campaign.gd").new()
var Journey=preload("res://journey.gd")
var faults=0

func follow(id,quant):
    ledger.state.path_id=id
    var j=Journey.new()
    j.setup(g,ledger)
    j.b.foes.clear()
    var c=j.errands
    var initial=c.index
    var t=0
    var dist=0.
    var here=j.hero().pos
    var touched=[]
    for i in 3000:
        here=j.hero().pos
        var bearing=here.direction_to(c.next)
        if quant:bearing=Vector2.RIGHT.rotated(snappedf(bearing.angle(),PI*.25))
        j.hero().pos=g.move_body(here,bearing*minf(1.,here.distance_to(c.next)))
        dist+=j.hero().pos.distance_to(here)
        c.navigate(j)
        if c.destination not in touched:touched.append(c.destination)
        if c.index!=initial:
            initial=c.index
            t=0
        if c.index>=c.road.size() and c.distance<3.:
            print("REACHED id ",id," quant ",quant," length ",roundi(dist)," sights ",touched)
            return
        t+=1
        if t>=45:
            print("BLOCK id ",id," quant ",quant," at ",here," before ",c.next," clear ",g.clear(here,c.next)," stage ",c.index,"/",c.road.size()," near ",c.destination, " visited ",touched)
            break
    faults+=1

func _initialize():
    ledger.disk=false
    if not g.load_map():quit(1);return
    for i in 3:
        for quant in [false,true]:follow(i,quant)
    print("GUIDE failures ",faults)
    quit(1 if faults else 0)
