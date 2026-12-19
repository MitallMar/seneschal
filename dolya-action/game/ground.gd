extends RefCounted
## Geometry in metres. Vector2.x goes east, Vector2.y goes south. No camera dependence.
const ROCK=0
const FLOOR=1
const WATER=2
const DROP=3
const RIFT=4
const DECK=5
const RADIUS=0.36
var info={}
var w=0
var h=0
var scale_m=2.5
var extent=Vector2.ZERO
var tile=PackedByteArray()
var high=PackedByteArray()
var links=PackedByteArray()
var places={}
var grid=AStarGrid2D.new()

func load_map(file="res://level.bin"):
    var f=FileAccess.open(file,FileAccess.READ)
    if f==null or f.get_buffer(4).get_string_from_ascii()!="ACT1":return false
    var size=f.get_32()
    if size<=0 or size>1000000:return false
    var header=JSON.parse_string(f.get_buffer(size).get_string_from_utf8())
    if not header is Dictionary or header.get("schema")!="action.layer.1":return false
    info=header
    w=int(info.w)
    h=int(info.h)
    scale_m=float(info.step)
    var n=w*h
    if w<1 or h<1 or n>2000000 or scale_m<=0 or f.get_length()-f.get_position()!=n*3:return false
    tile=f.get_buffer(n)
    high=f.get_buffer(n)
    links=f.get_buffer(n)
    extent=Vector2(w,h)*scale_m
    places.clear()
    for id in info.places:places[id]=vec(info.places[id])
    grid.region=Rect2i(0,0,w,h)
    grid.offset=Vector2.ONE*scale_m*.5
    grid.cell_size=Vector2.ONE*scale_m
    grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
    grid.default_compute_heuristic=AStarGrid2D.HEURISTIC_OCTILE
    grid.default_estimate_heuristic=AStarGrid2D.HEURISTIC_OCTILE
    grid.update()
    # Row runs avoid per-tile calls for long stretches of rock.
    var dry=0
    for z in h:
        var a=-1
        for x in w+1:
            if x<w and not links[x+w*z]:
                if a<0:a=x
            else:
                if x<w:dry+=1
                if a>=0:
                    grid.fill_solid_region(Rect2i(a,z,x-a,1))
                    a=-1
    return dry==info.ground_count

static func vec(coords):
    return Vector2(coords[0],coords[1])

func id_at(x:int,z:int)->int:
    return x+w*z if x>=0 and x<w and z>=0 and z<h else -1

func grid_pos(p:Vector2)->Vector2i:
    return Vector2i(floori(p.x/scale_m),floori(p.y/scale_m))

func index(p:Vector2)->int:
    return id_at(floori(p.x/scale_m),floori(p.y/scale_m))

func center(i:int)->Vector2:
    return (Vector2(i%w,floori(i/float(w)))+Vector2(.5,.5))*scale_m

func get_kind(p:Vector2)->int:
    var i=index(p)
    return tile[i] if i>=0 else ROCK

func drycell(x:int,z:int)->bool:
    return x>=0 and z>=0 and x<w and z<h and links[x+w*z]!=0

func open(p:Vector2,margin:float=RADIUS)->bool:
    if minf(p.x,p.y)<margin or p.x+margin>=extent.x or p.y+margin>=extent.y:return false
    var x=floori((p.x-margin)/scale_m)
    var y=floori((p.y-margin)/scale_m)
    var v=floori((p.x+margin)/scale_m)
    var u=floori((p.y+margin)/scale_m)
    return links[x+w*y]!=0 and links[v+w*y]!=0 and links[x+w*u]!=0 and links[v+w*u]!=0

func nearest(origin:Vector2,distance:float=9.,margin:float=RADIUS)->Vector2:
    if open(origin,margin):return origin
    var p=grid_pos(origin)
    var reach=ceili(distance/scale_m)+1
    var d=distance*distance
    var found=Vector2.INF
    for y in range(p.y-reach,p.y+reach+1):
        for x in range(p.x-reach,p.x+reach+1):
            if not drycell(x,y):continue
            var point=center(x+y*w)
            var ds=point.distance_squared_to(origin)
            if ds<=d and open(point,margin):
                d=ds
                found=point
    return found

func floor_y(i:int,base:float=0.)->float:
    return (high[i]-96)*.1 if i>=0 and i<high.size() and links[i] else base

