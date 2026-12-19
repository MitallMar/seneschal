extends "res://world.gd"
## One field, one clock. Every click addresses a body or a point on Cavern14.
const X=preload("res://expedition.gd")
const Rig=preload("res://actors.gd")
const HUD=preload("res://hud.gd")
const SPEEDS=[1,4,24,600,3600]
var x
var hud=HUD.new()
var rigs
var chime=preload("res://sounds.gd").new()
var rate=3
var credit=.0
var sel=-1
var aim=-1
var preview=false
var placing=""
var origin=Vector2.ZERO
var mouse=Vector2(-1,-1)
var dragging=false
var shifted=false
var help=false
var log_open=false
var log_offset=0
var typing=false
var typed=""
var clear_seed=false
var destination=-1
var notice=""
var notice_end=0
var last_harm=0
var save_name="user://karault.dat"
var qa=""
var frames=0
var probe_hash=0
var carried_clock=.0
var last_refresh=-1
var wall_ms=0.
var frame_total=0
var worst_delta=.0
var probe_time=0.
var zone=0

func _ready():
	var args=OS.get_cmdline_user_args()
	var opt=args.find("--qa")
	if opt>=0 and opt+1<args.size() and DirAccess.dir_exists_absolute(args[opt+1]):qa=args[opt+1]
	if qa!="":save_name=qa.path_join("save.dat")
	setup(L.new())
	add_child(chime)
	var layer=CanvasLayer.new()
	add_child(layer)
	hud.game=self
	layer.add_child(hud)
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	start(3417,1,2)
	if qa!="":probe()

func start(seed_value,site,plan):
	x=X.new(seed_value,site,plan,{},land)
	bind()

func bind():
	if rigs:rigs.free()
	rigs=Rig.new()
	add_child(rigs)
	rigs.populate(x,decor)
	credit=0.
	sel=-1
	aim=-1
	cancel()
	help=false
	log_open=false
	last_harm=x.m.harm
	preview=false
	view.level()
	view.yaw=0.
	view.tilt=47.
	view.centre=x.point_of_interest()
	if x.s.phase=="ready":view.centre+=Vector2(0,1.35)
	view.zoom=24.
	view.aim(view.centre,24.,true)
	view.sync()
	notice_end=0
	last_refresh=-1
	sync_scene(.0,true)

func notify_line(msg):
	notice=msg
	notice_end=Time.get_ticks_msec()+3600

func hint():
	var s=x.s
	if typing:return "Введите новое зерно или нажмите Enter, чтобы повторить поход. Текущий поход будет оставлен."
	if placing!="":return "ЛКМ   Выберите место, затем направление.    ПКМ   Отменить.    Колесо   Масштаб."
	if s.phase=="ready":return "Enter   В путь и за работу    ·    K   Осмотреть жилу    ·    F1   Управление    ·    N   Другое зерно"
	if s.phase=="end":return "События записаны. N   Ещё один поход    ·    J   Донесения    ·    F9   Загрузить"
	if s.paused:
		if s.stop.begins_with("Предупреждение"):return "H   Укрыться     B   Дать бой     R   Отойти     Y   Увидеть сигнал     Затем пробел."
		if s.stop=="Нужна перевязка":return "A   Поможет ближайший или выбранный. Пробел продолжит время."
		if s.stop=="У жилы":return "Пробел продолжит смену. K покажет подходы, F приблизит людей, P назначит пост."
		if s.stop in ["Снова тихо","После боя","Конец разведки","Перевязка окончена"]:return "C   Вернуться к прежнему занятию     A   Перевязать     R   К выходу     Затем пробел."
		if s.stop in ["Смена окончена","Груз на пределе","Привал окончен","Ночлег окончен"]:return "V   Привал     Z   Ночлег     R   Домой     G   Ещё одна смена     Затем пробел."
		if s.stop=="Ближняя угроза":return "B   Собрать оборону     Q   Прикрыть     W   Стрела     E   Вспышка     Затем пробел."
	if s.phase=="fight":return "ЛКМ   Выбор     ПКМ   Удар или шаг     Q   Заслон     W   Стрела     E   Магия     A   Помощь"
	return "1–6   Выбрать     0   Все     ПКМ   Пройти     Shift   Очередь     F   К своим     Пробел   Пауза"

