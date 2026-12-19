extends "res://marks.gd"
## Permanent controls over the one 3D scene. No modal pages.
const PLANS=["6 кирок","5 + пост","4 + 2 поста","3 + дозор"]
const HINTS=["Все работают. Видят и слышат только вблизи.","Лея держит первый подход. Пятеро работают.","Лея и Ульф смотрят в разные стороны. Четверо работают.","Два поста и Мира впереди. Трое работают."]
const SITES=["У входа. Мимо иногда ходят звери.","Ходы огибают провал с обеих сторон.","Восток. Здесь замечены кладка и следы засады."]

func area(r,cmd,info):
	zones.append([r,cmd])
	if r.has_point(mouse) and not info.is_empty():hover=info

func button(r,text,cmd,col=TEXT,lit=false,detail="",n=17):
	var hot=r.has_point(mouse) and cmd!=""
	var ink=col if cmd!="" else Color("829194")
	var face=Color(col,.18) if lit else ELEV
	if hot:face=face.lightened(.11)
	rect(r,face,Color(col,.67) if hot or lit else LINE)
	if lit:rect(Rect2(r.position,Vector2(3,r.size.y)),col)
	while n>12 and bold.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x>r.size.x-9:n-=1
	mid(r.get_center()+Vector2(0,n*.34),text,n,ink)
	area(r,cmd,detail)

func fit(p,text,col,width,n=16,f=body):
	while n>12 and f.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x>width:n-=1
	label(p,text,n,col,f,width)

func linebar(p,width,v,col):
	rect(Rect2(p,Vector2(width,4)),BG)
	if v>0:rect(Rect2(p,Vector2(width*clampf(v,0,1),4)),col)

func badge(p):
	var a=PackedVector2Array([p+Vector2(-19,-18),p+Vector2(0,-23),p+Vector2(19,-18),p+Vector2(17,7),p+Vector2(0,23),p+Vector2(-17,7),p+Vector2(-19,-18)])
	draw_colored_polygon(a,Color("28443e"))
	draw_polyline(a,BRASS,1.8,true)
	jewel(p,14,BRASS)
	jewel(p,8,BG)
	dot(p,3,MINT)

func header():
	var s=x.s
	rect(Rect2(0,0,1600,73),DARK)
	line(Vector2(0,73),Vector2(1600,73),Color(BRASS,.55),1.2)
	badge(Vector2(36,36))
	label(Vector2(71,32),"Караул",25,TEXT,serif)
	label(Vector2(72,54),"ДОЛЯ ИСКАТЕЛЯ   /   02Б",14,BRASS,bold)
	line(Vector2(264,14),Vector2(264,60))
	label(Vector2(283,32),x.stamp(x.now()),23,TEXT,bold)
	label(Vector2(284,56),x.PHASE[s.phase],18,MINT if not s.paused else BRASS,bold)
	label(Vector2(453,31),"%.1f / %d кг"%[s.goods*.001,int(x.capacity()/1000)],18,BRASS,bold)
	var lane="%d перевязки"%s.kits
	if s.phase in ["work","rest","night"]:lane="ещё %d ч %02d м"%[int(s.left/3600),int(s.left/60)%60]
	elif s.phase=="ready":lane="смена 8 ч"
	elif s.phase=="end":lane="доставлено" if x.m.delivered>0 else "не доставлено"
	else:lane="повязки  %d"%s.kits
	label(Vector2(454,55),lane,16,PALE)
	var title="В путь" if s.phase=="ready" else ("Заново" if s.phase=="end" else ("Пуск" if s.paused else "Пауза"))
	button(Rect2(595,13,132,46),title,"new" if s.phase=="end" else "play",MINT if s.paused else BRASS,true,"Enter · выйти. Пробел · остановить или продолжить время.",21)
	for j in game.SPEEDS.size():
		var v=game.SPEEDS[j]
		button(Rect2(739+75*j,18,70,37),"×"+str(v),"speed"+str(j),BRASS if game.rate==j else PALE,game.rate==j,"Темп спокойного времени. Переход до ×24, бой до ×4. Пробел для паузы.",16)
	var rows=[["F5","save","Сохранить текущий поход."],["F9","load","Открыть последнее сохранение на паузе."],["J  Записи","log","Последние донесения. Колесо над записями листает журнал."],["F1","help","Краткое управление на месте."],["M  Звук" if not game.chime.quiet else "M  Тихо","mute","Звук текущего запуска."]]
	var left=1127
	for row in rows:
		var w=65 if row[0].length()==2 else 109
		button(Rect2(left,18,w,37),row[0],row[1],PALE,(row[1]=="help" and game.help) or (row[1]=="log" and game.log_open),row[2],16)
		left+=w+7

