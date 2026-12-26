extends Node3D
## The Action01 presentation module sees only the study's floor and four travellers.
var cast
var terrain
var roster:Array=[]
var ids:=[0,1,4,5]
var positions:Array[Vector2]=[]
var old_hound:=true

func start(floor_source,coords:Array[Vector2],face_to:Vector2,with_hound:=true):
    terrain=floor_source
    positions=coords.duplicate()
    cast=preload("res://actors.gd").new()
    add_child(cast)
    cast.setup(self)
    old_hound=with_hound
    for i in ids.size():
        roster.append({"id":ids[i],"pos":coords[i],"face":coords[i].direction_to(face_to),"packed":true})
    if old_hound:
        roster.append({"id":6,"kind":"hound","pos":face_to,"face":face_to.direction_to(coords[1])})
    tick(.01)

func tick(dt:float):
    cast.update_view(roster,-1,[],[],dt)
    for f in cast.figures.values():
        f.ring.visible=false
        if f.warning:f.warning.visible=false

func ray(_from:Vector2,_to:Vector2)->bool:
    return true

func altitude(p:Vector2)->float:
    return terrain.altitude(p.x,p.y)

func point(p:Vector2,lift:=0.)->Vector3:
    return Vector3(p.x,altitude(p)+lift,p.y)

func inspect():
    for k in cast.figures:
        var bounds:=AABB()
        var first:=true
        for mesh in cast.figures[k].part.values():
            if not mesh.visible or not mesh.layers: continue
            var box:AABB=mesh.global_transform * mesh.get_aabb()
            if first:bounds=box
            else:bounds=bounds.merge(box)
            first=false
        print("CAL ",k," extents=",bounds.size," floor=",bounds.position.y-cast.figures[k].node.position.y)
