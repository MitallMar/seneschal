extends Control
var sys
var panel:=PanelContainer.new()
var box:=VBoxContainer.new()
var toast:Button
var cargo:Button
var mode:Button
var edge:Button
var rock:Button
var tab:=""
var message_site:Dictionary={}
var expiry:=0.
var status:Label
var progress:ProgressBar
var primary:Button
const ROLES:=[
	"Страж   ·   Сильнее всех в добыче\nНаблюдательность 1   ·   Минералы 2   ·   Добыча 3",
	"Разведчик   ·   Дальше замечает блеск\nНаблюдательность 3   ·   Минералы 1   ·   Добыча 2",
	"Маг   ·   Чувствует заряд и быстрее опознаёт\nНаблюдательность 2   ·   Минералы 3   ·   Добыча 1"
]
var alt:=false
const GOLD:=Color("f7d397")
const MINT:=Color("82ecdf")
const WHITE:=Color("e1edf0")

func _button(parent:Control,caption:String,action:Callable,active:=false)->Button:
	var b:=Button.new()
	b.focus_mode=Control.FOCUS_NONE
	b.text=caption
	b.add_theme_font_size_override("font_size",15)
	b.add_theme_stylebox_override("normal",sys.game._box(Color("28515a") if active else Color("10222ff5")))
	b.add_theme_stylebox_override("hover",sys.game._box(Color("365463")))
	b.add_theme_stylebox_override("pressed",sys.game._box(Color("426671")))
	b.add_theme_color_override("font_color",MINT if active else WHITE)
	b.pressed.connect(action)
	parent.add_child(b)
	return b

func setup(system):
	sys=system
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var controls=sys.game.controls
	for i in 3: sys.game.buttons[i].tooltip_text=ROLES[i]
	cargo=_button(controls,"",toggle.bind("bag"))
	mode=_button(controls,"",toggle.bind("policy"))
	edge=_button(controls,"",change_outline)
	rock=_button(controls,"",change_rock)
	mode.tooltip_text="Постоянное распоряжение при обнаружении"
	edge.tooltip_text="Контур известных находок в поле зрения"
	rock.tooltip_text="Сравнить высоту скал без изменения разведки"
	add_child(panel)
	panel.add_theme_stylebox_override("panel",sys.game._box(Color("0a1823fa")))
	panel.custom_minimum_size.x=316
	panel.add_child(box)
	box.add_theme_constant_override("separation",7)
	panel.visible=false
	toast=_button(self,"",jump,true)
	toast.position=Vector2(18,65)
	toast.visible=false
	toast.tooltip_text="Показать место"
	refresh()

func detach():
	for b in [cargo,mode,edge,rock]: b.queue_free()
	queue_free()

func change_rock():
	sys.game.set_rock_height(not sys.game.low_rock)
	refresh()

func change_outline():
	sys.outline=not sys.outline
	sys._scan(false)
	refresh()

func _label(text:String,col:=WHITE,sz:=15)->Label:
	var label:=Label.new()
	label.text=text
	label.add_theme_font_size_override("font_size",sz)
	label.add_theme_color_override("font_color",col)
	box.add_child(label)
	return label

func say(line:String,s:Dictionary={}):
	toast.text=line
	toast.reset_size()
	toast.visible=true
	message_site=s
	expiry=sys.clock+5.

func jump():
	if message_site.is_empty():
		toast.visible=false
		return
	sys.game.follow=false
	sys.game.focus=message_site.obj.position
	sys.game._pose()
	sys.choose(message_site)

func toggle(which:String):
	tab="" if tab==which else which
	refresh()

func show_site():
	tab="site"
	refresh()

func _set_policy(i:int):
	sys.policy=i
	refresh()

func _start(i:int):
	sys.actor=i
	sys.begin()

func _drop(i:int):
	sys.bag.drop(i)
	refresh()

func refresh():
	var bag=sys.bag
	cargo.text="I   Груз   %.2f кг"%(bag.mass()/1000.)
	mode.text="R   "+sys.ALERT[sys.policy]
	edge.text="V   Жилы "+("+" if sys.outline else "−")
	rock.text="H   "+("Низкие скалы" if sys.game.low_rock else "Высокие скалы")
	for child in box.get_children():
		box.remove_child(child)
		child.queue_free()
	panel.visible=tab!=""
	if not panel.visible: return
	var header:=HBoxContainer.new()
	box.add_child(header)
	var nameplate:=Label.new()
	nameplate.text={"site":"Место осмотра","bag":"Груз отряда","policy":"При находке"}[tab]
	nameplate.size_flags_horizontal=SIZE_EXPAND_FILL
	nameplate.add_theme_font_size_override("font_size",19)
	nameplate.add_theme_color_override("font_color",GOLD)
	header.add_child(nameplate)
	_button(header,"×",toggle.bind(tab))
	match tab:
		"policy":
			var labels:=["Пропустить","Сообщить и идти дальше","Остановить отряд","Включить паузу"]
			for i in 4: _button(box,labels[i],_set_policy.bind(i),sys.policy==i)
			_label("Приказ действует на новые находки.",GOLD,14)
			_label("Стой отменяет движение.\nПауза сохраняет очередь.",WHITE,14)
		"bag":
			_label("%d / %d г"%[bag.mass(),bag.LIMIT],MINT,18)
			var gauge:=ProgressBar.new()
			gauge.show_percentage=false
			gauge.custom_minimum_size.y=7
			gauge.max_value=bag.LIMIT
			gauge.value=bag.mass()
			box.add_child(gauge)
			_button(box,"Кирка   ·   "+("в отряде" if sys.pickaxe else "оставлена"),func():
				if sys.job.is_empty():
					sys.pickaxe=not sys.pickaxe
					refresh()
				else: say("Сначала завершите работу."),sys.pickaxe)
			if bag.rows.is_empty(): _label("В сумке пока пусто.")
			else:
				var scroll:=ScrollContainer.new()
				scroll.custom_minimum_size=Vector2(300,mini(290,bag.rows.size()*66))
				box.add_child(scroll)
				var rows:=VBoxContainer.new()
				scroll.add_child(rows)
				rows.size_flags_horizontal=SIZE_EXPAND_FILL
				for i in bag.rows.size():
					var row:Dictionary=bag.rows[i]
					var item:=HBoxContainer.new()
					rows.add_child(item)
					var txt:=Label.new()
					txt.add_theme_font_size_override("font_size",14)
					txt.size_flags_horizontal=SIZE_EXPAND_FILL
					txt.text="%s × %d   ·   %d г\n%s  ·  Заряд %d%%"%[row.kind,row.count,row.grams*row.count,sys.QUALITY[row.quality],row.charge]
					item.add_child(txt)
					_button(item,"−1",_drop.bind(i)).tooltip_text="Выбросить одну штуку"
				_label("−1   Выбросить одну штуку",GOLD,14)
		"site": _site()
	if tab!="site" and not sys.job.is_empty():
		_button(box,"К текущей работе",func(): sys.choose(sys.job.site))
	panel.reset_size()