func roster():
	var s=x.s
	rect(Rect2(14,91,197,476),FILM,LINE)
	button(Rect2(24,102,177,35),"0     Вся артель","select6",MINT,game.sel<0,"1–6 · отдельный искатель. 0 · вся артель.")
	var posts=x.posts()
	for i in 6:
		var u=x.people[i]
		var y=146+i*69
		var r=Rect2(23,y,179,64)
		var col=TEAM[i] if x.alive(u) else RED
		var selected=i==game.sel
		rect(r,Color(col,.16) if selected else (ELEV.lightened(.06) if r.has_point(mouse) else Color("142930db")),col if selected else LINE)
		var job=JOB.get(u.job,"")
		if s.phase=="ready":job=("Дозор" if posts[i].scout else "Пост") if posts.has(i) else "Кирка"
		elif u.hp==0 and not u.lost:job="Несут" if u.carrier>=0 else "+%d с"%maxi(0,u.bleed-s.t)
		elif not u.action.is_empty():job=("Магия" if u.action.spell else "Стрела")+" %d"%maxi(0,u.action.due-s.t)
		elif not u.path.is_empty() and u.job in ["post","scout","rest","sleep","work"]:job="Отход" if u.fallback>0 else "Идёт"
		ring(Vector2(40,y+18),10,col)
		mid(Vector2(40,y+23),str(i+1),14,col)
		label(Vector2(57,y+24),u.name,18,TEXT,bold)
		label(Vector2(113,y+23),job,15,RED if u.wound else col,bold,80,HORIZONTAL_ALIGNMENT_RIGHT)
		var linked=x.watch.linked(x,u,x.watch.centre(x),u.channel if u.channel>=0 else s.call)
		if u.xp:jewel(Vector2(39,y+38),5,BRASS)
		if not linked and x.alive(u):label(Vector2(49,y+43),"Нет связи",14,RED,bold)
		else:label(Vector2(49,y+43),x.ROLES[i],14,PALE)
		label(Vector2(119,y+43),"%d/%d"%[u.hp,u.max],14,TEXT,body,73,HORIZONTAL_ALIGNMENT_RIGHT)
		linebar(Vector2(32,y+48),160,float(u.hp)/u.max,MINT if not u.wound else RED)
		linebar(Vector2(32,y+56),77,u.power/100.,SKY)
		linebar(Vector2(115,y+56),77,u.tired/100000.,BRASS)
		area(r,"select%d"%i,"%s · %s · выносливость %d · усталость %d%% · %s."%[u.name,"ветеран" if u.xp else "новичок",u.power,int(u.tired/1000),job.to_lower()])

