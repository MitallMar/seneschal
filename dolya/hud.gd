extends Control
## Canvas coordinates match the 1600×900 reference viewport.
const Seeker=preload("res://seeker.gd")
const GOLD:=Color("e9be78")
const BONE:=Color("ffefcc")
const MUTE:=Color("bdc8c8")
const INK:=Color("0d1921")
const LINE:=Color("94704a")
const MINT:=Color("76f1d9")
const FONT:=Color("f7f3e7")
var game
var serif:=SystemFont.new()
var sans:=SystemFont.new()
var bold:=SystemFont.new()
var shade:ShaderMaterial
var cards:Array[Rect2]=[]
var party:=Rect2()
var pause:=Rect2()
var info:=Rect2()
var audio:=Rect2()
var hover:=-1
var t:=0.0

func setup(g) -> void:
	game=g
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	serif.font_names=PackedStringArray(["Georgia","Noto Serif","DejaVu Serif"])
	sans.font_names=PackedStringArray(["Segoe UI","Noto Sans","DejaVu Sans"])
	bold.font_names=sans.font_names
	bold.font_weight=660
	for f in [serif,sans,bold]:f.antialiasing=TextServer.FONT_ANTIALIASING_GRAY
	var fade:=ColorRect.new()
	fade.mouse_filter=Control.MOUSE_FILTER_IGNORE
	fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade=ShaderMaterial.new()
	shade.shader=preload("res://art/border.gdshader")
	fade.material=shade
	add_child(fade)
	fade.show_behind_parent=true
	layout()
	resized.connect(layout)

func layout() -> void:
	cards.clear()
	for i in 3:cards.append(Rect2(36+i*144,size.y-131,137,103))
	party=Rect2(477,size.y-112,96,76)
	pause=Rect2(size.x/2-148,size.y-98,296,62)
	info=Rect2(size.x-99,size.y-97,68,61)
	audio=Rect2(size.x-165,size.y-97,56,61)

func covers(p:Vector2) -> bool:
	for r in cards:
		if r.has_point(p):return true
	for r in [party,pause,info,audio]:
		if r.has_point(p):return true
	return false

func click(p:Vector2,extend:bool,twice:bool) -> bool:
	for i in 3:
		if cards[i].has_point(p):
			game.select_one(i,extend)
			if twice:
				game.focus=game.squad[i].pos
				game.update_camera()
			return true
	if party.has_point(p):game.choose(game.ALL)
	elif pause.has_point(p):game.pause_game()
	elif info.has_point(p):game.toggle_help()
	elif audio.has_point(p):game.sound.toggle()
	else:return false
	return true

func text(s:String,p:Vector2,sz:int,c:=FONT,f:Font=null,align:=0) -> void:
	if not f:f=sans
	var w=f.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz).x
	p.x-=w*.5*align
	p=p.round()
	draw_string(f,p+Vector2(1,2),s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,Color(.012,.026,.043,.66*c.a))
	draw_string(f,p,s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,c)

func line(a:Vector2,b:Vector2,c:Color,w:=1.5) -> void:
	draw_line(a,b,c,w,true)

func diamond(o:Vector2,r:float,c:Color,fill:=true) -> void:
	var a:=PackedVector2Array([o+Vector2.UP*r,o+Vector2.RIGHT*r,o+Vector2.DOWN*r,o+Vector2.LEFT*r,o+Vector2.UP*r])
	if fill:draw_colored_polygon(a,c)
	draw_polyline(a,c,1.5,true)

func rim(o:Vector2,r:float,c:Color,w:=1.4) -> void:
	draw_arc(o,r,0,TAU,56,c,w,true)

func plate(r:Rect2,bg:Color,edge:Color,cut:=8.0) -> void:
	var a:=r.position
	var b:=r.end
	var pts:=PackedVector2Array([a+Vector2(0,cut),a+Vector2(cut,0),Vector2(b.x-cut,a.y),Vector2(b.x,a.y+cut),
		b-Vector2(0,cut),b-Vector2(cut,0),Vector2(a.x+cut,b.y),Vector2(a.x,b.y-cut),a+Vector2(0,cut)])
	draw_colored_polygon(pts,bg)
	if edge.a>0:draw_polyline(pts,edge,1.4,true)