func tempo():
	var limit=SPEEDS[rate]
	var s=x.s
	if s.phase=="fight" or s.t-s.last_harm<8 or (s.phase!="hide" and s.t-s.get("last_pause",-500)<40):return mini(limit,4)
	if s.phase in ["out","recon","back","hold"] or s.phase=="work" and not s.arrived:return mini(limit,24)
	if s.phase=="hide" and s.left>140:return mini(limit,24)
	for u in x.people:
		if u.job=="aid" or not u.path.is_empty() and u.job=="go":return mini(limit,12)
	if x.travelling():return mini(limit,24)
	return limit

func _process(delta):
	if not x:return
	var s=x.s
	wall_ms+=delta
	frame_total+=1
	if frame_total>5:worst_delta=maxf(worst_delta,delta)
	var move=Vector2(int(Input.is_key_pressed(KEY_RIGHT))-int(Input.is_key_pressed(KEY_LEFT)),int(Input.is_key_pressed(KEY_DOWN))-int(Input.is_key_pressed(KEY_UP)))
	if move!=Vector2.ZERO:view.pan(move.normalized()*delta*570.)
	if not s.paused and s.phase!="end":
		var speed=tempo()
		credit+=minf(delta,.10)*speed
		var amount=int(credit)
		credit-=amount
		var start_us=Time.get_ticks_usec()
		var old=s.phase
		while amount>0 and not s.paused:
			var step=mini(amount,24 if s.policy!=0 else 96)
			x.run(step,true,speed>24)
			amount-=step
			if old!=s.phase or (speed>24 and x.travelling()) or Time.get_ticks_usec()-start_us>20600:break
		if old!=s.phase and view.follow:
			if s.phase=="fight":view.target_zoom=22.
			elif s.phase=="work":view.target_zoom=43. if x.posts().size()>=2 else 26.
		if s.paused:
			credit=.0
			notice_end=0
			if s.phase=="end":
				write_review()
				notify_line("Журнал причин записан. J — донесения, N — новый поход.")
				view.aim(x.point_of_interest(),22.,true)
				chime.cue("victory" if x.m.delivered>0 else "stop")
			elif s.stop.begins_with("Предупреждение") or s.stop in HUD.ALERTS:
				chime.cue("alarm")
				if view.follow:
					if s.stop.begins_with("Предупреждение"):signal_view()
					elif s.stop=="Нужна перевязка":
						for u in x.people:
							if u.hp<=0 and not u.lost:
								view.aim(u.p,22.)
								break
					else:view.aim(x.point_of_interest(),25.)
			else:chime.cue("pause")
		elif x.m.harm>last_harm:chime.cue("bite")
		last_harm=x.m.harm
		if aim>=0 and not x.known(x.find_pack(aim)):aim=-1
		carried_clock+=delta*minf(1.8,speed)
	sync_scene(delta)
	probe_time+=delta
	if qa!="" and probe_time>.075:
		probe_time=.0
		probe()

func sync_scene(dt,instant=false):
	rigs.sync(x,dt,tempo(),instant)
	var p=x.point_of_interest()
	if view.follow:
		if sel>=0:p=x.people[sel].p
		elif x.s.phase in ["out","back","recon","ready"]:
			var v=rigs.at(x.people[1] if x.s.phase=="recon" else x.people[0])
			p=Vector2(v.x,v.z)
			if x.s.phase=="ready":p+=Vector2(0,1.35)
		view.watch=p
	view.advance(dt)
	if last_refresh!=x.s.t or instant:
		rock.update_eyes(x.people,x.s.lamp,x.s.t)
		last_refresh=x.s.t
	decor.glimmer(x.watch.centre(x),x.s.lamp,carried_clock)
	hud.queue_redraw()

func signal_view():
	var r=x.recent_signal()
	if r.is_empty():
		notify_line("Свежих сигналов нет.")
		return
	preview=false
	var c=x.watch.centre(x)
	view.aim(c.lerp(r.p,.5),clampf(r.p.distance_to(c)*.89+15,24.,89.))

func focus(z=24.):
	preview=false
	view.aim(x.people[sel].p if sel>=0 else x.point_of_interest(),z,true)

func pause(reason):
	if x.s.paused:return
	if x.s.credit>0:x.settle()
	if not x.s.paused:
		x.m.manual+=1
		x.halt(reason)
	credit=.0

