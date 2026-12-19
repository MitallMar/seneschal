extends Control
## Palette and type shared by the field notebook and the map.
const L=preload("res://land.gd")
const BG=Color("0c1519")
const INK=Color("132227")
const ELEV=Color("1b2f34")
const LINE=Color("344a4e")
const TEXT=Color("efe8d8")
const PALE=Color("abc2bf")
const BRASS=Color("edbf77")
const MINT=Color("87e4c4")
const SKY=Color("88ccf7")
const RED=Color("ff8972")
const PURPLE=Color("c7acf6")
const TEAM=[BRASS,MINT,PURPLE,SKY,Color("f39965"),Color("bbd789")]
var body=SystemFont.new()
var bold=SystemFont.new()
var serif=SystemFont.new()

func _init():
	body.font_names=PackedStringArray(["Segoe UI","Arial"])
	bold.font_names=body.font_names
	bold.font_weight=650
	serif.font_names=PackedStringArray(["Georgia","Cambria"])
	serif.font_weight=650
	mouse_filter=Control.MOUSE_FILTER_IGNORE

func label(p,s,n=18,col=TEXT,f=body,w=-1,align=HORIZONTAL_ALIGNMENT_LEFT):
	draw_string(f,p,s,align,w,n,col)

func mid(p,s,n=18,col=TEXT,f=bold):
	label(p-Vector2(f.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x*.5,0),s,n,col,f)

func rect(r,col,edge=Color.TRANSPARENT):
	draw_rect(r,col)
	if edge.a>0:draw_rect(r,edge,false,1)

func line(a,b,col=LINE,w=1.0):
	draw_line(a,b,col,w,true)

func dot(p,r,col):
	draw_circle(p,r,col)

func ring(p,r,col,w=1.5):
	draw_circle(p,r,col,false,w,true)

func jewel(p,r,col):
	draw_colored_polygon(PackedVector2Array([p+Vector2.UP*r,p+Vector2.RIGHT*r*.74,p+Vector2.DOWN*r,p+Vector2.LEFT*r*.74]),col)

func small_tag(p,s,col=TEXT,n=16):
	var width=bold.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x+18
	rect(Rect2(p-Vector2(width/2,15),Vector2(width,30)),Color("0e1b20f2"),Color(col,.55))
	mid(p+Vector2(0,5),s,n,col)
