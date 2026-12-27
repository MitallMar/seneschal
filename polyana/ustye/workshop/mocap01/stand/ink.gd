extends Control
## Canvas-space traces live above the three synchronized 3D views.
var lab
func _draw():
    if lab!=null:
        lab.paint(self)
