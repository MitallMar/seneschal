extends "res://ink.gd"

const Packet := preload("res://packet.gd")
const Chart := preload("res://chart.gd")
const SIDE := 348.0
const HEADER := 82.0
const FOOT := 57.0
const EXAMPLES := [1901,7,3262]
var root: String
var chart := Chart.new()
var model
var seed_field := LineEdit.new()
var seed_value := 1901
const DATES := [0,30,180,360]
const VISITS := [0,1,6,12]
var depth := 6
# Time is shared across depths 1..9. Ten has its own expedition counter.
var elapsed := 180
var visits := 0
var slot := 180
var goal := 1
var back := false
var option := 0
var job := -1
var pending := {}
var cache := {}
var message := ""
var hits := {}
var over := ""
var guide := false
var overview := false
var study := preload("res://study.gd").new()
var tester

func _ready() -> void:
	get_window().min_size = Vector2i(1020,615)
	print("Layer02 audio driver=",AudioServer.get_driver_name())
	root = OS.get_executable_path().get_base_dir()
	if OS.has_feature("editor"):
		root = ProjectSettings.globalize_path("res://../bin/Layer02")
		for arg in OS.get_cmdline_user_args():
			if arg.begins_with("--data="):
				root = arg.trim_prefix("--data=")
	add_child(chart)
	chart.picked.connect(pick)
	add_child(seed_field)
	seed_field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	seed_field.add_theme_font_size_override("font_size",16)
	seed_field.add_theme_color_override("font_color",FG)
	seed_field.max_length = 11
	seed_field.text = str(seed_value)
	seed_field.text_submitted.connect(func(_value): activate("seed"))
	seed_field.tooltip_text = "Своё зерно от −2147483648 до 2147483647. Enter запускает расчёт яруса."
	for key in ["normal","focus","read_only"]:
		var skin := StyleBoxFlat.new()
		skin.bg_color = INK
		skin.set_corner_radius_all(6)
		skin.border_color = MINT if key == "focus" else EDGE
		skin.set_border_width_all(1)
		seed_field.add_theme_stylebox_override(key,skin)
	get_window().focus_exited.connect(func(): compare(false))
	resized.connect(layout)
	layout()
	study.read_file(root.path_join("study.json"))
	request(seed_value,depth,elapsed)
	if "--audit" in OS.get_cmdline_user_args():
		var missing_history := FileAccess.file_exists(root.path_join("months.json")) and study.timeline.is_empty()
		if not model or not study.valid or missing_history or AudioServer.get_driver_name()!="Dummy":
			push_error("Missing LYR2 pack, overview, or silent driver")
			get_tree().quit(1)
		else:
			print("LAYER02 READY worlds=",study.data.seeds.size())
	if "--smoke" in OS.get_cmdline_user_args():
		tester = preload("res://smoke.gd").new()
		tester.run.call_deferred(self)

func layout() -> void:
	chart.position = Vector2(0,HEADER)
	chart.size = Vector2(size.x-SIDE,size.y-HEADER-FOOT)
	seed_field.position = Vector2(size.x-316,22)
	seed_field.size = Vector2(121,38)
	queue_redraw()

func request(s: int,d: int,k: int) -> void:
	if job>=0:
		return
	message = ""
	k = maxi(0,k)
	var epoch := 0 if d<=2 else k
	if epoch>10000:
		message = "Достигнут предел опыта. Выберите первый поход."
		queue_redraw()
		return
	var base := "%d-%d.lyr" % [s,d]
	var bundled: bool = epoch in (VISITS if d==10 else DATES)
	var id := base+"@"+str(0 if bundled else epoch)
	var source := root.path_join("pack").path_join(base) if s in EXAMPLES and bundled else cache.get(id,"") as String
	if not source.is_empty():
		open_layer(source,s,d,k,epoch)
		return
	var exe := root.path_join("Strata.exe")
	if not FileAccess.file_exists(exe):
		message = "Нет Strata.exe рядом с картой."
		queue_redraw()
		return
	var maps: String = tester.folder.path_join("maps") if tester else "user://maps"
	var dir := ProjectSettings.globalize_path(maps).path_join("%s_%d_%d" % [Time.get_unix_time_from_system(),OS.get_process_id(),Time.get_ticks_msec()])
	var args := PackedStringArray(["--seed",str(s),"--depth",str(d),"--out",dir])
	if bundled:
		args.append("--year")
	else:
		args.append_array(PackedStringArray(["--ages",str(epoch)]))
	pending = {"file":dir.path_join(base),"s":s,"d":d,"slot":k,"epoch":epoch,"id":id}
	job = OS.create_process(exe,args,false)
	message = "Строится ярус %d   ·   зерно %d     /     Пока можно смотреть прежнюю карту" % [d,s] if job>=0 else "Не удалось запустить Strata.exe."
	seed_field.editable = job<0
	queue_redraw()

