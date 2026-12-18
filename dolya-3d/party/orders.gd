extends Control
# Route marks are drawn only on accepted, scouted paths.
const INKS:=[Color("ffb977"),Color("89e9bf"),Color("cfb2ff")]
var scene
func _draw():
	if not scene.trial: return
	var camera:Camera3D=scene.camera
	var party=scene.party
	var size_px:=get_viewport_rect().size
	for i in party.ids():
		var w=party.march.squad[i]
		var goals:PackedVector2Array=[]
		var number:=0
		var ink:Color=INKS[i]
		for order in w.orders:
			if not order.has("dots"):
				var dots:=PackedVector3Array()
				var from:Vector2=order.start
				var remaining:=PackedFloat32Array()
				var total:=0.
				for to in order.path:
					var n:=ceili(from.distance_to(to)/.75)
					for k in n:
						var v:=from.lerp(to,float(k)/n)
						remaining.append(total+from.distance_to(v))
						dots.append(party.sight.trail.floor_at(v)+Vector3.UP*.12)
					total+=from.distance_to(to)
					from=to
				order.dots=dots
				order.end3=party.sight.trail.floor_at(from)+Vector3.UP*.12
				order.total=total
				order.distances=remaining
			var skip:int=order.distances.bsearch(order.total-order.left)
			for k in range(maxi(0,skip),order.dots.size()):
				var v:Vector3=order.dots[k]
				if v.distance_to(w.model.position)<.85: continue
				var p:=camera.unproject_position(v)
				if not Rect2(Vector2.ZERO,size_px).has_point(p): continue
				draw_circle(p,2.4,Color(0,0,0,.52),true,-1,true)
				draw_circle(p,1.5,ink,true,-1,true)
			goals.append(camera.unproject_position(order.end3))
		number=0
		for goal in goals:
			number+=1
			draw_circle(goal,10.,Color("101c28e0"),true,-1,true)
			draw_arc(goal,10.,0.,TAU,32,ink,1.8,true)
			draw_string(ThemeDB.fallback_font,goal+Vector2(-10,5),str(number),HORIZONTAL_ALIGNMENT_CENTER,20,13,ink)
