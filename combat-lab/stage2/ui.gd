extends "res://pages.gd"
## Keyboard and ordinary pointer input drive the same commands as the lab.
var clipper=Control.new()
var clock_fraction=0.
var refreshed=0.
var probe_hash=0
var captures=0
var dragging=false
var initial_type=true
var previous_hits=0

func _ready():
	var args=OS.get_cmdline_user_args()
	var opt=args.find("--qa")
	if opt>=0 and opt+1<args.size() and DirAccess.dir_exists_absolute(args[opt+1]):qa=args[opt+1]
	game_name="user://campaign.dat" if qa=="" else qa+"/qa-campaign.dat"
	clipper.position=MAP.position
	clipper.size=MAP.size
	clipper.z_index=-1
	clipper.mouse_filter=Control.MOUSE_FILTER_IGNORE
	clipper.clip_contents=true
	add_child(clipper)
	clipper.add_child(chart)
	add_child(chime)
	update_view()
	if qa!="":probe()

func _draw():
	hud()
	if page!="":show_page()

func update_view():
	chart.x=x
	chart.sel=sel
	chart.aim=aim
	chart.cursor=mouse-MAP.position
	chart.blink=fmod(spin,1.)
	chart.queue_redraw()
	queue_redraw()

func _process(delta):
	spin+=delta
	refreshed+=delta
	var s=x.s
	if not s.paused and page=="" and s.result=="":
		var step=SPEEDS[rate]
		if s.phase=="fight" or x.s.t-x.s.last_harm<6:step=mini(step,12)
		clock_fraction+=minf(delta,.10)*step
		var amount=int(clock_fraction)
		if amount>0:
			clock_fraction-=amount
			# Limit a rendered frame's work and stop as soon as the situation changes.
			var start=Time.get_ticks_usec()
			while amount>0 and not s.paused:
				var prior=s.phase
				var block=mini(amount,24 if s.policy!=0 else 96)
				x.run(block,true)
				amount-=block
				if s.phase=="fight" and prior!="fight":
					amount=0
					if not s.paused:note("Бой. Ход ограничен до ×12.")
				if Time.get_ticks_usec()-start>21500:break
			if s.paused:
				notice_end=0
				clock_fraction=0
				chime.cue("victory" if s.phase=="end" else ("alarm" if alert() else "pause"))
				if s.phase=="end":open_page("book")
				if s.phase=="fight" and chart.scale_id==0:focus_group(2)
			elif s.t-s.last_harm<3 and previous_hits<x.m.harm:chime.cue("bite")
			previous_hits=x.m.harm
			if aim>=0 and not aim in s.seen_now:aim=-1
	if refreshed>.065:
		refreshed=0.
		update_view()
		if qa!="":probe()

func alert():
	return x.s.stop.begins_with("Предупреждение") or x.s.stop in ["Угроза остаётся","Ближняя угроза","Нужна перевязка"]

func note(words):
	notice=words
	notice_end=Time.get_ticks_msec()+3400

func open_page(which):
	if page=="":was_running=not x.s.paused
	page=which
	page_n=0
	if page=="seed":
		typed=str(x.s.seed)
		initial_type=true
	if page in ["book","truth"]:log_cache=make_log()
	zones.clear()
	update_view()

func cancel_place():
	chart.placing=""
	chart.origin=Vector2.ZERO

func select(id):
	cancel_place()
	sel=id
	chime.cue("focus")
	if id>=0 and chart.scale_id>=1 and not chart.visible_point(chart.pt(x.people[id].p),-12):chart.focus(x.people[id].p,chart.scale_id)

func focus_group(level=3):
	var centre=x.people[sel].p if sel>=0 else x.watch.centre(x)
	if sel<0 and x.s.phase=="hide":centre=x.s.rally
	if sel<0 and x.s.phase=="ready":centre=x.mine()
	if sel<0 and x.s.phase=="end":centre=L.HOME
	if sel<0 and x.s.phase=="fight":
		var live=x.people.filter(x.alive)
		if not live.is_empty():
			centre=live[0].p
			var r=x.s.reports.get(x.s.alert_id,{})
			if not r.is_empty() and x.s.t-r.at<30:centre=centre.lerp(r.p,.5)
	chart.focus(centre,level)

