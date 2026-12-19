extends Control

const FG := Color("f1eee0")
const SOFT := Color("a4bcba")
const DIM := Color("698889")
const EDGE := Color("304749")
const INK := Color("0d1b20")
const PANEL := Color("13262b")
const LIT := Color("203a3e")
const MINT := Color("69e2bf")
const GOLD := Color("ffcd73")
const RED := Color("ff8672")
const PINK := Color("ffa5b4")
const BLUE := Color("70d6ff")
const PALETTE := [GOLD,BLUE,Color("d4a0ff"),Color("92eab0")]

func box(r: Rect2,c: Color,radius:=6,stroke:=Color.TRANSPARENT) -> void:
	var shape := StyleBoxFlat.new()
	shape.bg_color = c
	shape.set_corner_radius_all(radius)
	if stroke.a:
		shape.set_border_width_all(1)
		shape.border_color = stroke
	draw_style_box(shape,r)

func txt(x: float,y: float,s: String,fs:=16,c:=FG,width:=-1.0,align:=HORIZONTAL_ALIGNMENT_LEFT) -> void:
	draw_string(ThemeDB.fallback_font,Vector2(x,y+fs*.35),s,align,width,fs,c)

func mid(x: float,y: float,s: String,fs:=16,c:=FG) -> void:
	txt(x-180,y,s,fs,c,360,HORIZONTAL_ALIGNMENT_CENTER)

func ring(p: Vector2,r: float,c: Color,stroke: float) -> void:
	draw_arc(p,r,0,TAU,48,c,stroke,true)

func diamond(p: Vector2,r: float,c: Color) -> void:
	draw_colored_polygon(PackedVector2Array([p+Vector2.UP*r,p+Vector2.RIGHT*r,
		p+Vector2.DOWN*r,p+Vector2.LEFT*r]),c)
