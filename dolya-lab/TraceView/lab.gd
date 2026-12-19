extends "res://ink.gd"

const Packet := preload("res://packet.gd")
const Chart := preload("res://chart.gd")
const SIDE := 406.0
const HEADER := 82.0
const FOOT := 112.0
const WHY := {"ok":"Условия выполнены", "gallery":"Не хватает галерей",
	"diversity":"Не хватает обходов", "closed":"Путь закрыт"}
var chart := Chart.new()
var model
var seed_field := LineEdit.new()
var pressure := LineEdit.new()
var root: String
var sources := ["site.d3v","layer.d3v"]
var world := 0
var leg := 4
var reverse := false
var heavy := false
var after := true
var option := 0
var inspected := -1
var hits := {}
var over := ""
var message := ""
var job := -1
var output := ""
var show_help := false
var tester

func _ready() -> void:
	get_window().min_size = Vector2i(1020,615)
	print("Route05 audio driver=",AudioServer.get_driver_name())
	root = OS.get_executable_path().get_base_dir()
	if OS.has_feature("editor"):
		root = ProjectSettings.globalize_path("res://../bin/Route05")
		for arg in OS.get_cmdline_user_args():
			if arg.begins_with("--data="):
				root = arg.trim_prefix("--data=")
	for i in 2:
		sources[i] = root.path_join(sources[i])
	add_child(chart)
	chart.picked.connect(pick)
	chart.inspect.connect(func(i): inspected=i; queue_redraw())
	for field in [seed_field,pressure]:
		add_child(field)
		field.alignment = HORIZONTAL_ALIGNMENT_CENTER
		field.add_theme_font_size_override("font_size",17)
		field.add_theme_color_override("font_color",FG)
		field.max_length = 11 if field == seed_field else 3
		field.text_submitted.connect(func(_value): generate())
		field.tooltip_text = "Целое число от −2147483648 до 2147483647" if field == seed_field else "Доля преград без готового перехода, от 0 до 100"
		for key in ["normal","focus","read_only"]:
			var skin := StyleBoxFlat.new()
			skin.bg_color = INK
			skin.set_corner_radius_all(6)
			skin.border_color = MINT if key == "focus" else EDGE
			skin.set_border_width_all(1)
			field.add_theme_stylebox_override(key,skin)
	resized.connect(layout)
	layout()
	open_map(0)
	if "--smoke" in OS.get_cmdline_user_args():
		tester = preload("res://smoke.gd").new()
		tester.run.call_deferred(self)

func layout() -> void:
	chart.position = Vector2(0,HEADER)
	chart.size = Vector2(size.x-SIDE,size.y-HEADER-FOOT)
	seed_field.position = Vector2(size.x-547,22)
	seed_field.size = Vector2(150,39)
	pressure.position = Vector2(size.x-267,22)
	pressure.size = Vector2(62,39)
	queue_redraw()

func open_map(which: int,custom:="") -> void:
	var fresh := Packet.new()
	if not fresh.read_file(sources[which] if custom.is_empty() else custom):
		message = "Не удалось прочитать карту. Проверьте комплект Route05."
		queue_redraw()
		return
	if not custom.is_empty():
		sources[which] = custom
	if which != world:
		leg = 0 if which else 4
		reverse = which == 1
		heavy = reverse
		after = true
	world = which
	model = fresh
	message = ""
	inspected = -1
	chart.display(model)
	seed_field.text = str(int(model.info.seed))
	pressure.text = str(int(model.info.pressure))
	update_trip()

func update_trip() -> void:
	if model.states[int(after)].get("extra") == null:
		heavy = reverse
	model.select(after,leg,reverse,heavy)
	pick(0)

func pick(i: int) -> void:
	if i > 0 and i >= model.lines.size():
		return
	option = i
	chart.selected = i
	chart.layer.queue_redraw()
	queue_redraw()

