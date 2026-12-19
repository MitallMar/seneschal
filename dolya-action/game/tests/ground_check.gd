extends SceneTree
var g=preload("res://ground.gd").new()
var cases=0
var walked=0.
var rays=0
var failed=0
func check(ok,label):
    if ok:return
    if failed<8:print("FAIL ",label)
    failed+=1

func walk(a,b):
    var route=g.path(a,b)
    cases+=1
    check(not route.is_empty() and route[-1].distance_to(b)<.01,["R",a,b])
    for q in route:
        check(g.clear(a,q),["wall",a,q])
        check(g.ray(a,q),["los",a,q])
        var steps=maxi(1,ceili(a.distance_to(q)/.22))
        for i in steps:
            if not g.open(a.lerp(q,i/float(steps))):
                check(false,["sample",a,q,i])
                break
        walked+=a.distance_to(q)
        a=q

func _initialize():
    var start=Time.get_ticks_msec()
    if not g.load_map():
        print("FAIL load")
        quit(1)
        return
    var home=g.places.mouth if g.info.depth==1 else g.places.up2
    print("READ ",Time.get_ticks_msec()-start,"ms, ",g.extent," m, ",home)
    var circuit=[home,g.places.first,g.places.camp,home]
    if g.info.depth==1:
        circuit=[home,g.places.bank,g.places.hall,home]
        var b=g.places.bridge
        check(g.get_kind(b)==5 and g.clear(b+Vector2.UP*4.,b+Vector2.DOWN*4.),"bridge")
        var p=home
        for k in ["fork","turn","high","niche","bridge","arch","bank","guard","watch","shallows","hall","south","cut","gate","mouth"]:
            var previous=walked
            walk(p,g.places[k])
            check(walked-previous<130.,["detour",k,walked-previous])
            p=g.places[k]
        print("CIRCUIT ",walked)
        for place in g.places.values():
            if place!=home:walk(home,place)
    for i in 3:
        var old=walked
        walk(circuit[i],circuit[i+1])
        print("LEG ",i," ",walked-old)
    var seen=[]
    for f in g.info.finds:
        var p=g.vec(f.approach)
        var face=g.vec(f.p)
        var dir=g.vec(f.normal)
        check(g.open(p) and g.ray(p,face),["approach",f.id])
        check(not g.ray(p,face-dir*2.),["vision leak",f.id])
        check(g.move_body(p,-dir*6.).distance_to(p)<1.02,["tunnel",f.id])
        walk(home,p)
        walk(p,home)
        seen.append(p)
    for nest in g.info.patrols:
        var a=g.vec(nest.home)
        var b=g.vec(nest.to)
        walk(a,b)
        walk(b,a)
        for member in nest.spawn:
            var spawn=g.vec(member)
            check(g.open(spawn) and home.distance_to(spawn)>25.,["invalid start",nest.id,spawn])
            for s in seen: check(s.distance_to(spawn)>2.35,["overlap",nest.id,s,spawn])
            seen.append(spawn)
    var randgen=RandomNumberGenerator.new()
    randgen.seed=747
    while rays<3000:
        var p=Vector2(randgen.randf_range(70,1030),randgen.randf_range(230,838))
        var q=p+Vector2(randgen.randf_range(-50,50),randgen.randf_range(-50,50))
        if not (g.open(p) and g.open(q)):continue
        check(g.ray(p,q)==g.ray(q,p),"reciprocity")
        check(not g.clear(p,q) or g.move_body(p,q-p).distance_to(q)<.05,"steering")
        rays+=1
    print("RESULT legs ",cases," metres ",walked," rays ",rays," fails ",failed," elapsed ",Time.get_ticks_msec()-start)
    quit(1 if failed else 0)