func orders():
	var s=x.s
	var left=1341
	var id=game.sel
	var ready=s.phase=="ready"
	var ended=s.phase=="end"
	rect(Rect2(1329,91,257,584),FILM,LINE)
	label(Vector2(left,119),"ПОХОД",15,BRASS,bold)
	var seed_text="N   "+(game.typed+"_" if game.typing else str(s.seed))
	button(Rect2(1454,99,120,28),seed_text,"new",BRASS,game.typing,"N · новый поход. Наберите зерно и нажмите Enter. Esc отменит.",15)
	var target=game.destination if game.destination>=0 else s.site
	button(Rect2(left,136,233,38),L.NAMES[target]+"   ›","site" if not ended else "",BRASS,true,SITES[target]+" Щелчок меняет цель.",19)
	button(Rect2(left,181,113,34),x.PATHS[s.route]+"  T","route",SKY,false,"Два хода между залами. Маршрут действует со следующего перехода.")
	var move=game.destination>=0
	button(Rect2(left+120,181,113,34),"Идти" if move else "К жиле  K","relocate" if move else "preview",MINT,game.preview,"Камера к жиле или назад к отряду. При смене цели подтвердите переход.")
	label(Vector2(left,242),"РАССТАНОВКА",15,PALE,bold)
	line(Vector2(1480,237),Vector2(1574,237))
	for j in 4:
		var r=Rect2(left+j%2*120,253+int(j/2)*40,113,34)
		button(r,PLANS[j],"plan%d"%j if not ended else "",MINT,s.plan==j and s.custom.is_empty(),HINTS[j],16)
	var own=id>=0 and x.alive(x.people[id])
	var title="КАРАУЛ" if id<0 else "ПОСТ  ·  "+x.NAMES[id].to_upper()
	label(Vector2(left,354),title,15,PALE,bold)
	line(Vector2(1491,349),Vector2(1574,349))
	var cells=[["Пост  P","post","1–6, затем P. Щёлкните место и направление взгляда."],["Дозор  D","scout","1–6, затем D. Обходить рубеж и докладывать."],["Снять","recall","Снять выбранного и вернуть к работе."],["Сменить","shift","Другие займут те же посты."]]
	for j in 4:
		var r=Rect2(left+j%2*120,365+int(j/2)*39,113,33)
		var row=cells[j]
		var ok=(own if j<2 else x.posts().has(id) if j==2 else not x.posts().is_empty())
		button(r,row[0],row[1] if ok and not ended else "",SKY,game.placing==row[1],row[2])
	var who=x.people[id] if own else null
	var channel=x.CALLS[s.call] if id<0 else ("общий" if not who or who.channel<0 else x.CALLS[who.channel])
	button(Rect2(left,444,233,33),("Артель" if id<0 else x.NAMES[id])+"  ·  "+channel,"call",TEXT,false,"Свисток до 91 м. Голос до 38 м. Флажок до 65 м при прямой видимости.",16)
	button(Rect2(left,484,233,33),"Смена каждые 2 ч   "+("да" if s.rotate else "нет"),"swap",MINT,s.rotate,"Автоматическая смена часовых на привале, на работе и во сне.",16)
	button(Rect2(left,524,233,33),("Тревога   ·   "+x.POLICIES[s.policy].to_lower()),"policy",BRASS,s.policy!=0,"Выбрать реакцию. Затаиться при дальней угрозе или дать бой. По приказу ждут решения.",16)
	button(Rect2(left,564,233,33),"Шорох   ·   "+("тревога" if s.sensitive else "запись"),"sensitive",PALE,s.sensitive,"Неясный звук может оказаться следом скребка. Переключить автопаузу.",16)
	button(Rect2(left,604,113,33),"Свет  L","light",BRASS,s.lamp,"Свет помогает заметить опасность и добывать быстрее, но виден издалека.")
	button(Rect2(left+120,604,113,33),"Разведка","precheck" if ready else "",SKY,s.precheck,"Мира идёт вперёд до выхода артели, осматривает путь и возвращается.",16)
	label(Vector2(left,660),"Перевязки   %d     ·     Ранены   %d"%[s.kits,x.m.wounds],15,PALE,bold)