func corner(x:int,z:int)->float:
    var mass=0.
    var count=0
    for u in [z-1,z]:
        for v in [x-1,x]:
            if drycell(v,u):
                mass+=high[v+u*w]-96
                count+=1
    return mass*.1/count if count else -.6

# Triangles are NW, SW, SE and NW, SE, NE. Use the same diagonals for rendering.
func altitude(p:Vector2)->float:
    var uv=p/scale_m
    var x=floori(uv.x)
    var y=floori(uv.y)
    var a=uv.x-x
    var b=uv.y-y
    var nw=corner(x,y)
    var se=corner(x+1,y+1)
    if b>=a:return nw*(1.-b)+corner(x,y+1)*(b-a)+se*a
    return nw*(1.-a)+corner(x+1,y)*(a-b)+se*b

func point(p:Vector2,lift:float=0.)->Vector3:
    return Vector3(p.x,altitude(p)+lift,p.y)

func move_body(origin:Vector2,delta:Vector2,margin:float=RADIUS)->Vector2:
    var n=maxi(1,ceili(delta.length()/.28))
    var p=origin
    var step=delta/n
    for i in n:
        var q=p+step
        if open(q,margin):
            p=q
        elif open(Vector2(q.x,p.y),margin) and (absf(step.x)>=absf(step.y) or not open(Vector2(p.x,q.y),margin)):
            p.x=q.x
        elif open(Vector2(p.x,q.y),margin):
            p.y=q.y
    return p

func _pass(c:Vector2i,sight:bool)->bool:
    if c.x<0 or c.y<0 or c.x>=w or c.y>=h:return false
    var k=c.x+c.y*w
    return tile[k]!=ROCK if sight else links[k]!=0

# Exact ray through grid boundaries, including corner contact. Viewing across water is allowed.
func ray(a:Vector2,b:Vector2,sight:bool=true)->bool:
    var start=a/scale_m
    var end=b/scale_m
    var c=Vector2i(start.floor())
    var goal=Vector2i(end.floor())
    if not _pass(c,sight) or not _pass(goal,sight):return false
    var d=end-start
    var sx=signi(goal.x-c.x)
    var sy=signi(goal.y-c.y)
    var dx=absf(1./d.x) if sx else INF
    var dy=absf(1./d.y) if sy else INF
    var x=absf(start.x-(c.x+(1 if sx>0 else 0)))*dx if sx else INF
    var y=absf(start.y-(c.y+(1 if sy>0 else 0)))*dy if sy else INF
    var count=absi(goal.x-c.x)+absi(goal.y-c.y)
    while c!=goal and count>0:
        if c.x==goal.x:x=INF
        if c.y==goal.y:y=INF
        if absf(x-y)<0.000001:
            if not (_pass(c+Vector2i(sx,0),sight) and _pass(c+Vector2i(0,sy),sight)):return false
            c+=Vector2i(sx,sy)
            x+=dx
            y+=dy
        elif x<y:
            c.x+=sx
            x+=dx
        else:
            c.y+=sy
            y+=dy
        if not _pass(c,sight):return false
        count-=1
    return c==goal

func clear(a:Vector2,b:Vector2,margin:float=RADIUS)->bool:
    if not open(a,margin) or not open(b,margin):return false
    for delta in [Vector2(margin,margin),Vector2(margin,-margin),Vector2(-margin,margin),Vector2(-margin,-margin)]:
        if not ray(a+delta,b+delta,false):return false
    return true

# Result excludes the starting point. For short NPC steering, use clear() first.
func path(a:Vector2,b:Vector2,margin:float=RADIUS)->PackedVector2Array:
    var result=PackedVector2Array()
    if not open(a,margin) or not open(b,margin):return result
    if clear(a,b,margin):
        result.append(b)
        return result
    var all=grid.get_point_path(grid_pos(a),grid_pos(b))
    if all.is_empty():return result
    if not b.is_equal_approx(all[-1]):all.append(b)
    var i=0
    var here=a
    while i<all.size():
        var k=mini(i+24,all.size()-1)
        while k>i and not clear(here,all[k],margin):k-=1
        if not clear(here,all[k],margin):return PackedVector2Array()
        if not here.is_equal_approx(all[k]):result.append(all[k])
        here=all[k]
        i=k+1
    return result
