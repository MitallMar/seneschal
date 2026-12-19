extends "res://ink.gd"

signal picked(index: int)

var model
var paper := ColorRect.new()
var layer := Control.new()
var zoom := 1.0
var offset := Vector2.ZERO
var bounds := Vector2.ZERO
var changes := false
var anchors := false
var history := false
var past := false
var routes := true
var dragging := false
var travel := 0.0
var hot := -1
var boxes := {}

func _ready() -> void:
	clip_contents = true
	add_child(paper)
	add_child(layer)
	paper.mouse_filter = MOUSE_FILTER_IGNORE
	layer.mouse_filter = MOUSE_FILTER_IGNORE
	layer.draw.connect(overlay)
	resized.connect(sync)
	mouse_exited.connect(func(): point(-1))

func display(data,reset: bool) -> void:
	model = data
	bounds = Vector2(model.w,model.h)
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://atlas.gdshader")
	mat.set_shader_parameter("original",model.tiles[0])
	mat.set_shader_parameter("terrain",model.tiles[model.index])
	mat.set_shader_parameter("relief",model.relief[model.index])
	mat.set_shader_parameter("zones",model.zones)
	mat.set_shader_parameter("grid",bounds)
	paper.material = mat
	hot = -1
	if reset:
		fit()
	else:
		sync()

func factor() -> float:
	return minf((size.x-28)/bounds.x,(size.y-24)/bounds.y)*zoom

func sync() -> void:
	if not model or size.x < 30:
		return
	var actual := bounds*factor()
	var cap := (actual-size).max(Vector2.ZERO)*.5
	if zoom>1:
		cap += size*.32
	offset = offset.clamp(-cap,cap)
	paper.position = (size-actual)*.5+offset
	paper.size = actual
	paper.material.set_shader_parameter("density",factor())
	var index: int = 0 if past else model.index
	paper.material.set_shader_parameter("terrain",model.tiles[index])
	paper.material.set_shader_parameter("relief",model.relief[index])
	paper.material.set_shader_parameter("show_change",changes and not past)
	paper.material.set_shader_parameter("show_fixed",anchors)
	layer.size = size
	layer.queue_redraw()

func screen(p: Vector2) -> Vector2:
	return paper.position+p*factor()

func fit() -> void:
	zoom = 1.0
	offset = Vector2.ZERO
	sync()

func magnify(delta: float,at: Vector2) -> void:
	var old := zoom
	zoom = clampf(zoom*delta,1,55)
	offset = (offset+size/2-at)*(zoom/old)+at-size/2
	sync()

func focus(p: Vector2,span: float) -> void:
	zoom = 1
	zoom = clampf(size.y*model.info.step/span/factor(),1,55)
	offset = (bounds*.5-p)*factor()
	point(-1)
	sync()

func point(i: int) -> void:
	hot = i
	mouse_default_cursor_shape = CURSOR_POINTING_HAND if i>=0 else CURSOR_DRAG
	layer.queue_redraw()

func at_point(p: Vector2) -> int:
	for i in boxes:
		if boxes[i].has_point(p):
			return i
	return -1

func _gui_input(e: InputEvent) -> void:
	if not model or past:
		return
	if e is InputEventMouseButton:
		if e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_UP:
			magnify(1.28,e.position)
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			magnify(1/1.28,e.position)
		elif e.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_MIDDLE]:
			dragging = e.pressed
			if dragging:
				travel = 0
			elif travel < 5 and e.button_index == MOUSE_BUTTON_LEFT:
				var i := at_point(e.position)
				if i>=0:
					picked.emit(i)
		elif e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
			fit()
	elif e is InputEventMouseMotion:
		if dragging and e.button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_MIDDLE):
			travel += e.relative.length()
			offset += e.relative
			sync()
		var i := at_point(e.position)
		if i != hot:
			point(i)