func key(o:Vector2,s:String,w:float=32) -> void:
	plate(Rect2(o-Vector2(w*.5,14),Vector2(w,28)),Color("202e34"),Color("776448"),4)
	text(s,o+Vector2(0,6),17,BONE,bold,1)

func portrait(root:Vector2,i:int,selected:bool) -> void:
	var c:Color=Seeker.TINT[i]
	var edge:Color=c if selected else Color("8c7c68")
	draw_circle(root,39.0,Color("07141c"),true,-1,true)
	draw_circle(root,34.0,INK.lerp(c,.238 if selected else .09),true,-1,true)
	rim(root,37,edge,2.4)
	rim(root,33.6,Color(edge,.44),1.0)
	for a in [0,PI]:
		var dir:=Vector2.from_angle(a)
		diamond(root+dir*37,3.8,edge)
	draw_set_transform(root)
	var shadow:=Color("14202b")
	match i:
		0:
			poly([-4,-16,-7,-24,-1,-31,10,-32,18,-23,10,-24,5,-18],Color("f47749"))
			poly([-17,-9,-11,-19,0,-23,12,-18,18,-8,18,11,10,20,0,15,-11,20,-18,10],Color("b8ced7"))
			poly([0,-21,12,-18,18,-8,18,11,10,20,0,14],Color("6b879f"))
			poly([-18,-5,18,-5,10,13,0,18,-11,13],shadow)
			poly([-2,-21,2,-21,3,3,0,10,-3,3],GOLD)
			poly([-19,-10,0,-6,19,-10,18,-5,0,-1,-18,-5],GOLD)
			poly([-17,15,0,22,17,15,11,25,0,28,-13,23],Color("e65b35"))
		1:
			poly([8,-27,-6,-25,-17,-14,-23,5,-17,18,0,27,19,17,22,-1,13,-16],Color("459968"))
			poly([8,-27,-7,-23,-17,-14,-23,5,-17,18,-14,-4,0,-12,14,-4,19,17,22,-1],Color("90c973"))
			poly([0,-12,-15,-3,-16,10,-4,16,6,16,16,10,14,-3],shadow)
			poly([-20,7,0,15,18,8,13,19,-11,22],Color("d79c40"))
			poly([-21,-6,-25,-22,-22,-29,-16,-19,-17,-8],BONE)
		2:
			poly([-19,1,-17,16,0,26,17,16,20,0],Color("9070d5"))
			poly([-16,0,-12,14,0,18,12,14,16,0],shadow)
			poly([-18,-5,-5,-27,8,-31,19,-23,9,-23,17,-4,25,-1,25,3,0,5,-25,3,-25,0],Color("7d57bc"))
			poly([-18,-5,-5,-27,8,-31,2,-22,-4,-7],Color("b598ec"))
			poly([-17,-10,16,-10,18,-5,-20,-5],GOLD)
			diamond(Vector2(0,-7),5,MINT)
			poly([-15,13,0,20,15,13,0,26],Color("9fb2da"))
	for s in [-1,1]:
		var h:=6.0 if i==2 else 1.0
		line(Vector2(5*s,h+1),Vector2(10*s,h),MINT if i==2 else BONE,2.65)
	draw_set_transform(Vector2.ZERO)

func poly(points:Array,c:Color) -> void:
	var v:=PackedVector2Array()
	for i in range(0,points.size(),2):v.append(Vector2(points[i],points[i+1]))
	draw_colored_polygon(v,c)