func heading():
	var s=x.s
	var alarm=s.stop.begins_with("Предупреждение") or s.stop in ALERTS
	var title="ПАУЗА    "+s.stop if s.paused else "%s    ×%d"%[x.PHASE[s.phase],game.tempo()]
	var col=(RED if alarm else BRASS) if s.paused else MINT
	if s.phase=="end":
		title=s.result+"   ·   %.1f кг   ·   ранены %d   ·   потери %d"%[x.m.delivered*.001,x.m.wounds,x.m.lost]
		col=MINT if x.m.delivered>0 else RED
	elif game.typing:
		title="Зерно "+game.typed+"_     Enter · сначала     Esc · отмена"
	elif game.placing!="":
		title="Укажите место. ПКМ отменит." if game.origin==Vector2.ZERO else "Щёлкните, куда смотреть."
		col=SKY
	elif game.destination>=0:
		title="Новая цель · "+L.NAMES[game.destination]+"   Enter — идти, Esc — отмена"
	elif s.paused and s.stop.begins_with("Предупреждение"):
		var r=x.recent_signal()
		if not r.is_empty():
			title+="   ·   %s   ·   %s   ·   %d м   ·   Y"%[r.title,r.dir,roundi(r.p.distance_to(x.watch.centre(x)))]
	elif s.phase=="work":title+="    ·    кирки %d    ·    посты %d"%[s.active,x.posts().size()]
	var w=clampf(bold.get_string_size(title,HORIZONTAL_ALIGNMENT_LEFT,-1,18).x+51,248,1040)
	var r=Rect2(771-w*.5,90,w,40)
	rect(r,DARK,Color(col,.7))
	mid(r.get_center()+Vector2(0,6),title,18,col)
	area(r,"signal" if alarm else "focus","Y · к месту сигнала. F · к выбранным искателям.")

func belt():
	var s=x.s
	rect(Rect2(0,757,1600,143),DARK)
	line(Vector2(0,757),Vector2(1600,757),Color(BRASS,.48))
	var rows=[["Укрыться H","hide",MINT,"Погасить свет и уйти с линии подхода. Подождать 245 секунд."],
		["Дать бой B","fight",RED,"Бросить кирки. Отряд физически сблизится с тем, кому угрожают."],
		["Дальше C","resume",MINT,"Вернуться к прерванному занятию с сохранением времени."],
		["Добыча G","work",TEXT,"Начать новую восьмичасовую смену."],
		["Привал V","rest",TEXT,"Отдыхать час с караулом."],["Ночлег Z","night",TEXT,"Спать восемь часов с караулом."],
		["Домой R","back",BRASS,"Вернуться ко входу с грузом и ранеными."],
		["Заслон Q","shield",SKY,"Сава прикроет товарищей в радиусе 9 м на 18 с. Можно прикрыть отход."],
		["Стрела W","pin",SKY,"Мира задержит видимую цель на 14 с. До 36 м по открытому лучу."],
		["Вспышка E","magic",PURPLE,"Рен оглушит цель в пределах 36 м на 9 с. Магию заметят издалека."],
		["Помощь A","aid",MINT,"Упавшему помочь за 14 с. После боя можно перевязать раненого за 28 с. Рана останется."],
		["Бросить U","drop",BRASS,"Оставить до 12 кг груза. Отряд пойдёт быстрее."],
		["Стой X","stop",TEXT,"Остановить выбранных. Сбросить их очередь."],
		["К своим F","focus",PALE,"Вернуть камеру к выбранным. Колесо меняет высоту, СКМ сдвигает вид."]]
	for i in rows.size():
		var row=rows[i]
		var ok=not s.phase in ["ready","end"] or i==13
		if i==2:ok=ok and not s.saved.is_empty()
		if i in [4,5]:ok=ok and not s.phase in ["out","back","recon"]
		if i==10:ok=ok and s.kits>0 and x.people.any(func(u):return not u.lost and (u.hp==0 or u.wound and not u.dressed and s.phase in ["hold","work","rest","night"]))
		if i==11:ok=ok and s.goods>0
		if i in [7,8,9]:
			var u=x.people[i-7]
			if u.skill>s.t:
				ok=false
				row[0]="ещё %d с"%(u.skill-s.t)
			if not x.alive(u) or u.power<32 or not u.action.is_empty() or u.aid>=0:ok=false
			if i in [8,9]:
				var aim=game.target(i-7)
				if aim<0 or not x.combat.clear_shot(x,u,x.find_pack(aim)):ok=false
		var r=Rect2(16+i%7*140,770+int(i/7)*43,134,37)
		button(r,row[0],row[1] if ok else "",row[2],false,row[3],17)

