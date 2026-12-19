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
var depth := 1
# Relative dates on each floor. Slot 1 is the last day before a change on 3..9.
var slot := 0
var goal := 0
var back := false
var option := 0
var job := -1
var pending := {}
var cache := {}
var message := ""
var hits := {}
var over := ""
var guide := false
var tester

func _ready() -> void:
	get_window().min_size = Vector2i(1020,615)
	print("Layer01 audio driver=",AudioServer.get_driver_name())
	root = OS.get_executable_path().get_base_dir()
	if OS.has_feature("editor"):
		root = ProjectSettings.globalize_path("res://../bin/Layer01")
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
	request(seed_value,1,0)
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
	var epoch := 0 if d<=2 else (k if d==10 else maxi(k-1,0))
	if epoch>10000:
		message = "Достигнут предел опыта. Выберите первый поход."
		queue_redraw()
		return
	var base := "%d-%d.lyr" % [s,d]
	var id := base+"@"+str(epoch if epoch>2 else 0)
	var source := root.path_join("pack").path_join(base) if s in EXAMPLES and epoch<=2 else cache.get(id,"") as String
	if not source.is_empty():
		open_layer(source,s,d,k,epoch)
		return
	var exe := root.path_join("Strata.exe")
	if not FileAccess.file_exists(exe):
		message = "Нет Strata.exe рядом с картой."
		queue_redraw()
		return
	var dir := ProjectSettings.globalize_path("user://maps").path_join("%s_%d_%d" % [Time.get_unix_time_from_system(),OS.get_process_id(),Time.get_ticks_msec()])
	var args := PackedStringArray(["--seed",str(s),"--depth",str(d),"--out",dir])
	if epoch>2:
		args.append_array(PackedStringArray(["--epoch",str(epoch)]))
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
		message = "Не удалось открыть карту. Проверьте комплект «Ярусы 01»."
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
		chart.history = false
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
	seed_field.text = str(s)
	message = ""
	model.select(index,goal,back,option)
	chart.display(model,reset)
	return true

func show_path() -> void:
	model.select(model.index,goal,back,option)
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
	if e is InputEventKey and e.keycode==KEY_TAB and not seed_field.has_focus() and model and not guide:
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
			KEY_1:"p0",KEY_2:"p1",KEY_3:"p2",KEY_4:"p3"}
		if keys.has(key):
			activate(keys[key])
			get_viewport().set_input_as_handled()

func activate(id: String) -> void:
	if id=="help" or (guide and id=="exit"):
		guide = not guide
		chart.visible = not guide
		seed_field.visible = not guide
		queue_redraw()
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
			request(s.to_int(),depth,0)
		return
	if id in ["seed-","seed+"]:
		var j := EXAMPLES.find(seed_value)
		request(EXAMPLES[posmod(j+(1 if id=="seed+" else -1),EXAMPLES.size())] if j>=0 else EXAMPLES[0],depth,0)
		return
	if id.begins_with("floor"):
		request(seed_value,int(id.trim_prefix("floor")),0)
		return
	if not model:
		return
	match id:
		"higher","lower": request(seed_value,clampi(depth+(1 if id=="lower" else -1),1,10),0)
		"prev","next": pick(1+posmod(goal+(1 if id=="next" else -1),5))
		"start": request(seed_value,depth,0)
		"advance": request(seed_value,depth,slot+1)
		"earlier": request(seed_value,depth,maxi(0,slot-1))
		"out","return","back":
			back = (not back) if id=="back" else id=="return"
			option = 0
			show_path()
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
	txt(81,54,"Ярусы 01",22)
	button("help",Rect2(size.x-59,22,39,38),"×" if guide else "?",guide,MINT,20)
	if guide:
		instructions()
		return
	var dx := (size.x-1360)*.5
	txt(246+dx,41,"ЯРУС",13,SOFT)
	for i in 10:
		button("floor%d"%(i+1),Rect2(302+dx+47*i,21,41,40),str(i+1),i+1==depth,GOLD,17)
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
		txt(254,y,"Сегодня",15,GOLD)
		txt(374,y,"Удерживайте Tab для сравнения карт",15,SOFT)
	else:
		txt(24,y,"Выберите цель на карте    ·    Колесо приближает    ·    Потяните карту мышью",15,SOFT)
	button("-",Rect2(x-219,y-17,36,34),"−",false,MINT,20)
	button("fit",Rect2(x-177,y-17,114,34),"Весь ярус")
	button("+",Rect2(x-57,y-17,36,34),"+",false,MINT,20)

