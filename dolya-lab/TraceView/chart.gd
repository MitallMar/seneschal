extends "res://ink.gd"

signal picked(index: int)
signal inspect(index: int)
var model
var paper := ColorRect.new()
var layer := Control.new()
var zoom := 1.0
var offset := Vector2.ZERO
var selected := 0
var hovered := -1
var pinned := -1
var sites := true
var danger := true
var others := true
var dragging := false
var travel := 0.0
var bounds := Vector2.ZERO

func _ready() -> void:
	clip_contents = true
	mouse_default_cursor_shape = CURSOR_DRAG
	add_child(paper)
	add_child(layer)
	paper.mouse_filter = MOUSE_FILTER_IGNORE
	layer.mouse_filter = MOUSE_FILTER_IGNORE
	layer.draw.connect(overlay)
	resized.connect(sync)
	mouse_exited.connect(func(): point(-1))

func display(data) -> void:
	model = data
	bounds = Vector2(model.w,model.h)*model.pitch
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://stone.gdshader")
	mat.set_shader_parameter("knots",model.relief)
	mat.set_shader_parameter("terrain",model.terrain)
	mat.set_shader_parameter("pitch",model.pitch)
	mat.set_shader_parameter("grid",Vector2(model.w,model.h))
	paper.material = mat
	pinned = -1
	hovered = -1
	fit()

func fit() -> void:
	zoom = 1.0
	offset = Vector2.ZERO
	sync()

func factor() -> float:
	return minf((size.x-24)/bounds.x,(size.y-24)/bounds.y)*zoom

func sync() -> void:
	if not model or size.x < 30:
		return
	var actual := bounds*factor()
	offset = offset.clamp(-(actual+size)*.44,(actual+size)*.44)
	paper.position = (size-actual)*.5+offset
	paper.size = actual
	paper.material.set_shader_parameter("density",factor()*model.pitch)
	layer.size = size
	layer.queue_redraw()

func screen(p: Vector2) -> Vector2:
	return paper.position+p*factor()

func magnify(delta: float,at: Vector2) -> void:
	var old := zoom
	zoom = clampf(zoom*delta,1,42)
	offset = (offset+size/2-at)*(zoom/old)+at-size/2
	if zoom == 1:
		offset = Vector2.ZERO
	sync()

func focus_site(i: int) -> void:
	pinned = i
	zoom = maxf(zoom, minf(36, bounds.y/110))
	offset = (bounds*.5-model.pos(model.info.sites[i].gate))*factor()
	point(-1)
	sync()

func point(i: int) -> void:
	hovered = i
	inspect.emit(i if i >= 0 else pinned)
	layer.queue_redraw()

func nearest(at: Vector2) -> int:
	if sites:
		for i in model.info.sites.size():
			if at.distance_to(screen(model.pos(model.info.sites[i].gate))) < 14:
				return i
	return -1

func choose(at: Vector2) -> void:
	var i := nearest(at)
	pinned = i
	point(i)
	if i >= 0 or not others:
		return
	var best := 9.0
	var found := -1
	for j in model.lines.size():
		var line: PackedVector2Array = model.lines[j]
		for k in range(1,line.size()):
			var c := Geometry2D.get_closest_point_to_segment(at,screen(line[k-1]),screen(line[k]))
			var d := at.distance_to(c)
			if d < best:
				best = d
				found = j
	if found >= 0:
		picked.emit(found)

func _gui_input(e: InputEvent) -> void:
	if not model:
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
				choose(e.position)
		elif e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
			fit()
	elif e is InputEventMouseMotion:
		if dragging and e.button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_MIDDLE):
			travel += e.relative.length()
			offset += e.relative
			sync()
		var i := nearest(e.position)
		if hovered != i:
			point(i)

func segment(seg: PackedVector2Array,color: Color,weight: float) -> void:
	var a := screen(seg[0])
	var b := screen(seg[1])
	layer.draw_line(a,b,INK,weight+2,true)
	layer.draw_line(a,b,color,weight,true)