func journal():
	var s=x.s
	var count=10 if game.log_open else 3
	var first=clampi(game.log_offset,0,maxi(0,s.feed.size()-count))
	var r=Rect2(1007,760-32*(count-3),580,130+32*(count-3))
	rect(r,Color("0c191feb"),LINE)
	label(r.position+Vector2(13,25),"ДОНЕСЕНИЯ   ·   J",15,PALE,bold)
	if game.log_open:label(r.position+Vector2(318,25),"Колесо · листать записи",15,PALE)
	var y=r.position.y+53
	for i in count:
		var j=s.feed.size()-1-i-first
		if j<0:break
		var e=s.feed[j]
		label(Vector2(1020,y),x.stamp(e[0]).right(8),15,PALE)
		fit(Vector2(1096,y),e[2],TONES.get(e[1],TEXT),476,17,bold if i==0 else body)
		y+=31
	area(r,"log","J · развернуть или свернуть последние сообщения.")

func tips():
	var s=x.s
	var text=game.hint()
	var col=TEXT
	if hover!="":
		text=hover
		col=PALE
	if Time.get_ticks_msec()<game.notice_end:
		text=game.notice
		col=BRASS
	fit(Vector2(20,879),text,col,968,18)
	if game.help:
		var lines=["1–6   Выбрать     0   Все     ПКМ   Шаг или удар     Shift   Очередь",
			"Колесо   Масштаб     СКМ   Сдвиг     F   К своим     Y   К сигналу",
			"P или D   Место и направление двумя щелчками.  Esc   Отмена",
			"Пробел   Пауза и пуск     F5   Сохранить     F9   Загрузить"]
		lines.append("Tab   Наклон     ,  .   Поворот     Home   Север вверх     [  ]   Масштаб")
		rect(Rect2(232,575,635,170),DARK,LINE)
		for j in lines.size():label(Vector2(248,602+j*31),lines[j],17,TEXT)

func _draw():
	if not game:return
	x=game.x
	cam=game.view
	mouse=game.mouse
	hover=""
	zones.clear()
	assignments()
	cues()
	people()
	marks()
	header()
	roster()
	orders()
	heading()
	north()
	belt()
	journal()
	tips()

func action(p):
	for j in range(zones.size()-1,-1,-1):
		if zones[j][0].has_point(p):return zones[j][1]
	if p.y<75 or p.y>757 or Rect2(14,91,197,476).has_point(p) or Rect2(1329,91,257,584).has_point(p):return ""
	return "field"

func north():
	var p=Vector2(1270,136)
	var d=Vector2(sin(cam.yaw),-cos(cam.yaw)*sin(deg_to_rad(cam.tilt))).normalized()
	dot(p,34,Color("07141edb"))
	ring(p,32,Color(BRASS,.55),1.25)
	for i in 8:
		var v=d.rotated(i*TAU/8.)
		line(p+v*26,p+v*30,PALE)
	for sign_ in [-1,1]:
		var color=BRASS if sign_==1 else Color("4a686c")
		draw_colored_polygon(PackedVector2Array([p+d.orthogonal()*6,p+d*sign_*17,p-d.orthogonal()*6]),color)
	mid(p+d*22+Vector2(0,5),"С",15,TEXT)
	area(Rect2(p-Vector2.ONE*34,Vector2.ONE*68),"north","Север вверх · Home. Поворот · запятая и точка. Наклон · Tab.")