func top_bar() -> void:
	var o:=Vector2(67,66)
	draw_circle(o,34,Color("0a1620d2"),true,-1,true)
	rim(o,29,GOLD)
	rim(o,23,Color("956b47"),1)
	for i in 8:
		var dir:=Vector2.from_angle(PI*i/4)
		line(o+dir*24,o+dir*(35 if i%2==0 else 30),GOLD)
	draw_set_transform(o)
	poly([0,-19,10,3,0,18,-10,3],MINT)
	poly([0,-19,0,7,-10,3],BONE)
	poly([0,18,0,7,10,3],Color("2d817b"))
	draw_set_transform(Vector2.ZERO)
	text("УСТЬЕ    /    ЯРУС I",Vector2(116,51),16,GOLD,bold)
	text("Лазурная чаша",Vector2(115,86),33,FONT,serif)
	line(Vector2(116,101),Vector2(337,101),Color(GOLD,.61),1.2)
	diamond(Vector2(337,101),3.0,GOLD)
	var at:=Vector2(size.x-35,31)
	var a:=at-Vector2(357,0)
	plate(Rect2(a,Vector2(357,85)),Color("0b1620cb"),Color("7a674999"),10)
	for i in 2:
		var active:bool=game.flags[i]
		var b:=a+Vector2(32+i*29,43)
		diamond(b,14,MINT if active else GOLD,false)
		diamond(b,7,MINT if active else Color(GOLD,.33))
	var title:="Зажгите два маяка"
	var sub:="Подведите любого искателя"
	if game.won:
		title="Путь открыт"
		sub="Весь отряд у ворот"
	elif game.flags[0] and game.flags[1]:
		title="Идите к воротам"
		sub="Соберите у арки весь отряд"
	elif game.flags[0] or game.flags[1]:
		title="Остался один маяк"
	text(title,a+Vector2(94,36),24,BONE,serif)
	text(sub,a+Vector2(94,63),17,MUTE)
	if game.paused and not game.help:
		var p:=Vector2(size.x/2,58)
		plate(Rect2(p-Vector2(271,32),Vector2(542,71)),Color("10222ced"),GOLD,12)
		for s in [-1,1]:diamond(p+Vector2(s*248,4),5,GOLD)
		text("ТАКТИЧЕСКАЯ  ПАУЗА",p+Vector2(0,-2),21,GOLD,bold,1)
		text("Shift + клик   ·   добавить точку      X   ·   отменить путь",p+Vector2(0,23),17,FONT,sans,1)
	if game.won and not game.paused:
		var p:=Vector2(size.x*.5,87)
		plate(Rect2(p-Vector2(222,54),Vector2(444,94)),Color("0e2227ea"),Color(MINT,.76),12)
		text("Зал пройден",p-Vector2(0,10),30,BONE,serif,1)
		text("R   ·   пройти ещё раз",p+Vector2(0,19),19,MINT,sans,1)
	elif t<game.notice_end and not game.help:
		var p:=Vector2(size.x*.5,size.y-157)
		var w:=maxf(200,sans.get_string_size(game.notice,HORIZONTAL_ALIGNMENT_LEFT,-1,20).x+54)
		plate(Rect2(p-Vector2(w*.5,22),Vector2(w,44)),Color("111b24e1"),LINE)
		text(game.notice,p+Vector2(0,7),20,BONE,sans,1)