func _site():
	var s:Dictionary=sys.selected
	_label(s.label if s.known else "Блеск в породе",MINT,19)
	if s.checked:
		_label(sys.DETAILS[s.kind] if s.label!="Исчерпано" else "Всё собрано.")
		if s.left>0: _label("%d шт. по %d г   ·   Заряд %d%%"%[s.left,s.grams,s.charge],GOLD)
	elif not s.known: _label("Проверить камень вблизи?")
	else: _label("Нужен осмотр вблизи.")
	if not sys.job.is_empty():
		if sys.job.site!=s:
			_button(box,"К текущей работе",func(): sys.choose(sys.job.site))
			return
		status=_label("",GOLD)
		progress=ProgressBar.new()
		progress.custom_minimum_size.y=17
		progress.show_percentage=false
		box.add_child(progress)
		_button(box,"Отменить работу",sys.cancel)
		return
	if s.checked and s.left==0: return
	var action:="Осмотреть" if not s.checked else ("Собрать" if s.kind==3 else "Добыть")
	_label(action+"   ·   выберите исполнителя",GOLD)
	for i in 3:
		var text:=" %s   ·   %.1f с"%[sys.game.NAMES[i],sys.duration(s,i)]
		if s.checked:
			var quality:int=0 if s.kind==3 else sys.SKILL[i]
			text+="   ·   %d × %s"%[sys.yield_count(s,i),sys.QUALITY[quality]]
		var b:=_button(box,text,_start.bind(i),i==sys.actor)
		b.tooltip_text=ROLES[i]
		if i==sys.actor: primary=b
	if s.checked and s.kind!=3 and not sys.pickaxe: _label("Верните кирку в разделе «Груз».",GOLD)

func _process(_delta):
	if not visible or not sys.game.trial: return
	if sys.clock>=expiry: toast.visible=false
	if panel.visible:
		panel.position=Vector2(size.x-panel.size.x-18,68)
		if tab=="site" and not sys.job.is_empty() and sys.job.site==sys.selected:
			var j:Dictionary=sys.job
			status.text=sys.game.NAMES[j.actor]+"   ·   "+("Подходит" if j.walking else j.label)
			progress.value=j.done/j.total*100.
	alt=Input.is_key_pressed(KEY_ALT)
	queue_redraw()

func anchor(s:Dictionary)->Vector2:
	return sys.game.camera.unproject_position(s.obj.position+Vector3.UP*(s.obj.height+.15))

func marked(s:Dictionary)->bool:
	return s.known and (alt or s.until>sys.clock)

func pick(at:Vector2)->bool:
	var nearest:=INF
	var target:Dictionary={}
	var scale_px:=size.y/float(sys.game.span)
	for s in sys.sites:
		if not s.seen and not marked(s): continue
		var point:=anchor(s)
		var base:Vector2=sys.game.camera.unproject_position(s.obj.position)
		var d:=at.distance_to(Geometry2D.get_closest_point_to_segment(at,base,point))
		var width:=maxf(29.,ThemeDB.fallback_font.get_string_size(s.label,HORIZONTAL_ALIGNMENT_LEFT,-1,15).x+20)
		if marked(s) and Rect2(point-Vector2(width*.5,36),Vector2(width,34)).has_point(at): d=0.
		elif not s.seen or d>maxf(13.,.68*scale_px): continue
		if d<nearest:
			nearest=d
			target=s
	if target.is_empty(): return false
	sys.choose(target)
	return true

func _draw():
	if not sys.game.trial: return
	for s in sys.sites:
		if not marked(s): continue
		var p:=anchor(s)
		if not Rect2(Vector2.ZERO,size).has_point(p): continue
		var ink:=GOLD if s.label=="?" else MINT
		var font:=ThemeDB.fallback_font
		var w:=maxf(29.,font.get_string_size(s.label,HORIZONTAL_ALIGNMENT_LEFT,-1,15).x+20)
		var rect:=Rect2(p-Vector2(w*.5,36),Vector2(w,27))
		draw_rect(rect,Color("091b27f5"))
		draw_line(p-Vector2(w*.5,9),p+Vector2(w*.5,-9),ink,2.)
		draw_colored_polygon(PackedVector2Array([p,p-Vector2(5,8),p+Vector2(5,-8)]),ink)
		draw_string(font,rect.position+Vector2(0,19),s.label,HORIZONTAL_ALIGNMENT_CENTER,w,15,ink)
