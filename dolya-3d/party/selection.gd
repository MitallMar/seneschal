extends Control
# Exploration marquee: viewport-space drag state, overlay drawing and hero hit testing.
const OUTLINE=preload("res://party/outline.gdshader")
const DRAG_THRESHOLD:=6.
const FILL=Color(0.94,0.82,0.59,0.16)
const FRAME=Color(0.98,0.91,0.74,0.95)
const SHADE=Color(0.04,0.09,0.13,0.55)
var from:=Vector2.ZERO
var to:=Vector2.ZERO
var active:=false

func _init():
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	focus_mode=Control.FOCUS_NONE
	visible=false

func begin(at:Vector2):
	from=at
	to=at
	active=false
	visible=false
	queue_redraw()

func drag(at:Vector2):
	to=at
	active=true
	visible=true
	queue_redraw()

func finish()->Rect2:
	var box:=rect()
	cancel()
	return box

func cancel():
	active=false
	visible=false
	from=Vector2.ZERO
	to=Vector2.ZERO
	queue_redraw()

func rect()->Rect2:
	return Rect2(from.min(to),(to-from).abs())

func _draw():
	if not active: return
	var xf:=get_global_transform().affine_inverse()
	var a:Vector2=xf*from
	var b:Vector2=xf*to
	var box:=Rect2(a.min(b),(a-b).abs())
	draw_rect(box,FILL,true)
	draw_rect(box.grow(1.),SHADE,false,2.)
	draw_rect(box,FRAME,false,1.5,true)

# A hero counts when the marquee meets its projected foot-to-head segment.
static func heroes(box:Rect2,feet:Array[Vector2],heads:Array[Vector2])->Array:
	var picked:Array=[]
	for i in mini(feet.size(),heads.size()):
		if hits(box,feet[i],heads[i]): picked.append(i)
	return picked

# Liang-Barsky clip of a segment against a normalized rectangle; borders are inside.
static func hits(box:Rect2,a:Vector2,b:Vector2)->bool:
	var d:=b-a
	var lo:=0.
	var hi:=1.
	for edge in [[-d.x,a.x-box.position.x],[d.x,box.end.x-a.x],[-d.y,a.y-box.position.y],[d.y,box.end.y-a.y]]:
		var p:float=edge[0]
		var q:float=edge[1]
		if is_zero_approx(p):
			if q<0.: return false
			continue
		var r:=q/p
		if p<0.:
			if r>hi: return false
			lo=maxf(lo,r)
		else:
			if r<lo: return false
			hi=minf(hi,r)
	return lo<=hi

# The shared outline shader marks all or one hero. Feed a four-lane mask (all,
# then actors 1..3) through a runtime copy so every picked hero gets the gold outline.
static func outline_shader()->Shader:
	var code:=OUTLINE.code
	code=code.replace("uniform float selected;","uniform vec4 selected;")
	code=code.replace("bool gold=selected==0. || abs(data.r-selected)<.1;","bool gold=selected.x>.5 || (selected.y>.5 && abs(data.r-.25)<.1) || (selected.z>.5 && abs(data.r-.5)<.1) || (selected.w>.5 && abs(data.r-.75)<.1);")
	var shader:=Shader.new()
	shader.code=code
	return shader
