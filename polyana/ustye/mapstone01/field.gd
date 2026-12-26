extends RefCounted

const DIR := [Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT,Vector2i.UP]
const A := Vector2i(395,543)
const B := Vector2i(396,542)
const SIDE := Vector2i(382,528)
const HALL := Vector2i(390,553)
var data:Dictionary
var origin:Vector2i
var size:Vector2i
var offset:Vector2
var step:float
var mat:PackedByteArray
var dm:PackedInt32Array
var links:PackedByteArray
var paths:Array=[]
var lines:Array=[]
var haulable:Array[bool]=[]

func _init():
    data=JSON.parse_string(FileAccess.get_file_as_string("res://data.json"))
    origin=Vector2i(data.origin[0],data.origin[1])
    size=Vector2i(data.size[0],data.size[1])
    step=data.step
    offset=(Vector2(origin)+Vector2(size)*.5)*step
    mat=PackedByteArray(data.mat)
    dm=PackedInt32Array(data.dm)
    links=PackedByteArray(data.links)
    for ends in [[A,B],[SIDE,HALL]]:
        var path:=route(ends[0],ends[1],0)
        paths.append(path)
        lines.append(round_path(path))
        var back:=true
        for i in range(path.size()-1,0,-1):
            if not allowed(path[i],DIR.find(path[i-1]-path[i]),4):
                back=false
        haulable.append(back)

func index(c:Vector2i)->int:
    var q:=c-origin
    return q.x+q.y*size.x if q.x>=0 and q.x<size.x and q.y>=0 and q.y<size.y else -1

func tile(c:Vector2i)->int:
    var i:=index(c)
    return mat[i] if i>=0 else -1

func center(c:Vector2i)->Vector2:
    return (Vector2(c)+Vector2(.5,.5))*step-offset

func cell(pos:Vector2)->Vector2i:
    return Vector2i(((pos+offset)/step).floor())

func allowed(c:Vector2i,k:int,load_bit:int)->bool:
    var i:=index(c)
    return i>=0 and index(c+DIR[k])>=0 and (links[i]&(1<<(k+load_bit)))!=0

func route(start:Vector2i,target:Vector2i,load_bit:int)->Array[Vector2i]:
    var queue:Array[Vector2i]=[start]
    var prev:={start:start}
    var head:=0
    var path:Array[Vector2i]=[]
    if tile(start)!=1 or tile(target)!=1:return path
    while head<queue.size():
        var c:=queue[head]
        head+=1
        if c==target:break
        for k in 4:
            var q:Vector2i=c+DIR[k]
            if not prev.has(q) and allowed(c,k,load_bit):
                prev[q]=c
                queue.append(q)
    if not prev.has(target):return path
    var u:=target
    while u!=start:
        path.push_front(u)
        u=prev[u]
    path.push_front(start)
    return path

# A fillet lives inside the turn cell. It never connects diagonal neighbours.
func round_path(path:Array[Vector2i])->Curve2D:
    var line:=Curve2D.new()
    line.bake_interval=.04
    line.add_point(center(path[0]))
    for i in range(1,path.size()-1):
        var a:=center(path[i])
        var f:=Vector2(path[i]-path[i-1])
        var g:=Vector2(path[i+1]-path[i])
        if f==g:continue
        line.add_point(a-.77*f,Vector2.ZERO,.42*f)
        line.add_point(a+.77*g,-.42*g,Vector2.ZERO)
    line.add_point(center(path[-1]))
    return line

# Demonstration only. The camera and the graphical cut are never inputs.
func sees(eye:Vector2,goal:Vector2)->bool:
    var dist:=eye.distance_to(goal)
    if dist>8.5:return false
    var n:=maxi(1,ceili(dist/.06))
    var last:=cell(eye)
    for j in range(1,n+1):
        var c:=cell(eye.lerp(goal,float(j)/n))
        if tile(c)<=0:return false
        if c.x!=last.x and c.y!=last.y:
            if tile(Vector2i(last.x,c.y))<=0 or tile(Vector2i(c.x,last.y))<=0:return false
        last=c
    return true