func generate() -> void:
	if job >= 0:
		return
	seed_field.release_focus()
	pressure.release_focus()
	var s := seed_field.text.strip_edges()
	var p := pressure.text.strip_edges()
	if not s.is_valid_int() or s.to_int() < -2147483648 or s.to_int() > 2147483647 or not p.is_valid_int() or p.to_int() < 0 or p.to_int() > 100:
		message = "Введите целое зерно и давление от 0 до 100."
		queue_redraw()
		return
	var exe := root.path_join("TraceGenerate.exe")
	if not FileAccess.file_exists(exe):
		message = "Не найден TraceGenerate.exe рядом с просмотрщиком."
		queue_redraw()
		return
	var folder := ProjectSettings.globalize_path("user://maps")
	DirAccess.make_dir_recursive_absolute(folder)
	output = folder.path_join("%s_%s_%s_%s.d3v" % ["layer" if world else "site",s.to_int(),p.to_int(),Time.get_unix_time_from_system()])
	var args := PackedStringArray(["--layer"] if world else ["--surface",root.path_join("14.d3")])
	args.append_array(PackedStringArray(["--seed",str(s.to_int()),"--pressure",str(p.to_int()),"--brief","--compare","--view",output]))
	job = OS.create_process(exe,args,false)
	message = "Идёт расчёт. Пока показана предыдущая карта." if job >= 0 else "Не удалось запустить генератор."
	seed_field.editable = job < 0
	pressure.editable = job < 0
	queue_redraw()

func _process(_dt: float) -> void:
	if job >= 0 and not OS.is_process_running(job):
		var code := OS.get_process_exit_code(job)
		job = -1
		seed_field.editable = true
		pressure.editable = true
		if FileAccess.file_exists(output):
			open_map(world,output)
		else:
			message = "Карта отклонена. Осталась прежняя." if code == 3 else "Ошибка генератора. Проверьте комплект файлов."
		queue_redraw()

func hit_at(p: Vector2) -> String:
	for id in hits:
		if hits[id].has_point(p):
			return id
	return ""

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		var id := hit_at(e.position)
		if over != id:
			over = id
			mouse_default_cursor_shape = CURSOR_POINTING_HAND if id else CURSOR_ARROW
			queue_redraw()
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		activate(hit_at(e.position))

func _input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed:
		for field in [seed_field,pressure]:
			if field.has_focus() and not field.get_global_rect().has_point(e.position):
				field.release_focus()

func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		var key: int = e.physical_keycode if e.physical_keycode else e.keycode
		var keys := {KEY_SPACE:"toggle",KEY_LEFT:"prev",KEY_RIGHT:"next",KEY_R:"reverse",
			KEY_G:"load",KEY_HOME:"fit",KEY_F1:"help",KEY_ESCAPE:"exit",KEY_M:"switch",
			KEY_1:"p0",KEY_2:"p1",KEY_3:"p2",KEY_4:"p3",KEY_B:"sites",KEY_C:"cuts",KEY_V:"other"}
		if keys.has(key):
			activate(keys[key])
			get_viewport().set_input_as_handled()

func activate(id: String) -> void:
	if id == "help" or (show_help and id == "exit"):
		show_help = not show_help
		chart.visible = not show_help
		queue_redraw()
		return
	if id == "exit":
		chart.pinned = -1
		chart.point(-1)
		chart.fit()
		return
	if id == "generate":
		generate()
		return
	if id in ["site","layer","switch","reset"] and job < 0:
		if id == "reset":
			sources[world] = root.path_join("layer.d3v" if world else "site.d3v")
		open_map({"site":0,"layer":1,"switch":1-world,"reset":world}[id])
		return
	if not model:
		return
	match id:
		"prev","next":
			leg = posmod(leg+(1 if id=="next" else -1),model.legs.size())
			chart.fit()
		"reverse": reverse = not reverse
		"load": heavy = not heavy
		"before","after","toggle": after = not after if id=="toggle" else id=="after"
		"other": chart.others = not chart.others
		"cuts": chart.danger = not chart.danger
		"sites":
			chart.sites = not chart.sites
			chart.pinned = -1
			chart.point(-1)
		"fit": chart.fit()
		"+": chart.magnify(1.5,chart.size/2)
		"-": chart.magnify(1/1.5,chart.size/2)
		"locate":
			if inspected >= 0:
				chart.focus_site(inspected)
		"cycle":
			if model.info.sites.size():
				chart.sites = true
				chart.pinned = (inspected+1)%model.info.sites.size()
				chart.point(-1)
		"p0","p1","p2","p3":
			pick(int(id.right(1)))
			return
	if id in ["prev","next","reverse","load","before","after","toggle"]:
		update_trip()
	chart.sync()
	queue_redraw()

