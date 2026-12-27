extends "res://stage.gd"

var tick=0
func _process(_dt):
    tick+=1
    if tick in [3,8,13,18,23]:
        root.size=Vector2i(471+tick,339+2*tick)
        print("RESIZE ",tick," ",root.size)
    return false
