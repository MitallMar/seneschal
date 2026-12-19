extends RefCounted

# -1 talus, 0 rounded, +1 undercut. One district per 125 m square.
# Shift its centre towards the broadest nearby floor, away from junction edges.
const TYPES=[-1,-1,0,1, 0,-1,0,1, 1,0,1,0, 1,0,-1,-1]
const SIDE=201
var values:=PackedFloat32Array()

func build(world)->ImageTexture:
	var centres:=PackedVector2Array()
	for i in TYPES.size():
		var base:=Vector2i(i%4,i/4)*50+Vector2i(25,25)
		var best:=-INF
		var point:=base
		for y in range(base.y-14,base.y+15):
			for x in range(base.x-14,base.x+15):
				if world.field.tile(x,y)!=1: continue
				var offset:=Vector2i(x,y)-base
				var score:=float(world.depths[x+y*SIDE])-.022*offset.length_squared()
				if score>best:
					best=score
					point=Vector2i(x,y)
		centres.append(Vector2(point))
	for y in SIDE:
		for x in SIDE:
			var sum:=0.
			var total:=0.
			for i in centres.size():
				var weight:=exp(-Vector2(x,y).distance_squared_to(centres[i])/435.)
				total+=weight
				sum+=weight*TYPES[i]
			var region:=sum/total
			if world.field.chambers:
				# Carry one profile across the entire rockfall and the fault.
				var p:=Vector2(x,y)
				region=lerpf(-1.,region,smoothstep(18.,34.,p.distance_to(Vector2(49,49))))
				region=lerpf(1.,region,smoothstep(19.,34.,p.distance_to(Vector2(158,131))))
			values.append(region)
	var image:=Image.create_from_data(SIDE,SIDE,false,Image.FORMAT_RF,values.to_byte_array())
	return ImageTexture.create_from_image(image)

func at(pos:Vector2)->float:
	var p:=(pos/2.5).clampf(0.,199.9999)
	var i:=int(p.x)+int(p.y)*SIDE
	var t:=p-p.floor()
	return lerpf(lerpf(values[i],values[i+1],t.x),lerpf(values[i+SIDE],values[i+SIDE+1],t.x),t.y)
