extends "res://world.gd"
func _ready():
	setup(L.new())
	view.centre=L.SITES[1]
	view.sync()
	var dummy=[]
	for _i in 6:dummy.append({"lost":false,"p":view.centre,"hp":1})
	rock.update_eyes(dummy,true,0)
	decor.glimmer(view.centre,true,0)
