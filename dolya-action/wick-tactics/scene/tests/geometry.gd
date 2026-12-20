extends SceneTree
func _initialize():
    var g=preload("res://ground.gd").new()
    if not g.load_map():quit(1);return
    var e=preload("res://encounter.gd").new()
    if not e.setup(g):quit(2);return
    var fail=0
    var longest=0.
    for n in 10:
        for i in [0,1]:
            e.reset(i,n)
            for u in e.units:
                var dest=e.map.free_near(e.map.exit_at,u.id)
                var path=e.map.path(u.pos,dest,u.id)
                if not u.pos.is_finite() or not e.map.open(u.pos,u.id) or not path or not e.map.valid(u,path):
                    fail+=1
                    print("STUCK ",n," ",i," ",u.name," ",u.pos)
                else:longest=maxf(longest,e.map.length(u.pos,path))
    print("GEOMETRY first bank=",e.map.home," max road=",longest," failures=",fail)
    quit(1 if fail else 0)
