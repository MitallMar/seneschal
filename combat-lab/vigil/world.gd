extends Node3D
const L=preload("res://land.gd")
var land
var view=preload("res://view.gd").new()
var decor=preload("res://decor.gd").new()
var rock=preload("res://rock.gd").new()
var sun=DirectionalLight3D.new()

func setup(lab):
	land=lab
	add_child(view)
	view.setup(land)
	sun.rotation_degrees=Vector3(-45,-35,0)
	sun.light_energy=1.05
	sun.light_color=Color("ffe1bc")
	sun.shadow_enabled=true
	sun.shadow_bias=.029
	sun.shadow_normal_bias=.58
	sun.directional_shadow_max_distance=163
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.shadow_opacity=.76
	add_child(sun)
	add_child(rock)
	rock.make(land)
	add_child(decor)
	decor.place(land)