func marker(p: Vector2,text: String,active: bool,start: bool) -> void:
	var width := 29.0 if text.length() == 1 else 90.0
	var r := Rect2(p-Vector2(width/2,14),Vector2(width,28))
	var shade := MINT if start else FG
	var style := StyleBoxFlat.new()
	style.bg_color = shade if active else INK
	style.set_corner_radius_all(13 if width < 30 else 6)
	style.border_color = INK if active else DIM
	style.set_border_width_all(2 if active else 1)
	layer.draw_style_box(style,r)
	layer.draw_string(ThemeDB.fallback_font,r.position+Vector2(0,19),text,HORIZONTAL_ALIGNMENT_CENTER,
		width,15,INK if active else SOFT)

func path(j: int,highlight: bool) -> void:
	var line: PackedVector2Array = model.lines[j]
	var points := Transform2D(0.0,Vector2.ONE*factor(),0.0,paper.position)*line
	var weight := 4.5 if highlight else 2.8
	var hue: Color = PALETTE[j]
	layer.draw_polyline(points,INK,weight+2.6,true)
	layer.draw_polyline(points,hue,weight,true)
	if highlight:
		var gap := 0.0
		for i in range(1,points.size()):
			gap += points[i].distance_to(points[i-1])
			if gap < 105:
				continue
			gap = 0
			var d := (points[i]-points[maxi(i-4,0)]).normalized()
			var p := points[i]
			for r in [9.0,6.0]:
				var foot: Vector2 = p-d*r
				var wing: Vector2 = d.orthogonal()*r*.8
				layer.draw_colored_polygon(PackedVector2Array([foot+wing,p+d*r,foot-wing]),INK if r>7 else hue)

func overlay() -> void:
	if not model or model.trip.is_empty():
		return
	# Local bed changes also show at high zoom. The source texture stays immutable.
	for id in model.beds:
		var bed: Array = model.beds[id]
		var col: Color = [Color("18282b"),Color("876347"),Color("2185a4"),INK,Color("090d15")][int(bed[1])]
		if bed[5]:
			col = Color("ca9957")
		var poly: PackedVector2Array = Transform2D(0.0,Vector2.ONE*factor(),0.0,paper.position)*model.boundary(id)
		layer.draw_colored_polygon(poly,col)
	if sites:
		for s in model.info.sites:
			if not model.after or s.edit != "Omit":
				segment(model.strip(s.first,s.axis,s.n),Color("b78d5a"),2)
	if others:
		for i in range(model.lines.size()-1,-1,-1):
			if i != selected:
				path(i,false)
	if model.lines.size() > selected:
		path(selected,true)
	if danger:
		for cut in model.sections:
			segment(cut,PINK,2.8)
	if sites:
		for i in model.info.sites.size():
			var s: Dictionary = model.info.sites[i]
			var p := screen(model.pos(s.gate))
			var c := (MINT if model.after else RED) if s.edit != "Original" else FG
			if i == hovered or i == pinned:
				layer.draw_arc(p,16,0,TAU,32,FG,2,true)
			for r in [11,8]:
				layer.draw_colored_polygon(PackedVector2Array([p+Vector2.UP*r,p+Vector2.RIGHT*r,
					p+Vector2.DOWN*r,p+Vector2.LEFT*r]),INK if r>9 else c)
			if model.after and s.edit != "Original":
				layer.draw_line(p-Vector2(3.5,0),p+Vector2(3.5,0),INK,2)
				layer.draw_line(p-Vector2(0,3.5),p+Vector2(0,3.5),INK,2)
	for key in model.info.marks:
		var active: bool = key in [model.trip.from,model.trip.to]
		marker(screen(model.pos(model.info.marks[key])),model.name_for(key),active,key==model.trip.from)
	var unit := pow(10.0,floor(log(115.0/factor())/log(10.0)))
	if unit*factor() < 23:
		unit *= 5
	elif unit*factor() < 55:
		unit *= 2
	var base := Vector2(26,size.y-24)
	var end := base+Vector2(unit*factor(),0)
	layer.draw_rect(Rect2(base-Vector2(10,31),Vector2(maxf(74,end.x-base.x+20),46)),Color(INK,.87))
	layer.draw_line(base,end,FG,2)
	for p in [base,end]:
		layer.draw_line(p,p+Vector2.UP*6,FG,2)
	layer.draw_string(ThemeDB.fallback_font,base+Vector2(0,-11),"%d м" % unit,HORIZONTAL_ALIGNMENT_LEFT,-1,14,FG)