func _process(_dt: float) -> void:
	if job>=0 and not OS.is_process_running(job):
		job = -1
		seed_field.editable = true
		if open_layer(pending.file,pending.s,pending.d,pending.slot,pending.epoch):
			cache[pending.id] = pending.file
		else:
			message = "Расчёт не дал пригодного яруса. Осталась прежняя карта."
			seed_field.text = str(seed_value)
		queue_redraw()

func open_layer(file: String,s: int,d: int,k: int,epoch: int) -> bool:
	var fresh := Packet.new()
	queue_redraw()
	if not fresh.read_file(file,s,d):
		message = "Не удалось открыть карту. Проверьте комплект «Ярусы 02»."
		return false
	var index := -1
	for j in fresh.info.frames.size():
		if int(fresh.info.frames[j].epoch)==epoch:
			index = j
	if index<0:
		message = "В файле нет нужного похода."
		return false
	var reset := model == null or d!=depth or s!=seed_value
	if not reset and fresh.info.frames[0].stamp != model.info.frames[0].stamp:
		message = "Начальные карты расходятся. Проверьте версию генератора."
		return false
	if reset:
		chart.history = index>0
		chart.changes = false
		chart.routes = true
		chart.anchors = false
		option = 0
	elif index != model.index or k != slot:
		option = 0
		if index>0 and model.index==0:
			chart.history = true
	compare(false)
	model = fresh
	depth = d
	seed_value = s
	slot = k
	if d==10:
		visits = k
	else:
		elapsed = k
	seed_field.text = str(s)
	message = ""
	model.select(index,goal,back,option)
	chart.display(model,reset)
	return true

func show_path(near:=false) -> void:
	model.select(model.index,goal,back,option,near)
	option = model.option
	chart.routes = true
	chart.sync()
	queue_redraw()

func pick(i: int) -> void:
	if i>=1 and i<=5:
		goal = i-1
		option = 0
		show_path()
		if chart.zoom>1.0:
			chart.fit()
	else:
		chart.anchors = true
		chart.focus(model.pos(model.frame().marks[i].cell),85)

func hit_at(p: Vector2) -> String:
	for id in hits:
		if hits[id].has_point(p):
			return id
	return ""

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		var id := hit_at(e.position)
		if over!=id:
			over = id
			mouse_default_cursor_shape = CURSOR_POINTING_HAND if id else CURSOR_ARROW
			queue_redraw()
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		activate(hit_at(e.position))

func compare(enabled: bool) -> void:
	if chart.past==enabled:
		return
	chart.past = enabled
	chart.dragging = false
	chart.sync()
	queue_redraw()

func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.keycode==KEY_TAB and not seed_field.has_focus() and model and not guide and not overview:
		compare(e.pressed and model.index>0)
		get_viewport().set_input_as_handled()
		return
	if chart.past and (e is InputEventMouse or e is InputEventKey):
		get_viewport().set_input_as_handled()
		return
	if e is InputEventMouseButton and e.pressed and not seed_field.get_global_rect().has_point(e.position):
		seed_field.release_focus()