func play():
	notice_end=0
	var s=x.s
	if s.phase=="end":return
	if placing!="":notify_line("Завершите выбор места или нажмите Esc.");return
	if s.phase=="ready":
		x.order("go")
		s.paused=false
		focus(25.)
	elif s.paused:
		if s.phase=="hold" and s.stop in ["Смена окончена","Груз на пределе","Привал окончен","Ночлег окончен","Конец разведки","После боя","Перевязка окончена"] and not x.people.any(func(u):return u.aid>=0):
			notify_line("Сначала дайте приказ. C продолжит прерванное, V — привал, Z — сон, R — домой.")
			return
		s.paused=false
	else:pause("Приказ капитана")
	chime.cue("pause" if s.paused else "go")

func cancel():
	placing=""
	origin=Vector2.ZERO
	typing=false
	destination=-1
	notice_end=0

func select(id):
	cancel()
	sel=id if id>=0 and id<6 else -1
	chime.cue("focus")
	if not preview:focus(view.target_zoom)

func target(who):
	if aim>=0 and x.known(x.find_pack(aim)):return aim
	var nearest=-1
	var d=INF
	var p=x.people[who].p
	for g in x.wild.packs:
		if not x.known(g):continue
		if g.kind!=3 and g.p.distance_to(p)<d and land.clear(p,g.p):
			d=g.p.distance_to(p)
			nearest=g.id
	return nearest

func perform(cmd):
	if cmd=="":return
	var s=x.s
	if cmd.begins_with("select"):select(int(cmd[-1]));return
	if cmd.begins_with("speed"):
		rate=int(cmd[-1])
		chime.cue("plan")
		return
	match cmd:
		"play":play();return
		"help":help=not help;return
		"log":log_open=not log_open;log_offset=0;return
		"mute":chime.toggle();return
		"save":
			if not s.paused and s.credit>0:x.settle()
			notify_line("Поход сохранён. F9 вернёт к этому моменту." if x.save_to(save_name) else "Не удалось записать сохранение.")
			return
		"load":
			if x.load_from(save_name):
				if not x.s.paused:x.halt("Поход загружен")
				bind()
				notify_line("Сохранение открыто. Время остановлено.")
			else:notify_line("Подходящего сохранения пока нет.")
			return
		"focus":focus();return
		"north":view.level();return
		"incline":view.incline();return
		"signal":signal_view();return
		"preview":
			if preview:focus()
			else:
				preview=true
				view.aim(x.mine(),60.)
			return
		"new":
			cancel()
			pause("Новое зерно")
			typing=true
			clear_seed=true
			typed=str(s.seed)
			return
		"escape":
			cancel()
			if help or log_open:
				help=false
				log_open=false
			elif not s.paused:pause("Приказ капитана")
			elif preview:focus()
			return
	if s.phase=="end":return
	if not s.paused and s.credit>0:
		x.settle()
		if s.paused:return
	if cmd.begins_with("plan"):
		cancel()
		x.order("plan",-1,Vector2.ZERO,int(cmd[-1]))
		chime.cue("plan")
		return
	var ok=false
	match cmd:
		"site":
			if s.phase=="ready":
				x.order("site",-1,Vector2.ZERO,(s.site+1)%3)
				if preview:view.aim(x.mine(),60.)
			else:
				pause("Выбор жилы")
				destination=((s.site if destination<0 else destination)+1)%3
				if destination==s.site:destination=-1
			return
		"relocate":
			if destination<0:return
			ok=x.order("site",-1,Vector2.ZERO,destination)
			destination=-1
			focus()
		"post","scout":
			if sel<0 or not x.alive(x.people[sel]):
				notify_line("Сначала выберите искателя клавишей 1–6.")
				return
			if s.phase in ["fight","hide"]:
				notify_line("Дождитесь отбоя или остановите отряд клавишей X.")
				return
			pause("Позиция поста")
			placing=cmd
			origin=Vector2.ZERO
			if s.phase in ["ready","out","recon"]:
				preview=true
				view.aim(x.mine(),60.)
			return
		"stop","aid","call","recall":
			if s.phase=="ready" and cmd in ["stop","aid"]:return
			ok=x.order(cmd,sel)
		"pin","magic":
			var id=target(1 if cmd=="pin" else 2)
			if id>=0:ok=x.order(cmd,-1,Vector2.ZERO,id)
			if not ok:
				notify_line("Нужна видимая цель до 36 м без стены на пути и 32 выносливости.")
				return
		"work":
			if s.phase=="ready":play();return
			ok=x.order(cmd)
		"resume":
			if s.saved.is_empty():
				notify_line("Нет прерванного поручения. G — начать смену, R — домой.")
				return
			ok=x.order(cmd)
		_:
			if s.phase=="ready" and not cmd in ["precheck","route","light","sensitive","policy","shift","swap"]:return
			ok=x.order(cmd)
	if not ok:
		notify_line("Сейчас приказ недоступен.")
		return
	cancel()
	chime.cue({"shield":"shield","pin":"arrow","magic":"bolt","light":"light","aid":"aid","fight":"alarm"}.get(cmd,"plan"))
	if cmd in ["fight","back","work","rest","night","hide","resume","stop","relocate","magic","pin","aid"]:
		if s.paused:
			s.stop="Приказ принят"
			notify_line("Пробел   Пустить время. Поручение — "+X.PHASE[s.phase].to_lower()+".")
		if cmd not in ["stop","aid","magic","pin"]:
			sel=-1
			focus(23. if cmd=="fight" else 29. if cmd=="hide" else 25.)
		elif cmd=="aid":
			for person in x.people:
				if person.aid>=0:
					view.aim(x.people[person.aid].p,20.)
					break
	sync_scene(.0,true)