func bottom_bar() -> void:
	var m:Vector2=game.mouse
	var chosen:Array=game.selection
	for i in 3:
		var r:=cards[i]
		var sel:=chosen.has(i)
		var h:=r.has_point(m)
		var c:Color=Seeker.TINT[i]
		var bg:=Color("0b1722e3")
		if sel:bg=bg.lerp(c,.103)
		if h:bg=bg.lightened(.10)
		r.position.y+=19
		r.size.y-=19
		plate(r,bg,GOLD if h else (Color(c,.83) if sel else LINE))
		var at:=Vector2(r.get_center().x,r.position.y+15)
		portrait(at,i,sel)
		key(r.position+Vector2(17,17),str(i+1),24)
		text(Seeker.NAMES[i],at+Vector2(0,57),19,FONT if sel else MUTE,bold,1)
		if not game.squad[i].goals.is_empty():
			var base:=r.position+Vector2(r.size.x-15,20)
			diamond(base,10.5,c)
			text(str(game.squad[i].goals.size()),base+Vector2(0,5),15,INK,bold,1)
		if sel:line(r.position+Vector2(10,84),r.end-Vector2(10,0),c,3)
	var b:=party.get_center()
	plate(party,Color("17242bde") if party.has_point(m) else Color("0a161cde"),GOLD if chosen.size()==3 or party.has_point(m) else LINE)
	text("Все",b+Vector2(0,-3),21,BONE,bold,1)
	text("Tab",b+Vector2(0,22),17,MUTE,sans,1)
	b=pause.get_center()
	plate(pause,Color("24343aeb") if pause.has_point(m) or game.paused else Color("0b171fea"),MINT if game.paused else GOLD)
	plate(pause.grow(-5),Color.TRANSPARENT,Color(GOLD,.31),6)
	if game.paused:
		draw_colored_polygon(PackedVector2Array([b+Vector2(-119,-10),b+Vector2(-119,10),b+Vector2(-103,0)]),MINT)
	else:
		for i in 2:draw_rect(Rect2(b+Vector2(-119+i*10,-10),Vector2(5,20)),GOLD)
	text("В путь" if game.paused else "Пауза",b+Vector2(-83,8),24,BONE,serif)
	key(b+Vector2(70,0),"Пробел",95)
	plate(info,Color("0a161ede"),GOLD if info.has_point(m) else LINE)
	text("F1",info.get_center()+Vector2(0,7),21,BONE,bold,1)
	plate(audio,Color("0a161ede"),GOLD if audio.has_point(m) else LINE)
	b=audio.get_center()
	draw_set_transform(b)
	poly([-13,-4,-8,-4,-1,-11,-1,11,-8,4,-13,4],GOLD)
	if game.sound.quiet:
		line(Vector2(3,-5),Vector2(13,5),BONE,2.4)
		line(Vector2(3,5),Vector2(13,-5),BONE,2.4)
	else:
		for r in [7,12]:draw_arc(Vector2.ZERO,r,-.81,.81,12,BONE,1.9,true)
	draw_set_transform(Vector2.ZERO)
	var right:=Vector2(size.x-192,size.y-74)
	var hint:="ЛКМ  ·  выбор и движение"
	var hint2:="ПКМ  ·  приказ      F1  ·  помощь"
	if info.has_point(m):
		hint="Управление"
		hint2="Показать все команды"
	elif audio.has_point(m):
		hint="Звук выключен" if game.sound.quiet else "Звук включён"
		hint2="M   ·   переключить"
	elif game.paused:
		hint="Задайте маршруты"
		hint2="Пробел   ·   исполнить приказы"
	elif game.hovered!=-1:
		hint=Seeker.NAMES[game.hovered]
		hint2="ЛКМ  ·  выбрать бойца"
	text(hint,right,19,FONT,bold,2)
	text(hint2,right+Vector2(0,26),17,MUTE,sans,2)