func play():
	notice_end=0
	var s=x.s
	if s.phase=="end":
		open_page("book")
		return
	if s.phase=="ready":
		cancel_place()
		x.order("go")
		chart.focus(Vector2.ZERO,0)
		s.paused=false
	elif s.paused:
		if s.phase=="hold" and s.stop in ["Смена окончена","Груз на пределе","Привал окончен","Ночлег окончен","Конец разведки","После боя"]:
			note("Сначала дайте приказ. C продолжит прерванное, V — привал, Z — сон, R — домой.")
			return
		s.paused=false
	else:
		x.m.manual+=1
		x.halt("Приказ капитана")
	chime.cue("go" if not s.paused else "pause")

func valid_enemy(id):
	if not x.s.seen_now.has(id) or not x.s.reports.has(id):return false
	var r=x.s.reports[id]
	return r.certainty>=2 and x.s.t-r.at<=6 and x.find_pack(id).hp>0

func choose_target(who):
	if valid_enemy(aim):return aim
	var enemy=-1
	var d=INF
	for id in x.s.seen_now:
		if not valid_enemy(id):continue
		var p=x.s.reports[id].p
		var r=x.people[who].p.distance_to(p)
		if r<d and x.land.clear(x.people[who].p,p):
			enemy=id
			d=r
	return enemy

func act(cmd):
	var s=x.s
	var ok=false
	if cmd=="":return
	if page=="" and not s.paused and s.credit>0 and not cmd in ["focus","wide","help","book","seed","mute","save"]:
		x.settle()
		if s.paused:return
	if page!="":
		match cmd:
			"to0","to1","to2":typed=cmd[-1]
			"change":
				if page!="destination" or typed.to_int()==s.site:return
				x.order("site",-1,Vector2.ZERO,typed.to_int())
				page=""
				chart.focus(Vector2.ZERO,0)
				if s.paused:s.stop="Новый маршрут"
			"new":
				if not typed.is_valid_int() or typed.to_int()<1:
					typed="3417"
					return
				x=X.new(typed.to_int(),s.site,s.plan,{"route":s.route,"call":s.call,"policy":s.policy,"rotate":s.rotate,"sensitive":s.sensitive},x.land)
				select(-1)
				aim=-1
				previous_hits=0
				clock_fraction=0.
				page=""
				chart.focus(Vector2.ZERO,0)
				chime.cue("go")
				notice_end=0
			"nextseed":
				typed=str(clampi(typed.to_int()+113,1,99999999))
				initial_type=true
			"resetseed":
				typed="3417"
				initial_type=true
			"book","truth","seed":
				if cmd!="truth" or s.phase=="end":open_page(cmd)
			"close","help":page=""
			"newer":page_n=maxi(0,page_n-1)
			"older":page_n+=1
		return
	if cmd.begins_with("select"):select(int(cmd[-1]));return
	if cmd.begins_with("rate"):
		rate=int(cmd[-1])
		chime.cue("plan")
		return
	if cmd.begins_with("plan"):
		x.order("plan",-1,Vector2.ZERO,int(cmd[-1]))
		cancel_place()
		return
	match cmd:
		"play":play();return
		"all":select(-1);return
		"help","book","seed":open_page(cmd);return
		"truth":
			if s.phase=="end":open_page(cmd)
			else:note("Разбор причин откроется после завершения похода.")
			return
		"save":
			note("Поход сохранён. F9 вернёт к этому моменту." if x.save_to(game_name) else "Не удалось записать сохранение.")
			return
		"load":
			if x.load_from(game_name):
				if not x.s.paused:
					x.settle()
					if not x.s.paused:x.halt("Загружено")
				select(-1)
				aim=-1
				chart.focus(Vector2.ZERO,0)
				clock_fraction=0.
				previous_hits=x.m.harm
				note("Сохранение открыто. Время остановлено.")
			else:note("Нет подходящего сохранения.")
			return
		"focus":focus_group();return
		"signal":
			var r=s.reports.get(s.alert_id,{})
			if not r.is_empty():chart.focus(r.p.lerp(x.watch.centre(x),.5),1 if r.p.distance_to(x.watch.centre(x))>78 else 2)
			return
		"wide":chart.focus(Vector2.ZERO,0);return
		"mute":chime.toggle();return
		"site":
			if s.phase=="end":return
			if s.phase=="ready":x.order("site",-1,Vector2.ZERO,(s.site+1)%3)
			else:
				open_page("destination")
				typed=str((s.site+1)%3)
			return
		"post","scout":
			if sel<0 or not x.alive(x.people[sel]):note("Сначала выберите человека клавишей 1–6.");return
			if s.phase in ["fight","hide"]:note("Поставьте пост после отбоя или после остановки.");return
			if not s.paused:x.halt("Выбор сектора")
			chart.placing=cmd
			chart.origin=Vector2.ZERO
			note("Щёлкните место и направление. ПКМ отменит установку.")
			return
		"work":
			if s.phase=="ready":play();return
			ok=x.order("work")
		"recall","aid","call","stop":
			if s.phase=="ready" and cmd in ["aid","stop"]:return
			ok=x.order(cmd,sel)
		"pin","magic":
			var id=choose_target(1 if cmd=="pin" else 2)
			if id>=0:ok=x.order(cmd,-1,Vector2.ZERO,id)
			if not ok:
				note("Нужна видимая цель до 36 м, свободное умение и 32 выносливости.")
				return
		"resume":
			if s.saved.is_empty():
				note("Нет прерванного дела. G начнёт смену, R поведёт домой.")
				return
			ok=x.order(cmd)
		_:
			if s.phase=="ready" and not cmd in ["precheck","route","light","sensitive","policy","shift","swap"]:return
			ok=x.order(cmd)
	if not ok:
		note("Сейчас приказ недоступен.")
		return
	cancel_place()
	chime.cue({"shield":"shield","pin":"arrow","magic":"bolt","light":"light","aid":"aid","fight":"alarm"}.get(cmd,"plan"))
	if cmd in ["fight","back","work","rest","night","hide","resume","stop"] and x.s.paused:
		x.s.stop="Приказ принят"
		notice_end=0
		note("Пробел   Пустить время. Поручение — "+X.PHASE[x.s.phase].to_lower()+".")
	if cmd=="fight":focus_group(2)
	if cmd in ["back","resume","work"] and chart.scale_id>1:chart.focus(Vector2.ZERO,0)