func pick(enemy):
	var distance=clampf(510./view.zoom,15.,37.)
	var id=-1
	var group=x.wild.packs if enemy else x.people
	for u in group:
		if enemy and not x.known(u) or not enemy and u.lost:continue
		var point=view.unproject_position(rigs.at(u)+Vector3.UP*(.83 if u.hp>0 else .22))
		var d=point.distance_to(mouse)
		if d<distance:
			distance=d
			id=u.id
	return id

func terrain_press(right,append):
	if typing or x.s.phase=="end":return
	var p=view.ground(mouse)
	if placing!="":
		if right:
			cancel()
			return
		if origin==Vector2.ZERO:
			if not land.open(p):
				notify_line("Камень или обрыв. Выберите сухой пол.")
				return
			origin=p
			notice_end=0
			return
		if x.order(placing,sel,origin,p-origin):
			cancel()
			notify_line("Рубеж для "+x.people[sel].name+" назначен. Измените сигнал или выберите следующего.")
			chime.cue("plan")
		else:notify_line("Укажите другую точку для направления взгляда.")
		return
	var foe=pick(true)
	var friend=pick(false)
	if not right:
		if foe>=0:
			aim=foe
			notify_line("Цель выбрана. ПКМ — атака, W и E — способности.")
		elif friend>=0:select(friend)
		else:
			aim=-1
			for i in 3:
				if p.distance_to(L.SITES[i])<2.8:
					if x.s.phase=="ready":x.order("site",-1,Vector2.ZERO,i)
					elif i==x.s.site:perform("work")
					return
		return
	if x.s.phase=="ready":
		notify_line("Enter отправит артель в путь. Сначала можно назначить посты.")
		return
	if not x.s.paused and x.s.credit>0:
		x.settle()
		if x.s.paused:return
	if foe>=0:
		aim=foe
		if not x.order("attack",sel,Vector2.ZERO,aim):notify_line("Нет видимой цели.")
		else:
			x.s.stop="Цель указана"
			chime.cue("plan")
		return
	if not land.open(p):
		notify_line("Камень или провал закрывает проход.")
		return
	if x.order("move",sel,p,0,append):
		preview=false
		x.s.stop="Путь назначен"
		notify_line("Точка добавлена к пути." if append else "Путь принят. X остановит выбранных.")
		chime.cue("plan")