func pin(p: Vector2,i: int) -> void:
	var here: bool = i == model.goal+1
	var text: String = model.frame().marks[i].name
	if i in [6,7]:
		text = "↑ II" if i==6 else "↑ III"
	var c := MINT if i==0 else (GOLD if here else (BLUE if i>5 else FG))
	var fill := c if i==0 or here else (LIT if hot==i else INK)
	var width := ThemeDB.fallback_font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,15).x+20
	var q := p+Vector2(0,-24)
	if q.y<15:
		q.y = p.y+24
	var r := Rect2(q-Vector2(width/2,14),Vector2(width,28))
	boxes[i] = r.grow(3).expand(p).grow(4)
	if anchors and not past and model.index>0 and model.shift(i)>0:
		var old := screen(model.pos(model.info.frames[0].marks[i].cell))
		layer.draw_dashed_line(old,p,BLUE,2,6)
		layer.draw_arc(old,7,0,TAU,32,INK,4,true)
		layer.draw_arc(old,7,0,TAU,32,BLUE,2,true)
	layer.draw_line(p,q,INK,3)
	layer.draw_circle(p,7,INK,true,-1,true)
	layer.draw_circle(p,4.2,c,true,-1,true)
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(7)
	style.border_color = FG if hot==i else (INK if i==0 or here else DIM)
	style.set_border_width_all(2 if hot==i else 1)
	layer.draw_style_box(style,r)
	layer.draw_string(ThemeDB.fallback_font,r.position+Vector2(0,19),text,HORIZONTAL_ALIGNMENT_CENTER,
		width,15,INK if i==0 or here else c)

func road() -> void:
	var points: PackedVector2Array = Transform2D(0.0,Vector2.ONE*factor(),0.0,paper.position)*model.line
	layer.draw_polyline(points,INK,7,true)
	layer.draw_polyline(points,GOLD,4.1,true)
	var gap := 0.0
	for k in range(1,points.size()):
		gap += points[k].distance_to(points[k-1])
		if gap<90:
			continue
		gap=0
		var d := (points[k]-points[maxi(k-4,0)]).normalized()
		var p := points[k]
		for r in [8.8,6.0]:
			var foot: Vector2 = p-d*r
			var wing: Vector2 = d.orthogonal()*r*.8
			layer.draw_colored_polygon(PackedVector2Array([foot+wing,p+d*r,foot-wing]),INK if r>7 else GOLD)

func old_road() -> void:
	var points: PackedVector2Array = Transform2D(0.0,Vector2.ONE*factor(),0.0,paper.position)*model.trace
	layer.draw_polyline(points,INK,6,true)
	layer.draw_polyline(points,BLUE,3.8,true)
	if past:
		return
	var last := Vector2(-100,-100)
	for k in model.breaks:
		layer.draw_line(points[k],points[k+1],RED,4.6,true)
		if last.distance_to(points[k])>32:
			last = points[k]
			layer.draw_circle(last,8,INK,true,-1,true)
			for diag in [Vector2(4,4),Vector2(4,-4)]:
				layer.draw_line(last-diag,last+diag,RED,2.4,true)

func overlay() -> void:
	boxes.clear()
	if not model or model.trip.is_empty():
		return
	layer.draw_rect(Rect2(paper.position,paper.size),EDGE,false,1)
	if past or (history and model.index>0):
		old_road()
	if routes and not past:
		road()
	var marks: Array = model.info.frames[0].marks if past else model.frame().marks
	for i in marks.size():
		var p := screen(model.pos(marks[i].cell))
		if Rect2(Vector2.ZERO,size).grow(48).has_point(p):
			pin(p,i)
	var scale: float = factor()/model.info.step
	var unit := pow(10.0,floor(log(115.0/scale)/log(10.0)))
	if unit*scale<23:
		unit *= 5
	elif unit*scale<55:
		unit *= 2
	var base := Vector2(30,size.y-28)
	var end := base+Vector2(unit*scale,0)
	layer.draw_rect(Rect2(base-Vector2(10,31),Vector2(maxf(74,end.x-base.x+20),46)),Color(INK,.87))
	layer.draw_line(base,end,FG,2)
	for p in [base,end]:
		layer.draw_line(p,p+Vector2.UP*6,FG,2)
	layer.draw_string(ThemeDB.fallback_font,base+Vector2(0,-11),"%d м" % unit,HORIZONTAL_ALIGNMENT_LEFT,-1,14,FG)