func click_chart(code,append):
	var at=mouse-MAP.position
	var p=chart.world(at)
	var s=x.s
	if code in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		chart.zoom_at(at,1 if code==MOUSE_BUTTON_WHEEL_UP else -1)
		return
	if code==MOUSE_BUTTON_MIDDLE:dragging=true;return
	if chart.placing!="":
		if code==MOUSE_BUTTON_RIGHT:
			cancel_place()
			notice_end=0
			return
		if not x.land.open(p) and chart.origin==Vector2.ZERO:
			note("Здесь камень. Выберите открытый участок.")
		elif chart.origin==Vector2.ZERO:chart.origin=p
		elif x.order(chart.placing,sel,chart.origin,p-chart.origin):
			note("Сектор принят. "+x.people[sel].name+" получит его при работе или на стоянке.")
			cancel_place()
		else:note("Укажите другую точку для направления взгляда.")
		return
	var candidate=-2
	for i in range(chart.picks.size()-1,-1,-1):
		var chip=chart.picks[i]
		if at.distance_to(chip[0])<17:
			candidate=chip[1]
			break
	if code==MOUSE_BUTTON_LEFT:
		if candidate>=10:
			aim=candidate-10
			note("Выбрана цель. ПКМ для атаки или W / E для умения.")
		elif candidate>=-1:select(candidate)
		elif s.phase=="ready":
			for region in chart.regions:
				if region[0].has_point(at):
					x.order("site",-1,Vector2.ZERO,region[1])
					return
		else:aim=-1
		return
	if s.phase in ["ready","end"]:return
	if not s.paused and s.credit>0:
		x.settle()
		if s.paused:return
	if candidate>=10 and valid_enemy(candidate-10):
		aim=candidate-10
		if not x.order("attack",sel,Vector2.ZERO,aim):note("Цель больше не видна.")
	elif not x.order("move",sel,p,0,append):
		note("Путь сюда закрыт камнем.")
	else:
		chime.cue("plan")
		note("Точка добавлена к пути." if append else "Путь принят. X остановит выбранных.")