func button(id: String,r: Rect2,title: String,on:=false,hue:=MINT,fs:=15) -> void:
	hits[id] = r
	var hot := over == id
	box(r,Color(hue,.20) if on else (LIT if hot else INK),6,hue if hot or on else EDGE)
	mid(r.get_center().x,r.get_center().y,title,fs,hue if on else FG)

func _draw() -> void:
	hits.clear()
	draw_rect(Rect2(Vector2.ZERO,size),INK)
	draw_rect(Rect2(0,0,size.x,HEADER),PANEL)
	draw_line(Vector2(0,HEADER-1),Vector2(size.x,HEADER-1),EDGE)
	var origin := Vector2(45,40)
	ring(origin,21,GOLD,1.3)
	for d in [Vector2.RIGHT,Vector2.DOWN]:
		draw_line(origin-d*26,origin+d*26,GOLD,1)
	diamond(origin,12,GOLD)
	diamond(origin,7,PANEL)
	txt(84,30,"ДОЛЯ ИСКАТЕЛЯ",14,GOLD)
	txt(83,54,"Лаборатория пути",21)
	button("site",Rect2(316,21,128,40),"Участок",world==0)
	button("layer",Rect2(449,21,146,40),"Весь ярус",world==1)
	button("reset",Rect2(609,21,88,40),"Пример")
	txt(size.x-608,41,"Зерно",15,SOFT)
	txt(size.x-370,41,"Давление",15,SOFT)
	button("generate",Rect2(size.x-187,21,116,40),"Расчёт…" if job>=0 else "Построить",job<0,GOLD)
	button("help",Rect2(size.x-59,21,39,40),"×" if show_help else "?",show_help,MINT,20)
	if not model:
		txt(32,138,message,19,RED)
		return
	if show_help:
		instructions()
		return
	footer()
	sidebar()

func footer() -> void:
	var y := size.y-FOOT
	var right := size.x-SIDE
	draw_line(Vector2(0,y),Vector2(right,y),EDGE)
	button("other",Rect2(22,y+14,134,35),"Все пути",chart.others,BLUE)
	button("sites",Rect2(164,y+14,139,35),"Преграды",chart.sites,FG)
	if world == 0:
		button("cuts",Rect2(311,y+14,160,35),"Узкие места",chart.danger,PINK)
	else:
		txt(320,y+31,"Без пробных перекрытий",14,SOFT)
	button("-",Rect2(right-233,y+14,36,35),"−",false,MINT,20)
	button("fit",Rect2(right-191,y+14,126,35),"Вся карта")
	button("+",Rect2(right-59,y+14,36,35),"+",false,MINT,20)
	if message:
		txt(24,y+80,message,16,GOLD if job>=0 else RED)
		return
	diamond(Vector2(32,y+80),7,FG)
	txt(48,y+80,"Преграда",14,SOFT)
	diamond(Vector2(162,y+80),7,MINT if after else RED)
	txt(178,y+80,"Исправлено" if after else "Будет изменено",14,SOFT)
	draw_line(Vector2(330,y+80),Vector2(350,y+80),BLUE,5)
	txt(360,y+80,"Вода",14,SOFT)
	draw_rect(Rect2(443,y+74,16,12),Color("070b10"))
	draw_rect(Rect2(443,y+74,16,12),DIM,false)
	txt(470,y+80,"Провал",14,SOFT)
	txt(right-323,y+80,"Колесо — масштаб    ·    ЛКМ — сдвиг",14,SOFT)