func overlays() -> void:
	var mouse:Vector2=game.mouse
	var scale_px:float=size.y/game.cam.size
	var hover_id:int=game.hit(mouse) if not covers(mouse) else -1
	game.hovered=hover_id
	if game.dragging and game.drag_start.distance_to(mouse)>9:
		var r:=Rect2(game.drag_start,mouse-game.drag_start).abs()
		draw_rect(r,Color(GOLD,.108))
		draw_rect(r,Color(GOLD,.82),false,1.43,true)
	for i in 3:
		var a=game.squad[i]
		var c:Color=Seeker.TINT[i]
		if not a.route.is_empty() and (game.paused or game.selection.has(i)):
			var begin:Vector2=game.screen(a.pos,.12)
			var full:bool=game.paused or t-game.last_order<1.4
			for p in a.route:
				var end:Vector2=game.screen(p,game.trail.height(p)+.094)
				if full:
					draw_dashed_line(begin,end,Color(INK,.66),5.35,8.5,true,true)
					draw_dashed_line(begin,end,Color(c,.95 if game.paused else .77),2.52,8.5,true,true)
				begin=end
			for j in a.goals.size():
				var p:Vector2=a.goals[j]
				var v:Vector2=game.screen(p,game.trail.height(p)+.135)
				if game.paused:
					draw_circle(v,14,INK,true,-1,true)
					rim(v,14,c,2)
					text(str(j+1),v+Vector2(0,6),17,c,bold,1)
				else:
					rim(v,11,Color(c,.76),2)
					diamond(v,3.8,c)
		if hover_id==i or (game.selection.has(i) and game.selection.size()<3):
			var q:Vector2=game.screen(a.pos,a.position.y+2.65)
			q.y-=9
			draw_colored_polygon(PackedVector2Array([q+Vector2(-9,-7),q+Vector2(9,-7),q+Vector2(0,4)]),c)
	for i in 2:
		var p:Vector2=game.trail.point(game.plan.beacons[i])
		var q:Vector2=game.screen(p,2.38)
		q.y-=15+3*sin(2.5*t)
		if not game.flags[i]:
			diamond(q,14,Color("0b1822d2"))
			diamond(q,14,GOLD,false)
			diamond(q,6.6,BONE)
		if mouse.distance_to(game.screen(p,1.26))<scale_px*1.03 and not covers(mouse):
			var label:="Маяк зажжён" if game.flags[i] else "Подойти к маяку"
			plate(Rect2(q-Vector2(95,58),Vector2(190,36)),Color("101c23ed"),LINE)
			text(label,q-Vector2(0,34),18,MINT if game.flags[i] else BONE,sans,1)
	if game.flags[0] and game.flags[1] and not game.won:
		var q:Vector2=game.screen(game.finish,.43)
		rim(q,19+3*cos(t*3),MINT,2.2)
		diamond(q,5,MINT)
	if game.flash>0:
		var q:Vector2=game.screen(game.marker,game.trail.height(game.marker)+.1)
		draw_set_transform(q,0,Vector2(1,.68))
		rim(Vector2.ZERO,14+(.54-game.flash)*65,Color(game.ping_color,game.flash*1.66),2.7)
		draw_set_transform(Vector2.ZERO)

func help_window() -> void:
	draw_rect(Rect2(Vector2.ZERO,size),Color("071019ab"))
	var p:=size*.5
	var rect:=Rect2(p-Vector2(389,326),Vector2(778,652))
	plate(rect,Color("0c1a24fb"),GOLD,16)
	plate(rect.grow(-8),Color.TRANSPARENT,Color(LINE,.68),12)
	text("Доля искателя",p-Vector2(0,258),39,BONE,serif,1)
	text("Зажгите оба маяка и соберитесь у северной арки",p-Vector2(0,212),21,MINT,sans,1)
	var rows:=[
		["ЛКМ на искателе  /  1, 2, 3","Выбрать одного"],
		["Рамка ЛКМ  /  Shift + ЛКМ","Выбрать нескольких"],
		["Tab  /  0","Выбрать весь отряд"],
		["ЛКМ или ПКМ на земле","Идти в указанное место"],
		["Пробел","Поставить на паузу или продолжить"],
		["Shift + клик по земле","Добавить точку к пути, до восьми"],
		["X  /  Backspace","Отменить путь выбранных"],
		["Колесо  /  зажать колесо","Масштаб и перемещение камеры"],
		["WASD  /  F  /  Home","Сдвиг, к выбранным, общий вид"],
		["M  /  F11  /  R","Звук, полный экран, начать заново"]]
	for i in rows.size():
		var y:float=p.y-156+i*40
		line(Vector2(p.x-331,y-26),Vector2(p.x+331,y-26),Color(LINE,.38),1)
		text(rows[i][0],Vector2(p.x-328,y),19,GOLD,bold)
		text(rows[i][1],Vector2(p.x-34,y),19,FONT)
	text("Нажмите F1 или щёлкните, чтобы вернуться",p+Vector2(0,275),19,MUTE,sans,1)

func _draw() -> void:
	if not game:return
	t=game.clock
	shade.set_shader_parameter("planning",game.paused)
	overlays()
	bottom_bar()
	top_bar()
	if game.help:help_window()