func _input(e):
	if e is InputEventMouse:
		var previous=mouse
		mouse=e.position
		if e is InputEventMouseMotion:
			if dragging and page=="":chart.translate_to(chart.offset+mouse-previous)
		elif e is InputEventMouseButton:
			if not e.pressed:
				if e.button_index==MOUSE_BUTTON_MIDDLE:dragging=false
				return
			if page in ["book","truth"] and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
				act("older" if e.button_index==MOUSE_BUTTON_WHEEL_DOWN else "newer")
			elif page=="" and MAP.has_point(mouse):click_chart(e.button_index,e.shift_pressed)
			elif e.button_index==MOUSE_BUTTON_LEFT:
				for area in zones:
					if area[0].has_point(mouse):
						act(area[1])
						break
	elif e is InputEventKey and e.pressed and not e.echo:
		var k=e.physical_keycode if e.physical_keycode else e.keycode
		if k==KEY_F11 and qa!="":
			capture()
			return
		if page!="":
			if k in [KEY_ESCAPE,KEY_F1] or (k==KEY_J and page in ["book","truth"]):act("close")
			elif page=="seed":
				if k in [KEY_ENTER,KEY_KP_ENTER]:act("new")
				elif k==KEY_BACKSPACE:
					typed=typed.left(-1)
					initial_type=false
				elif (k>=KEY_0 and k<=KEY_9) or (k>=KEY_KP_0 and k<=KEY_KP_9):
					if initial_type:typed=""
					initial_type=false
					if typed.length()<8:typed+=str(k-KEY_0 if k<=KEY_9 else k-KEY_KP_0)
			elif k==KEY_PAGEUP:act("newer")
			elif k==KEY_PAGEDOWN:act("older")
			elif k==KEY_N:act("seed")
			elif k==KEY_I:act("book" if page=="truth" else "truth")
			elif k in [KEY_ENTER,KEY_KP_ENTER] and page=="destination":act("change")
		elif k==KEY_ESCAPE:
			cancel_place()
			if not x.s.paused:play()
			else:select(-1)
		elif k>=KEY_1 and k<=KEY_6:select(k-KEY_1)
		elif k in [KEY_EQUAL,KEY_KP_ADD]:rate=mini(rate+1,SPEEDS.size()-1)
		elif k in [KEY_MINUS,KEY_KP_SUBTRACT]:rate=maxi(rate-1,0)
		else:
			var keys={KEY_0:"all",KEY_SPACE:"play",KEY_ENTER:"play",KEY_KP_ENTER:"play",KEY_F1:"help",
				KEY_M:"mute",KEY_N:"seed",KEY_F5:"save",KEY_F9:"load",KEY_TAB:"wide",KEY_F:"focus",
				KEY_P:"post",KEY_D:"scout",KEY_Y:"signal",KEY_J:"book",KEY_I:"truth",KEY_R:"back",KEY_T:"route",
				KEY_L:"light",KEY_H:"hide",KEY_B:"fight",KEY_C:"resume",KEY_G:"work",KEY_V:"rest",KEY_Z:"night",
				KEY_Q:"shield",KEY_W:"pin",KEY_E:"magic",KEY_A:"aid",KEY_U:"drop",KEY_X:"stop"}
			if keys.has(k):act(keys[k])
	else:return
	update_view()

func capture():
	await RenderingServer.frame_post_draw
	captures+=1
	var image=get_viewport().get_texture().get_image()
	image.save_png(qa+"/%02d.png"%captures)
	probe()

func probe():
	var s=x.s
	var marker=[s.t,s.phase,s.paused,s.stop,sel,s.plan,s.site,page,captures,rate,s.call,s.policy,chart.placing,chart.scale_id,x.m.commands,s.seed]
	var key=hash(marker)
	if key==probe_hash:return
	probe_hash=key
	var data={"t":s.t,"phase":s.phase,"paused":s.paused,"stop":s.stop,"sel":sel,"plan":s.plan,
		"site":s.site,"page":page,"frames":captures,"rate":rate,"posts":x.posts().size(),"place":chart.placing,
		"goods":s.goods,"seed":s.seed,"outcome":s.result,"report":s.feed.back(),"zoom":chart.scale_id,
		"orders":x.m.commands,"auto":x.m.auto,"hp":x.people.map(func(u):return u.hp),
		"jobs":x.people.map(func(u):return u.job),"queue":x.people.map(func(u):return u.path.size()),
		"call":s.call,"policy":s.policy,"route":s.route,"precheck":s.precheck,"rotate":s.rotate,
		"lamp":s.lamp,"sensitive":s.sensitive,"Mira":x.people[1].channel,
		"signal_m":roundi(s.reports[s.alert_id].p.distance_to(x.watch.centre(x))) if s.reports.has(s.alert_id) else -1,
		"total":x.m if s.phase=="end" else {}}
	var file=FileAccess.open(qa+"/window.json",FileAccess.WRITE)
	if file:file.store_string(JSON.stringify(data))
	if s.phase=="end":
		var proof=FileAccess.open(qa+"/case.json",FileAccess.WRITE)
		if proof:proof.store_string(JSON.stringify({"summary":data,"reports":s.feed,"truth":s.truth,"routes":x.wild.causes},"  "))