func _input(e):
	if x==null:return
	if e is InputEventMouse:
		var old=mouse
		mouse=e.position
		if e is InputEventMouseMotion:
			if dragging:view.pan(old-mouse)
		elif e is InputEventMouseButton:
			if not e.pressed:
				if e.button_index==MOUSE_BUTTON_MIDDLE:dragging=false
				return
			var action=hud.action(mouse)
			match e.button_index:
				MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN:
					var direction=1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else -1
					if action=="log" and log_open:
						log_offset=clampi(log_offset+direction,0,maxi(0,x.s.feed.size()-10))
					else:
						var zoom=clampf(view.target_zoom*(.8 if direction==1 else 1.25),10.,89.)
						if not view.follow:
							var ground=view.ground(mouse)
							view.watch=ground.lerp(view.watch,zoom/view.target_zoom)
						view.target_zoom=zoom
				MOUSE_BUTTON_MIDDLE:dragging=true
				MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT:
					if e.button_index==MOUSE_BUTTON_RIGHT and placing!="":cancel()
					elif action=="field":terrain_press(e.button_index==MOUSE_BUTTON_RIGHT,e.shift_pressed or shifted)
					elif e.button_index==MOUSE_BUTTON_LEFT:perform(action)
	elif e is InputEventKey:
		var k=e.physical_keycode if e.physical_keycode else e.keycode
		if k==KEY_SHIFT:shifted=e.pressed
		if not e.pressed or e.echo or e.ctrl_pressed or e.alt_pressed:return
		if k==KEY_F11 and qa!="":capture();return
		if not typing and k in [KEY_BRACKETLEFT,KEY_BRACKETRIGHT]:
			view.target_zoom=clampf(view.target_zoom*(.8 if k==KEY_BRACKETRIGHT else 1.25),10.,89.)
			return
		if not typing and k in [KEY_COMMA,KEY_PERIOD]:
			view.orbit(-1 if k==KEY_COMMA else 1)
			return
		if typing:
			if k in [KEY_ENTER,KEY_KP_ENTER]:
				if typed.is_valid_int() and typed.to_int()>0:start(typed.to_int(),x.s.site,x.s.plan)
				else:notify_line("Наберите число от 1 до 99999999.")
			elif k==KEY_ESCAPE:cancel()
			elif k==KEY_BACKSPACE:
				typed=typed.left(-1)
				clear_seed=false
			elif k>=KEY_0 and k<=KEY_9 or k>=KEY_KP_0 and k<=KEY_KP_9:
				if clear_seed:typed=""
				clear_seed=false
				if typed.length()<8:typed+=str(k-KEY_0 if k<=KEY_9 else k-KEY_KP_0)
		elif k in [KEY_ENTER,KEY_KP_ENTER] and destination>=0:perform("relocate")
		elif k>=KEY_1 and k<=KEY_6:select(k-KEY_1)
		elif k in [KEY_EQUAL,KEY_KP_ADD]:rate=mini(rate+1,SPEEDS.size()-1)
		elif k in [KEY_MINUS,KEY_KP_SUBTRACT]:rate=maxi(rate-1,0)
		else:
			var keys={KEY_0:"select6",KEY_SPACE:"play",KEY_ENTER:"play",KEY_KP_ENTER:"play",KEY_F1:"help",
				KEY_M:"mute",KEY_N:"new",KEY_F5:"save",KEY_F9:"load",KEY_F:"focus",KEY_K:"preview",KEY_Y:"signal",
				KEY_HOME:"north",KEY_TAB:"incline",KEY_P:"post",KEY_D:"scout",KEY_J:"log",KEY_R:"back",KEY_T:"route",KEY_ESCAPE:"escape",
				KEY_L:"light",KEY_H:"hide",KEY_B:"fight",KEY_C:"resume",KEY_G:"work",KEY_V:"rest",KEY_Z:"night",
				KEY_Q:"shield",KEY_W:"pin",KEY_E:"magic",KEY_A:"aid",KEY_U:"drop",KEY_X:"stop"}
			if keys.has(k):perform(keys[k])
	else:return
	hud.queue_redraw()

func _notification(what):
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT:
		shifted=false
		dragging=false

