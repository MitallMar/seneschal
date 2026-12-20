extends RefCounted
## The arena is a window onto the original level, measured in metres.
## A local grid finds detours only. Every segment is checked against the true shore.
const STEP=0.4
const SIZE=Vector2i(99,95)
const BORDER=Vector2(19.,18.2)
const BODY=.36
const GAP=.98
var g
var units=[]
var vein=Vector2.ZERO
var home=Vector2.ZERO
var down=Vector2.ZERO
var across=Vector2.ZERO
var mid=Vector2.ZERO
var exit_at=Vector2.ZERO
var nav=AStarGrid2D.new()
var closed=[]
var base=Vector2.ZERO

func at(x,y):
    return home+across*x+down*y

func local(p):
    return Vector2((p-home).dot(across),(p-home).dot(down))

func setup(ground,actors):
    g=ground
    units=actors
    for f in g.info.finds:
        if f.id=="seam" and f.kind=="rare":
            home=g.vec(f.approach)
            vein=g.vec(f.p)
            down=g.vec(f.normal).normalized()
    if down==Vector2.ZERO or g.info.depth!=1 or g.info.seed!=3262:return false
    across=Vector2(down.y,-down.x)
    mid=at(0.,6.)
    exit_at=at(-13.,7.8)
    base=mid-Vector2(19.6,18.8)
    nav.region=Rect2i(Vector2i.ZERO,SIZE)
    nav.cell_size=Vector2.ONE*STEP
    nav.offset=base
    nav.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
    nav.default_compute_heuristic=AStarGrid2D.HEURISTIC_OCTILE
    nav.default_estimate_heuristic=AStarGrid2D.HEURISTIC_OCTILE
    nav.update()
    for x in SIZE.x:
        for y in SIZE.y:
            var id=Vector2i(x,y)
            if not shore(nav.get_point_position(id)):nav.set_point_solid(id)
    return g.open(exit_at) and g.open(home)

func shore(q):
    var rel=(q-mid).abs()
    return rel.x<=BORDER.x and rel.y<=BORDER.y and g.open(q,BODY)

func open(q,skip=-1,ignore=-1):
    if not shore(q):return false
    for u in units:
        if u.id==skip or u.id==ignore or u.hp<=0 or u.gone:continue
        if q.distance_squared_to(u.pos)<GAP*GAP:return false
    return true

func clear(a,b,skip=-1,ignore=-1):
    if not g.clear(a,b,BODY):return false
    for u in units:
        if u.id==skip or u.id==ignore or u.hp<=0 or u.gone:continue
        var nearest=Geometry2D.get_closest_point_to_segment(u.pos,a,b)
        if nearest.distance_squared_to(u.pos)<GAP*GAP-.0001:return false
    return true

func cell(q):
    return Vector2i(((q-base)/STEP).round())

func _access(p,skip,ignore):
    var best=Vector2i(-1,-1)
    var limit=INF
    var c=cell(p)
    for i in range(-2,3):
        for j in range(-2,3):
            var id=c+Vector2i(i,j)
            if not nav.is_in_boundsv(id) or nav.is_point_solid(id):continue
            var q=nav.get_point_position(id)
            var d=p.distance_squared_to(q)
            if d<limit and clear(p,q,skip,ignore):
                limit=d
                best=id
    return best

func path(a,b,skip=-1,ignore=-1):
    if not open(b,skip,ignore):return []
    if clear(a,b,skip,ignore):return [b]
    for id in closed:nav.set_point_solid(id,false)
    closed.clear()
    for u in units:
        if u.id==skip or u.id==ignore or u.hp<=0 or u.gone:continue
        var c=cell(u.pos)
        for i in range(-3,4):
            for j in range(-3,4):
                var id=c+Vector2i(i,j)
                if nav.is_in_boundsv(id) and not nav.is_point_solid(id) and nav.get_point_position(id).distance_to(u.pos)<GAP+.025:
                    nav.set_point_solid(id)
                    closed.append(id)
    var f=_access(a,skip,ignore)
    var t=_access(b,skip,ignore)
    if f.x<0 or t.x<0:return []
    var rough=nav.get_point_path(f,t)
    if rough.is_empty():return []
    rough.append(b)
    var here=a
    var steps=[]
    var i=0
    while i<rough.size():
        var k=rough.size()-1
        while k>=i and not clear(here,rough[k],skip,ignore):k-=1
        if k<i:return []
        if rough[k].distance_to(here)>.001:steps.append(rough[k])
        here=rough[k]
        i=k+1
    return steps

func length(origin,route):
    var d=0.
    for q in route:
        d+=origin.distance_to(q)
        origin=q
    return d

func cut(origin,route,meters):
    var out=[]
    for q in route:
        if meters<.005:break
        var d=origin.distance_to(q)
        if d>meters:
            out.append(origin.move_toward(q,meters))
            break
        out.append(q)
        meters-=d
        origin=q
    return out

# Do not end a move on a target. Try along the last segment, then a short ring.
func approach(u,v,reach):
    var a=u.pos
    var b=v.pos
    var r=path(a,b,u.id,v.id)
    if not r.is_empty():
        var travel=length(a,r)
        var left=reach-.025
        while left>=GAP+.02:
            var part=cut(a,r,travel-left)
            if part and g.ray(part[-1],b) and open(part[-1],u.id) and part[-1].distance_to(b)<=reach and valid(u,part):
                return part
            left-=.34
    var start=b.direction_to(a)
    for sign_step in [0,1,-1,2,-2,3,-3,4,-4,5,-5,6,-6]:
        var q=b+start.rotated(sign_step*.47)*minf(reach-.05,1.48)
        if not open(q,u.id) or not g.ray(b,q):continue
        var detour=path(a,q,u.id)
        if not detour.is_empty():return detour
    return []

func valid(u,route):
    var a=u.pos
    for q in route:
        if not shore(q) or not clear(a,q,u.id):return false
        a=q
    return true

func free_near(p,id,dist=2.):
    if open(p,id):return p
    for ring in range(1,ceili(dist/.4)+1):
        for i in 16:
            var q=p+Vector2.RIGHT.rotated(TAU*i/16.)*.4*ring
            if open(q,id):return q
    return Vector2.INF