func sidebar() -> void:
	var left := size.x-SIDE
	var x := left+24
	var width := SIDE-48
	var t: Dictionary = model.trip
	var s: Dictionary = model.info
	draw_rect(Rect2(left,HEADER,SIDE,size.y-HEADER),PANEL)
	draw_line(Vector2(left,HEADER),Vector2(left,size.y),EDGE)
	txt(x,108,("ЯРУС" if world else "УЧАСТОК")+"   /   %d × %d м" % [s.w*s.step,s.h*s.step],14,SOFT)
	txt(x+184,108,"№ %d   ·   %d%%" % [s.seed,s.pressure],14,GOLD,174,HORIZONTAL_ALIGNMENT_RIGHT)
	button("before",Rect2(x,130,174,40),"До правок",not after,RED)
	button("after",Rect2(x+182,130,176,40),"После правок",after)
	var fails := 0
	for tr in s.before.trips:
		fails += int(tr.reason!="ok")
	var note := "Исправлено преград  %d из %d" % [s.changes,s.sites.size()] if after else "Не пройдено проверок  %d из %d" % [fails,s.before.trips.size()]
	txt(x,192,note,15,MINT if after or not fails else RED)
	draw_line(Vector2(x,213),Vector2(x+width,213),EDGE)
	button("prev",Rect2(x,231,40,43),"‹",false,MINT,26)
	button("next",Rect2(x+318,231,40,43),"›",false,MINT,26)
	mid(x+179,251,model.name_for(t.from)+"   →   "+model.name_for(t.to),23)
	button("reverse",Rect2(x,289,174,37),"Обратно" if reverse else "Туда",reverse,BLUE)
	if model.states[int(after)].get("extra") != null:
		button("load",Rect2(x+182,289,176,37),"С грузом" if heavy else "Налегке",heavy,GOLD)
	else:
		mid(x+270,307,"С грузом" if heavy else "Налегке")
	txt(x,351,"ПУТИ   %d" % t.paths.size(),14,FG)
	var info: String = WHY[t.reason] if model.standard else "Вне условий приёмки"
	if t.galleries >= 0 and t.reason == "ok" and model.standard:
		info = "Галерей  %d" % t.galleries
	txt(x+90,351,info,14,MINT if t.reason=="ok" else RED,268,HORIZONTAL_ALIGNMENT_RIGHT)
	for i in t.paths.size():
		var p: Dictionary = t.paths[i]
		var y: int = 371+i*42
		var r := Rect2(x,y,width,37)
		var id := "p"+str(i)
		hits[id] = r
		var hue: Color = PALETTE[i]
		box(r,Color(hue,.14) if i==option else (LIT if id==over else INK),6,hue if i==option or id==over else Color.TRANSPARENT)
		draw_line(Vector2(x+14,y+19),Vector2(x+41,y+19),hue,4,true)
		txt(x+53,y+18,"Путь %d"%(i+1),15,hue)
		txt(x+120,y+18,"%d м"%roundi(p.length),15,FG,83,HORIZONTAL_ALIGNMENT_RIGHT)
		var sec := roundi(p.seconds)
		txt(x+208,y+18,"≈ %d мин %02d с"%[sec/60,sec%60],15,FG,136,HORIZONTAL_ALIGNMENT_RIGHT)
	if t.paths.is_empty():
		box(Rect2(x,380,width,116),Color(RED,.06))
		mid(x+179,418,"Нет доступного пути",20,RED)
		mid(x+179,458,"Смените условия или этап",15,SOFT)
	else:
		profile(x,553+minf(32,(size.y-820)*.2),width,t.paths[option])
	var y := size.y-112
	draw_line(Vector2(x,y),Vector2(x+width,y),EDGE)
	if inspected >= 0:
		var site: Dictionary = s.sites[inspected]
		txt(x,y+27,"%02d   "%(inspected+1)+model.label(site),16,FG)
		button("locate",Rect2(x,y+53,169,36),"Приблизить")
	else:
		var cuts := "Сечения не проверялись" if world else "Критических сечений   %d" % model.cuts.size()
		if t.paths.is_empty():
			cuts = "Нет пути для проверки"
		txt(x,y+27,cuts,16,PINK if not model.cuts.is_empty() else SOFT)
		txt(x,y+70,"Ромб — сведения",14,SOFT)
	button("cycle",Rect2(x+181,y+53,177,36),"Другая преграда" if inspected>=0 else "Найти преграду")