func write_review():
	var s=x.s
	if s.phase!="end":return
	var data={"seed":s.seed,"site":L.NAMES[s.site],"result":s.result,"seconds":s.t,"metrics":x.m,
		"reports":s.feed,"decisions":s.truth,"roads":x.wild.causes,"party":x.people.map(func(u):return [u.name,u.hp,u.p])}
	var path=qa.path_join("case.json") if qa!="" else "user://last-trip.json"
	var f=FileAccess.open(path,FileAccess.WRITE)
	if f:f.store_string(JSON.stringify(data,"  "))
	var journal=FileAccess.open(qa.path_join("reasons.txt") if qa!="" else "user://last-trip.txt",FileAccess.WRITE)
	if journal:
		journal.store_line("Караул у Развилки   ·   "+s.result+"   ·   зерно "+str(s.seed))
		journal.store_line("%s   ·   доставлено %d г   ·   ранены %d   ·   потери %d"%[L.NAMES[s.site],x.m.delivered,x.m.wounds,x.m.lost])
		journal.store_line("\nДонесения артели")
		for row in s.feed:journal.store_line(X.stamp(row[0])+"   "+row[2])
		journal.store_line("\nРазбор. Номер указывает на отдельное существо. Координаты в метрах на восток и юг.")
		var all=s.truth.duplicate()
		for event in x.wild.causes:all.append([event[0],event[1],event[2]+"   "+str(event[3].snapped(Vector2.ONE))+" → "+str(event[4].snapped(Vector2.ONE))])
		all.sort_custom(func(a,b):return a[0]<b[0])
		for row in all:journal.store_line(X.stamp(row[0])+"   №%d   %s"%[row[1],row[2]])

func capture():
	await RenderingServer.frame_post_draw
	frames+=1
	get_viewport().get_texture().get_image().save_png(qa.path_join("%02d.png"%frames))
	probe()

func pair(p):return [snappedf(p.x,.01),snappedf(p.y,.01)]

func probe():
	# Read-only witness for the window check. No command file or state injection.
	var s=x.s
	var marker=[s.t,s.phase,s.paused,s.stop,sel,s.plan,s.site,frames,rate,placing,x.m.commands,s.seed,
		view.centre.snapped(Vector2(.05,.05)),roundi(view.zoom*10.),preview,typing,help,log_open,roundi(view.tilt),roundi(view.yaw*100)]
	var code=hash(marker)
	if code==probe_hash:return
	probe_hash=code
	var r=x.recent_signal()
	var data={"t":s.t,"phase":s.phase,"paused":s.paused,"stop":s.stop,"sel":sel,"plan":s.plan,
		"site":s.site,"frames":frames,"rate":rate,"posts":x.posts().size(),"place":placing,
		"goods":s.goods,"seed":s.seed,"outcome":s.result,"report":s.feed.back(),"zoom":view.zoom,
		"orders":x.m.commands,"auto":x.m.auto,"hp":x.people.map(func(u):return u.hp),
		"jobs":x.people.map(func(u):return u.job),"queue":x.people.map(func(u):return u.path.size()),
		"call":s.call,"policy":s.policy,"aiding":x.people.map(func(u):return u.aid),"arrows":x.m.arrows,"spells":x.m.spells,"skills":x.people.map(func(u):return u.skill),"casts":x.people.map(func(u):return u.action.get("due",0)),"bandages":s.kits,"dropped":x.m.dropped,"route":s.route,"precheck":s.precheck,"rotate":s.rotate,
		"lamp":s.lamp,"sensitive":s.sensitive,"Mira":x.people[1].channel,"typing":typing,
		"help":help,"log":log_open,"preview":preview,"camera":pair(view.centre),"target":pair(view.watch),"tilt":roundi(view.tilt),"azimuth":roundi(rad_to_deg(view.yaw)),
		"positions":x.people.map(func(u):return pair(u.p)),"carriers":x.people.map(func(u):return u.carrier),"wounds":x.m.wounds,"dressed":x.m.dressing,
		"casts_from":x.people.map(func(u):return pair(view.screen(u.p,.8))),
		"known":x.wild.packs.filter(x.known).map(func(g):return [g.id,pair(view.screen(g.p,.79))]),
		"post_pixels":L.POSTS[s.site].map(func(p):return pair(view.screen(p))),
		"signal_m":roundi(r.p.distance_to(x.watch.centre(x))) if not r.is_empty() else -1,
		"fps":snappedf(frame_total/maxf(.01,wall_ms),.1),"peak_ms":roundi(worst_delta*1000),
		"total":x.m if s.phase=="end" else {}}
	var file=FileAccess.open(qa.path_join("window.json"),FileAccess.WRITE)
	if file:file.store_string(JSON.stringify(data))