func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		var key: int = e.physical_keycode if e.physical_keycode else e.keycode
		var keys := {KEY_SPACE:"advance",KEY_LEFT:"prev",KEY_RIGHT:"next",KEY_R:"back",
			KEY_HOME:"fit",KEY_F1:"help",KEY_ESCAPE:"exit",KEY_C:"change",KEY_V:"old",
			KEY_Z:"fixed",KEY_B:"break",KEY_UP:"higher",KEY_DOWN:"lower",KEY_0:"start",
			KEY_1:"p0",KEY_2:"p1",KEY_3:"p2",KEY_4:"p3",KEY_F2:"overview",
			KEY_PAGEUP:"minus",KEY_PAGEDOWN:"plus",KEY_L:"local"}
		if keys.has(key):
			activate(keys[key])
			get_viewport().set_input_as_handled()

func page(show_help: bool,show_overview: bool) -> void:
	guide = show_help
	overview = show_overview
	chart.visible = not guide and not overview
	seed_field.visible = not guide and not overview
	over = ""
	queue_redraw()

func advance() -> void:
	if depth==10:
		request(seed_value,depth,slot+1)
		return
	for day in DATES:
		if day>slot:
			request(seed_value,depth,day)
			return
	request(seed_value,depth,slot+30)

func activate(id: String) -> void:
	if id=="exit" and (guide or overview):
		page(false,false)
		return
	if id=="help" or id=="overview":
		page(id=="help" and not guide,id=="overview" and not overview)
		return
	if overview:
		if id.begins_with("metric"):
			study.metric = int(id.right(1))
			queue_redraw()
		if id.begins_with("month_") and job<0:
			var parts := id.split("_")
			page(false,false)
			request(seed_value,int(parts[1]),30*int(parts[2]))
		if id.begins_with("age_") and job<0:
			var parts := id.split("_")
			var d := int(parts[1])
			var j := int(parts[2])
			page(false,false)
			request(seed_value,d,VISITS[j] if d==10 else DATES[j])
		return
	if guide:
		return
	if id=="seed":
		seed_field.release_focus()
		var s := seed_field.text.strip_edges()
		if not s.is_valid_int() or s.to_int() < -2147483648 or s.to_int() > 2147483647:
			message = "Введите целое зерно от −2147483648 до 2147483647."
			queue_redraw()
		else:
			request(s.to_int(),depth,slot)
		return
	if id in ["seed-","seed+"]:
		var j := EXAMPLES.find(seed_value)
		request(EXAMPLES[posmod(j+(1 if id=="seed+" else -1),EXAMPLES.size())] if j>=0 else EXAMPLES[0],depth,slot)
		return
	if id.begins_with("floor"):
		var d := int(id.trim_prefix("floor"))
		request(seed_value,d,visits if d==10 else elapsed)
		return
	if not model:
		return
	match id:
		"higher","lower":
			var d := clampi(depth+(1 if id=="lower" else -1),1,10)
			request(seed_value,d,visits if d==10 else elapsed)
		"prev","next": pick(1+posmod(goal+(1 if id=="next" else -1),5))
		"start": request(seed_value,depth,0)
		"advance": advance()
		"later","earlier":
			request(seed_value,depth,slot+(1 if id=="later" else -1)*(1 if depth==10 else 30))
		"minus","plus": request(seed_value,depth,slot+(1 if id=="plus" else -1))
		"date0","date1","date2","date3":
			var j := int(id.right(1))
			request(seed_value,depth,VISITS[j] if depth==10 else DATES[j])
		"local":
			if model.index>0 and model.comparable and model.trip.band>0:
				option = 0
				show_path(not model.local)
		"out","return","back":
			back = (not back) if id=="back" else id=="return"
			option = 0
			show_path(model.local)
		"p0","p1","p2","p3":
			if int(id.right(1))<model.trip.paths.size():
				option = int(id.right(1))
				show_path()
		"old": chart.history = not chart.history
		"fixed": chart.anchors = not chart.anchors
		"change": chart.changes = not chart.changes
		"routes": chart.routes = not chart.routes
		"fit","exit": chart.fit()
		"+": chart.magnify(1.5,chart.size/2)
		"-": chart.magnify(1/1.5,chart.size/2)
		"break":
			if not model.breaks.is_empty():
				chart.history = true
				chart.focus(model.trace[model.breaks[0]],190)
		"door":
			chart.anchors = true
			chart.focus(model.pos(model.frame().marks[goal+1].cell),85)
	chart.sync()
	queue_redraw()