func sidebar(x: float,y: float) -> void:
	var stable := depth<=2
	var by_trip := depth==10
	var dated := not stable and not by_trip
	var moved: bool = model.index>0
	var day := 1+30*slot
	var rate := "План постоянен"
	if dated:
		var period := int(model.info.period)
		day = 1 if slot==0 else (period if slot==1 else 1+(slot-1)*period)
		rate = "Каждые %d дн." % period
	if by_trip:
		rate = "Новый план"
	txt(x,y+30,"Поход %d"%(slot+1) if by_trip else "День %d"%day,24)
	txt(x+130,y+30,rate,14,MINT,178,HORIZONTAL_ALIGNMENT_RIGHT)
	var advance := "Новый поход" if by_trip else ("+ 30 дней" if stable else ("До смены" if slot==0 else ("+ 1 день" if slot==1 else "Дальше")))
	button("start",Rect2(x,y+57,97,37),"В начало",false,MINT,15,slot>0 and job<0)
	button("earlier",Rect2(x+104,y+57,44,37),"‹",false,MINT,23,slot>0 and job<0)
	button("advance",Rect2(x+155,y+57,153,37),advance,true,MINT,15,job<0)
	var label := "Верхние дороги не меняются."
	if dated:
		label = "Завтра местность изменится." if slot==1 else "До следующей смены %d дн." % int(model.info.period)
	if by_trip:
		label = "До возвращения план сохранится."
	txt(x,y+116,label,14,SOFT)
	draw_line(Vector2(x,y+140),Vector2(x+308,y+140),EDGE)
	var target: Dictionary = model.frame().marks[goal+1]
	button("prev",Rect2(x,y+160,37,35),"‹",false,MINT,23)
	button("next",Rect2(x+271,y+160,37,35),"›",false,MINT,23)
	mid(x+154,y+177,target.name,22,FG)
	button("out",Rect2(x,y+210,150,38),"Туда налегке",not back,GOLD)
	button("return",Rect2(x+157,y+210,151,38),"Назад с грузом",back,GOLD)
	button("routes",Rect2(x,y+263,109,34),"Путь",chart.routes,GOLD)
	for i in model.trip.paths.size():
		button("p%d"%i,Rect2(x+119+i*49,y+263,42,34),str(i+1),i==option,GOLD)
	txt(x,y+328,time_text(model.path.seconds),24,GOLD)
	txt(x+165,y+328,"%d м" % roundi(model.path.metres),17,FG,143,HORIZONTAL_ALIGNMENT_RIGHT)
	txt(x,y+359,"Быстрее всего туда и обратно",14,SOFT)
	txt(x,y+385,time_text(model.round_trip(model.index)),18,FG)
	if moved and not (by_trip and goal>=3):
		var diff: float = model.round_trip(model.index)-model.round_trip(0)
		txt(x+127,y+385,(("%+.1f мин" % (diff/60.0)).replace(".",","))+" к началу",14,RED if diff>0 else MINT,181,HORIZONTAL_ALIGNMENT_RIGHT)
	var verdict := "Начало пути    ·    "+("Устье" if depth==1 else "Подъём I")
	if moved:
		verdict = "Старые шаги проходимы"
		if by_trip and goal>=3:
			verdict = "Зал теперь в другом месте" if model.shift(goal+1)>0 else "Положение зала совпало"
		elif model.trip.blocked>0:
			verdict = "Обход дальше 60 м от старого пути" if model.trip.band==0 else "Обход в пределах %d м от пути" % model.trip.band
	txt(x,y+421,verdict,15,FG if not moved else BLUE)
	button("break",Rect2(x,y+445,150,35),"Первый обрыв",false,RED,15,not model.breaks.is_empty())
	button("door",Rect2(x+157,y+445,151,35),"К цели",false,BLUE)
	draw_line(Vector2(x,y+501),Vector2(x+308,y+501),EDGE)
	txt(x,y+525,"СЛОИ КАРТЫ",13,SOFT)
	button("old",Rect2(x,y+548,150,37),"Первый путь",chart.history and moved,BLUE,15,moved)
	button("change",Rect2(x+157,y+548,151,37),"Перемены",chart.changes and moved,MINT,15,moved)
	button("fixed",Rect2(x,y+595,308,37),"Постоянные места",chart.anchors,BLUE)
	var caption := "Размер   %d × %d м" % [model.w*model.info.step,model.h*model.info.step]
	if chart.anchors and moved:
		caption = ("Сдвиг входа %.1f м   ·   цели %.1f м" % [model.shift(0),model.shift(goal+1)]).replace(".",",")
	elif moved:
		caption = "Первый путь   "+time_text(model.old.seconds)
	txt(x,y+658,caption,14,SOFT)
	txt(x,y+697,"Проверка генератора   /   F1   Справка",14,DIM)

func instructions() -> void:
	txt(76,139,"Как меняются дороги",32,GOLD)
	var rows := [
		["Ярусы 1 и 2","Карта постоянна. Нажмите на спуск, стоянку или убежище. На втором ярусе есть форпост."],
		["Ярусы 3–9","«До смены» показывает последний спокойный день. Ещё день — и дороги могут измениться."],
		["Ярус 10","Новый поход меняет план целиком, кроме площадок лестниц. Оба зала тоже переезжают."],
		["Пробел   /   0","Следующая дата или поход и возврат в начало. При смене яруса отсчёт начинается заново."],
		["↑   ↓    /    ←   →","Смена яруса и цели. Отправная точка — Устье или подъём I. Другие подъёмы служат ориентирами."],
		["1–4   /   R","Пути по времени. Возвращение рассчитано с грузом. Сумма всегда по двум быстрейшим путям."],
		["V   /   B","Голубая линия ведёт по старому пути. B приближает обрыв. Удерживайте Tab для сравнения карт."],
		["Обход","Проверяется любой путь в полосе 20 или 60 м от первого. Золотом показан выбранный путь без ограничений."],
		["C   /   Z","Изменения породы и постоянные места. Вблизи голубой круг отмечает прежнюю точку перехода."],
		["Home   /   ПКМ","Показать весь ярус. Колесо меняет масштаб, мышью можно двигать карту. Синий — вода, чёрный — провал."],
		["Зерно","Стрелки листают три готовых мира. Введите число и нажмите Enter. Новый ярус может занять несколько секунд."],
		["Граница опыта","Показана вся география. Время оценочное, без встреч и отдыха. Игроку ещё предстоит узнать дорогу."]]
	for i in rows.size():
		txt(76,201+46*i,rows[i][0],16,MINT)
		txt(299,201+46*i,rows[i][1],16,FG)
	txt(76,773,"F1   /   Esc     Вернуться к карте",18,GOLD)
