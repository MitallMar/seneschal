extends Node3D
const Source=preload("res://hound.gd")
var body
var sk:Skeleton3D
var clip:String="run"
var index:Dictionary
var book:Dictionary
var mesh:MeshInstance3D
var mode="original"
func setup(info:Dictionary,motion:Dictionary):
    index=info
    book=motion
    body=Source.new()
    add_child(body)
    body.setup(info.file,"",book)
    sk=body.skeleton
    mesh=body.meshes[0]
    return self

func seek(frame:float):
    return body.pose(clip,frame/60.)

static func data(chapter:String)->Dictionary:
    return Source.data(chapter)