func button(id: String,r: Rect2,title: String,on:=false,hue:=MINT,fs:=15,enabled:=true) -> void:
	if enabled:
		hits[id] = r
	var hot := over == id and enabled
	box(r,Color(hue,.16) if on else (LIT if hot else INK),6,hue if hot or on else EDGE)
	mid(r.get_center().x,r.get_center().y,title,fs,(hue if on else FG) if enabled else DIM)

func time_text(seconds: float) -> String:
	var t := roundi(seconds)
	return "%d мин %02d с" % [t/60,t%60]

func _draw() -> void:
	hits.clear()
	draw_rect(Rect2(Vector2.ZERO,size),INK)
	draw_rect(Rect2(0,0,size.x,HEADER),PANEL)
	draw_line(Vector2(0,HEADER-1),Vector2(size.x,HEADER-1),EDGE)
	var origin := Vector2(43,40)
	ring(origin,21,GOLD,1.3)
	for j in 3:
		var p := origin+Vector2(0,j*7-9)
		draw_polyline(PackedVector2Array([p-Vector2(12,4),p+Vector2(0,3),p+Vector2(12,-4)]),GOLD,2,true)
	txt(82,29,"ДОЛЯ ИСКАТЕЛЯ",13,GOLD)
	txt(81,54,"Ярусы 02",22)
	if overview:
		button("overview",Rect2(size.x-200,22,175,38),"Вернуться к карте",true,MINT)
		study.render(self)
		return
	button("help",Rect2(size.x-59,22,39,38),"×" if guide else "?",guide,MINT,20)
	if guide:
		instructions()
		return
	var dx := (size.x-1360)*.5
	txt(246+dx,41,"ЯРУС",13,SOFT)
	for i in 10:
		button("floor%d"%(i+1),Rect2(302+dx+47*i,21,41,40),str(i+1),i+1==depth,GOLD,17)
	button("overview",Rect2(811+dx,22,100,38),"Сводка",false,BLUE,15,study.valid)
	txt(size.x-414,41,"Зерно",15,SOFT)
	button("seed-",Rect2(size.x-356,22,34,38),"‹",false,MINT,23)
	button("seed+",Rect2(size.x-189,22,34,38),"›",false,MINT,23)
	button("seed",Rect2(size.x-149,22,80,38),"Открыть",false,MINT,14,job<0)
	if not model:
		txt(32,138,message,19,RED)
		return
	var x := size.x-SIDE
	draw_rect(Rect2(x,HEADER,SIDE,size.y-HEADER),PANEL)
	draw_line(Vector2(x,HEADER),Vector2(x,size.y),EDGE)
	draw_line(Vector2(0,size.y-FOOT),Vector2(x,size.y-FOOT),EDGE)
	if chart.past:
		txt(x+20,HEADER+44,"Первый поход",26,BLUE)
		txt(x+20,HEADER+92,model.frame().marks[goal+1].name,21,FG)
		txt(x+20,HEADER+128,"Назад с грузом" if back else "Туда налегке",16,SOFT)
		txt(x+20,HEADER+166,time_text(model.old.seconds),23,BLUE)
		txt(x+20,HEADER+218,"Быстрее всего туда и обратно",15,SOFT)
		txt(x+20,HEADER+252,time_text(model.round_trip(0)),19,FG)
		txt(x+20,HEADER+328,"Отпустите Tab для возврата",17,BLUE)
		txt(x+20,HEADER+354,"к текущей карте.",17,BLUE)
		txt(24,size.y-FOOT*.5,"Первый поход   /   Масштаб и положение карты сохранены",16,BLUE)
		return
	sidebar(x+20,HEADER)
	var y := size.y-FOOT*.5
	if not message.is_empty():
		txt(24,y,message,15,GOLD if job>=0 else RED)
	elif chart.changes and model.index>0:
		txt(24,y,"Появился пол",15,MINT)
		txt(158,y,"Пол исчез",15,RED)
		txt(274,y,"Другая порода",15,Color("d4a0ff"))
		txt(436,y,("Изменилось %.1f%% поля" % (100.*model.frame().changed/(model.w*model.h))).replace(".",","),15,FG)
	elif chart.history and model.index>0:
		txt(24,y,"Первый путь",15,BLUE)
		txt(150,y,"×  Обрыв",15,RED)
		txt(254,y,"Обход" if model.local else "Сегодня",15,GOLD)
		txt(374,y,"Удерживайте Tab для сравнения карт",15,SOFT)
	else:
		txt(24,y,"Выберите цель на карте    ·    Колесо приближает    ·    Потяните карту мышью",15,SOFT)
	button("-",Rect2(x-219,y-17,36,34),"−",false,MINT,20)
	button("fit",Rect2(x-177,y-17,114,34),"Весь ярус")
	button("+",Rect2(x-57,y-17,36,34),"+",false,MINT,20)