func profile(x: float,y: float,width: float,p: Dictionary) -> void:
	var pts: PackedVector2Array = model.heights[option]
	var low := INF
	var high := -INF
	for a in pts:
		low = minf(a.y,low)
		high = maxf(a.y,high)
	var height := clampf(60+(size.y-820)*0.6,60,130)
	var hue: Color = PALETTE[option]
	txt(x,y,"ВЫСОТА",13,SOFT)
	txt(x+113,y,"Набор   %.1f м" % p.ascent,14,hue,245,HORIZONTAL_ALIGNMENT_RIGHT)
	var line := PackedVector2Array()
	var k := (width-54)/maxf(0.01,pts[-1].x)
	var span := maxf(.01,high-low)
	for a in pts:
		line.append(Vector2(x+a.x*k,y+20+(high-a.y)*height/span))
	for d in [0.0,0.5,1.0]:
		var row: float = y+20+d*height
		draw_line(Vector2(x,row),Vector2(x+width-54,row),EDGE)
		if d != .5:
			txt(x+width-52,row,"%.1f"%lerpf(high,low,d),13,SOFT,52,HORIZONTAL_ALIGNMENT_RIGHT)
	draw_polyline(line,hue,1.8,true)
	var names := ["","","Брод","Ступени","Зацепы","Верёвка","Настил","Порог"]
	var tags := PackedStringArray()
	for i in range(2,8):
		if p.crossings[i]:
			tags.append(names[i])
	txt(x,y+height+46,"  ·  ".join(tags) if tags.size() else "Пешком",13,SOFT,width)

func instructions() -> void:
	txt(76,146,"Как читать карту",32,GOLD)
	var rows := [
		["Пробел","До и после исправлений. Выбранные направление, груз и масштаб сохраняются."],
		["←   →    /    1–4","Пара целей и номер пути по времени. Линии могут совпадать на части дороги."],
		["R    /    G","Смена направления и груза. Для приёмки важны путь туда налегке и возврат с грузом."],
		["M    /    Пример","Участок или весь ярус. «Пример» возвращает исходное зерно этой карты."],
		["B    /    Ромб","Показать преграды. Щёлкните ромб для сведений и приближения. Цвет отмечает правку."],
		["C    /    Розовые черты","Пробное перекрытие любой такой полосы отрезает цель. Проверка выборочная, только на участке."],
		["V    /    Колесо    /    Home","Другие пути, масштаб и возврат ко всей карте. Для сдвига потяните мышью."],
		["Зерно и давление","На участке меняются преграды, на ярусе также меняется рельеф. 100% — без готовых переходов."],
		["Время","Оценка без очередей. Подъём по верёвке на 10 м занимает 20 с налегке или 50 с с грузом."],
		["Высота","Метры вдоль пути. Масштаб подбирается для каждого профиля. Указана сумма подъёмов."],
		["Предел поиска","Показано до четырёх вариантов. Число найденных путей может быть меньше реального."]]
	for i in rows.size():
		txt(76,206+48*i,rows[i][0],16,MINT)
		txt(328,206+48*i,rows[i][1],16,FG)
	txt(76,761,"F1   /   Esc     Вернуться к карте",18,GOLD)