func sidebar(x: float,y: float) -> void:
	var moved: bool = model.index>0
	var by_trip := depth==10
	var rate := "Постоянный" if depth<=2 else ("Переходный" if depth==6 else "Местные сдвиги")
	if by_trip:
		rate = "Новый план"
	var age := "Первый день" if slot==0 else "Спустя %d дн." % slot
	txt(x,y+27,"Поход %d"%(slot+1) if by_trip else age,21)
	txt(x+168,y+27,rate,14,MINT,140,HORIZONTAL_ALIGNMENT_RIGHT)
	var titles := ["1","2","7","13"] if by_trip else ["Начало","Месяц","Полгода","Год"]
	for j in 4:
		var at: int = VISITS[j] if by_trip else DATES[j]
		button("date%d"%j,Rect2(x+78*j,y+51,74,36),titles[j],slot==at,MINT,14,job<0)
	button("earlier",Rect2(x,y+98,39,32),"‹",false,MINT,21,slot>0 and job<0)
	button("later",Rect2(x+269,y+98,39,32),"›",false,MINT,21,job<0)
	var count: int = model.retained()
	mid(x+154,y+114,"Знакомых дорог   %d из %d"%[count,3 if by_trip else 5],15,FG)
	draw_line(Vector2(x,y+144),Vector2(x+308,y+144),EDGE)
	var target: Dictionary = model.frame().marks[goal+1]
	button("prev",Rect2(x,y+157,37,35),"‹",false,MINT,23)
	button("next",Rect2(x+271,y+157,37,35),"›",false,MINT,23)
	mid(x+154,y+174,target.name,22,FG)
	button("out",Rect2(x,y+204,150,36),"Туда налегке",not back,GOLD)
	button("return",Rect2(x+157,y+204,151,36),"Назад с грузом",back,GOLD)
	button("routes",Rect2(x,y+252,109,33),"Путь",chart.routes,GOLD)
	for i in model.trip.paths.size():
		button("p%d"%i,Rect2(x+119+i*49,y+252,42,33),str(i+1),i==option and not model.local,GOLD)
	txt(x,y+312,time_text(model.path.seconds),23,GOLD)
	var distance := "В полосе %d м" % model.trip.band if model.local else "%d м" % roundi(model.path.metres)
	txt(x+158,y+312,distance,16,FG,150,HORIZONTAL_ALIGNMENT_RIGHT)
	txt(x,y+346,"Быстрее всего туда и обратно",14,SOFT)
	txt(x,y+370,time_text(model.round_trip(model.index)),18,FG)
	if moved and model.comparable:
		var diff: float = model.round_trip(model.index)-model.round_trip(0)
		var delta := ("%+.1f мин" % (diff/60.0)).replace(".",",") if absf(diff)>60 else "%+d с"%roundi(diff)
		txt(x+130,y+370,delta+" к началу",14,RED if diff>0 else MINT,178,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_line(Vector2(x,y+394),Vector2(x+308,y+394),EDGE)
	if model.comparable:
		txt(x,y+418,"Доступно от старого пути",15,FG)
		txt(x+211,y+418,("%.1f%%" % model.steps_pct()).replace(".",","),17,BLUE,97,HORIZONTAL_ALIGNMENT_RIGHT)
		var pair: int = model.pair_band(goal)
		var verdict := "Оба пути в пределах %d м" % pair if pair else "Нужен обход дальше 60 м"
		if not moved or model.steps_pct()>=100:
			verdict = "Дорога первого похода" if slot==0 else "Весь прежний путь проходим"
		txt(x,y+444,verdict,15,MINT if pair==20 else (GOLD if pair else RED))
	else:
		txt(x,y+418,"Подвижная цель",15,BLUE)
		txt(x,y+444,"Залы исключены из подсчёта",15,SOFT)
	var near := "В пределах %d м" % model.trip.band if model.trip.band else "Рядом нет пути"
	button("local",Rect2(x,y+464,150,35),near if moved and model.comparable else "Рядом с первым",model.local,GOLD,14,moved and model.comparable and model.trip.band>0)
	button("break",Rect2(x+157,y+464,151,35),"Первый обрыв",false,RED,14,not model.breaks.is_empty())
	txt(x,y+529,"СЛОИ КАРТЫ",13,SOFT)
	button("old",Rect2(x,y+549,150,35),"Первый путь",chart.history and moved,BLUE,15,moved)
	button("change",Rect2(x+157,y+549,151,35),"Перемены",chart.changes and moved,MINT,15,moved)
	button("fixed",Rect2(x,y+595,199,35),"Постоянные места",chart.anchors,BLUE)
	button("door",Rect2(x+206,y+595,102,35),"К цели",false,BLUE)
	var caption := "Размер   %d × %d м" % [model.w*model.info.step,model.h*model.info.step]
	if chart.anchors and moved:
		caption = ("Сдвиг входа %.1f м   ·   цели %.1f м" % [model.shift(0),model.shift(goal+1)]).replace(".",",")
	elif depth==6:
		caption = "Реже сдвиги на "+("западе" if model.info.wideSide<0 else "востоке")+"  ·  чаще на "+("востоке" if model.info.wideSide<0 else "западе")
	elif moved:
		caption = "Первый путь   "+time_text(model.old.seconds)
	txt(x,y+657,caption,14,SOFT)
	txt(x,y+698,"F1   Справка        F2   Сводка за год",14,SOFT)

func instructions() -> void:
	txt(76,139,"Как стареет карта",32,GOLD)
	var rows := [
		["Знакомая дорога","Можно пройти туда и вернуться с грузом, отклоняясь от соответствующего первого пути не более чем на 20 м."],
		["Старый путь","Доля проходимых шагов в обе стороны. Даже один утраченный мост может вынудить идти в обход."],
		["Ярусы 1–9","1 и 2 постоянны. На 3–9 меняются отдельные районы. На 6 просторная сторона устойчивее узких галерей."],
		["Пробел   /   0","Пробел меняет срок, 0 возвращает к началу. Стрелки у счётчика сдвигают дату на месяц, PgUp и PgDn на день."],
		["Ярус 10","Время не меняет план. Пробел открывает следующий поход. Сравниваются только дороги к трём лестницам."],
		["↑   ↓    /    ←   →","Смена яруса и цели. Отправная точка — Устье или подъём I. Другие подъёмы служат ориентирами."],
		["1–4   /   R","Золотая линия — выбранный путь. R меняет направление. Сумма всегда по двум быстрейшим путям."],
		["L   /   В пределах…","Показать быстрый путь возле старой линии, если он ещё возможен. Допуск для текущего направления указан на кнопке."],
		["V   /   B   /   Tab","Голубым отмечен быстрейший путь первого похода. B приближает обрыв. Удерживайте Tab для сравнения карт."],
		["C   /   Z","Изменения породы и постоянные места. Вблизи голубой круг отмечает прежнюю точку перехода."],
		["Home   /   ПКМ","Весь ярус. Колесо меняет масштаб, мышью можно двигать карту. Синий — вода, чёрный — провал."],
		["Зерно   /   F2","Стрелки листают три готовых мира. Enter строит ярус по введённому числу. F2 показывает итог серии."]]
	for i in rows.size():
		txt(76,201+46*i,rows[i][0],16,MINT)
		txt(299,201+46*i,rows[i][1],16,FG)
	txt(76,773,"F1   /   Esc     Вернуться к карте",18,GOLD)
	txt(454,773,"Лаборатория показывает весь рельеф. Время оценочное, без разведки и отдыха.",15,SOFT)
