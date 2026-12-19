extends "res://canvas.gd"
## Field HUD. All coordinates use a 1600 × 900 logical canvas.
const X=preload("res://expedition.gd")
const Chart=preload("res://chart.gd")
const MAP=Rect2(240,88,1056,616)
const SPEEDS=[1,12,120,1200,4800]
const PLANS=["6 кирок","5 + пост","4 + 2 поста","3 + дозор"]
const PLAN_HINTS=["Шестеро работают вместе.","Лея держит север. Остальные добывают.","Лея смотрит на север, Ульф на юг.","Два поста и Мира впереди. Трое добывают."]
const AREA_HINTS=["Сухая ниша · В стороне от главных троп. Случайная группа возможна.","Развилка · Следы на обоих подходах. Вверху вода и корм.","Водопой · Подойдёте близко к кладке и месту засады."]
const KEY_COLOUR={ "hint":SKY, "danger":RED, "good":MINT, "end":BRASS }
var x=X.new(3417,1,2)
var chart=Chart.new()
var chime=preload("res://sounds.gd").new()
var rate=3
var sel=-1
var aim=-1
var mouse=Vector2(-1,-1)
var zones=[]
var hint=""
var notice=""
var notice_end=0
var page=""
var page_n=0
var typed=""
var was_running=false
var game_name=""
var spin=0.
var qa=""
var chosen=""
var stamp_cache=""
var log_cache=[]
var wrap_cache={}

func panel(r):rect(r,INK,LINE)

func hit(r,action,detail=""):
	zones.append([r,action,detail])
	if r.has_point(mouse) and detail!="":hint=detail

func button(r,title,action,col=TEXT,active=false,detail="",n=17):
	var hot=r.has_point(mouse)
	var on=action!=""
	var ink=col if on else Color("697e81")
	var face=Color(col,.17) if active else ELEV
	if on and hot:face=face.lightened(.12)
	rect(r,face,Color(col,.7) if active or (hot and on) else LINE)
	if active:rect(Rect2(r.position,Vector2(3,r.size.y)),col)
	var wide=bold.get_string_size(title,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x
	if wide>r.size.x-9:
		n=maxi(12,int(n*(r.size.x-9)/wide))
	mid(r.get_center()+Vector2(0,n*.34),title,n,ink)
	hit(r,action,detail)

func bar(r,value,col):
	rect(r,Color("091417"))
	if value>0:rect(Rect2(r.position,Vector2(clampf(value,0,1)*r.size.x,r.size.y)),col)

func heading(p,text,w):
	var span=bold.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,15).x
	label(p,text,15,PALE,bold)
	if span<w-12:line(p+Vector2(span+12,-5),p+Vector2(w,-5))

func crest(p):
	var a=PackedVector2Array([p+Vector2(-22,-18),p+Vector2(0,-24),p+Vector2(22,-18),p+Vector2(18,9),p+Vector2(0,25),p+Vector2(-18,9),p+Vector2(-22,-18)])
	draw_colored_polygon(a,Color("25433f"))
	draw_polyline(a,BRASS,1.9,true)
	jewel(p,15,BRASS)
	jewel(p,9,INK)
	dot(p,3,MINT)
	line(p-Vector2(16,0),p-Vector2(9,0),BRASS,2)
	line(p+Vector2(9,0),p+Vector2(16,0),BRASS,2)

func draw_top():
	var s=x.s
	rect(Rect2(0,0,1600,76),INK)
	line(Vector2(0,76),Vector2(1600,76),LINE)
	crest(Vector2(41,38))
	label(Vector2(80,34),"Дальний дозор",24,TEXT,serif)
	label(Vector2(81,58),"ДОЛЯ ИСКАТЕЛЯ   /   02Б",14,BRASS,bold)
	line(Vector2(297,13),Vector2(297,63))
	label(Vector2(317,34),X.stamp(x.now()),23,TEXT,bold)
	label(Vector2(318,59),X.PHASE[s.phase],18,MINT if not s.paused else BRASS,bold)
	if s.left>0 and s.phase in ["rest","work","night"]:
		label(Vector2(475,57),"ещё %d ч %02d м"%[int(s.left/3600),int(s.left/60)%60],16,PALE)
	elif s.phase=="ready":label(Vector2(475,57),"смена 8 ч",16,PALE)
	else:label(Vector2(475,57),"дозор %d"%x.posts().size(),16,PALE)
	label(Vector2(475,31),"%.1f / %d кг"%[s.goods*.001,x.capacity()/1000],18,BRASS,bold)
	var ready=s.phase=="ready"
	var cap="В путь" if ready else ("Разбор" if s.phase=="end" else ("Пуск" if s.paused else "Пауза"))
	button(Rect2(619,14,137,48),cap,"play",MINT if s.paused else BRASS,true,"Enter · выйти и приступить к работе. Пробел · пауза и пуск.",21)
	for i in SPEEDS.size():
		var a=Rect2(769+76*i,19,70,38)
		button(a,"×%d"%SPEEDS[i],"rate%d"%i,BRASS if rate==i else PALE,rate==i,"Смена темпа. В бою ход ограничен до ×12.",16)
	var pieces=[["F5","save","Сохранить поход. Один отдельный слот."],["F9","load","Открыть последнее сохранение на паузе."],["Журнал J","book","Доклады отряда. После возвращения доступен разбор причин."],["F1","help","Управление и правила."],["Звук M" if not chime.quiet else "Тихо M","mute","Включить или отключить сигналы для этого запуска."]]
	var q=1162
	for row in pieces:
		var w=54 if row[0].length()==2 else 99
		button(Rect2(q,19,w,38),row[0],row[1],PALE,false,row[2],16)
		q+=w+7

func roster():
	panel(Rect2(12,88,216,616))
	heading(Vector2(25,114),"АРТЕЛЬ",189)
	button(Rect2(23,126,194,35),"0     Вся артель","all",MINT,sel<0,"Общий выбор. Щёлкните карточку, чтобы управлять одним.")
	var s=x.s
	var posts=x.posts()
	for i in 6:
		var u=x.people[i]
		var y=171+i*83
		var r=Rect2(22,y,196,78)
		var col=TEAM[i] if x.alive(u) else RED
		var status=X.JOB.get(u.job,"—")
		var linked=x.watch.linked(x,u,x.watch.centre(x),u.channel if u.channel>=0 else s.call)
		if s.phase=="ready":
			status=("Дозор" if posts[i].scout else "Пост") if posts.has(i) else "Кирка"
		elif u.hp==0 and not u.lost:status="Несут" if u.carrier>=0 else "+ %d с"%maxi(0,u.bleed-s.t)
		elif not u.path.is_empty() and u.job in ["work","sleep","rest","post","scout"]:status="Идёт"
		elif u.busy>s.t:status="Помощь"
		elif u.wound and u.job=="idle":status="Ранен"
		rect(r,Color(col,.13) if sel==i else (ELEV.lightened(.07) if r.has_point(mouse) else ELEV),col if sel==i else LINE)
		if not linked and x.alive(u):mid(Vector2(203,y+50),"!",16,RED)
		elif u.xp:jewel(Vector2(202,y+45),5,BRASS)
		ring(Vector2(41,y+21),11,col,1.7)
		mid(Vector2(41,y+26),str(i+1),14,col)
		label(Vector2(60,y+27),u.name,19,TEXT,bold)
		label(Vector2(125,y+26),status,15,RED if not x.alive(u) or u.wound else col,bold,82,HORIZONTAL_ALIGNMENT_RIGHT)
		label(Vector2(32,y+50),X.ROLES[i],15,PALE)
		label(Vector2(115,y+50),"%d / %d"%[u.hp,u.max],14,TEXT,body,76,HORIZONTAL_ALIGNMENT_RIGHT)
		bar(Rect2(32,y+58,175,5),float(u.hp)/u.max,RED if u.wound else MINT)
		bar(Rect2(32,y+67,83,4),u.power/100.,SKY)
		bar(Rect2(122,y+67,85,4),u.tired/100000.,BRASS)
		hit(r,"select%d"%i,"%s · %s · выносливость %d · усталость %d%% · %s."%[u.name,"ветеран" if u.xp else "новичок",u.power,int(u.tired/1000),status.to_lower()]+(" Связи с артелью нет." if not linked else ""))
	label(Vector2(25,691),"Перевязки   %d"%s.kits,16,PALE,bold)
	jewel(Vector2(152,685),5,BRASS)
	label(Vector2(161,691),"опыт",15,BRASS)

func controls():
	var s=x.s
	panel(Rect2(1308,88,280,616))
	var at=1320
	heading(Vector2(at,114),"ПУТЬ   /   "+str(s.seed),145)
	button(Rect2(1480,97,96,26),"Зерно N","seed",BRASS,false,"Повторить с начала или набрать другое зерно.",15)
	button(Rect2(at,130,256,39),L.NAMES[s.site]+"   ›","site",BRASS,true,AREA_HINTS[s.site],20)
	button(Rect2(at,177,124,36),X.PATHS[s.route]+"   T","route",SKY,false,"Верхний и нижний проходы у центральных скал. Действует на следующий переход.")
	button(Rect2(at+132,177,124,36),"Разведка","precheck" if s.phase=="ready" else "",MINT,s.precheck,"До выхода Мира осмотрит передний рубеж. После доклада выберите путь.")
	heading(Vector2(at,240),"РУКИ У ЖИЛЫ",256)
	for i in 4:
		var r=Rect2(at+(i%2)*132,252+int(i/2)*43,124,36)
		button(r,PLANS[i],"plan%d"%i,MINT,s.plan==i and s.custom.is_empty(),PLAN_HINTS[i],16)
	heading(Vector2(at,359),"КАРАУЛ",256)
	var items=[["Пост   P","post","Выберите человека, затем два щелчка по карте для места и взгляда."],["Дозор   D","scout","Подвижный дозорный обходит указанный рубеж."],["Снять","recall","Снять выбранного с поста и вернуть к артели."],["Сменить","shift","Свежие люди сменят часовых сейчас."]]
	for i in 4:
		var row=items[i]
		var r=Rect2(at+(i%2)*132,370+int(i/2)*42,124,36)
		var allowed=sel>=0 and x.alive(x.people[sel]) if i<3 else not x.posts().is_empty()
		if i==2:allowed=allowed and x.posts().has(sel)
		button(r,row[0],row[1] if allowed else "",SKY,chart.placing==row[1],row[2])
	var who=x.people[sel] if sel>=0 else null
	var channel=X.CALLS[s.call] if sel<0 else ("общий" if who.channel<0 else X.CALLS[who.channel])
	button(Rect2(at,456,256,35),("Все" if sel<0 else who.name)+"   ·   "+channel,"call",TEXT,false,"Свисток до 91 м. Голос до 38 м. Флажок до 65 м при прямой видимости.")
	button(Rect2(at,497,256,35),"Смена каждые 2 ч   "+("да" if s.rotate else "нет"),"swap",MINT,s.rotate,"Автоматически менять людей на постах во время смены, привала и сна.")
	heading(Vector2(at,560),"ПРИ ТРЕВОГЕ",256)
	button(Rect2(at,571,256,36),X.POLICIES[s.policy]+"    ›","policy",BRASS,s.policy!=0,"По приказу · пауза. Затаиться · отойти, при близком контакте прикрыться. Дать бой · вступить сразу.")
	button(Rect2(at,614,256,34),"Шорох   ·   "+("тревога" if s.sensitive else "запись"),"sensitive",PALE,s.sensitive,"Неясный звук может оказаться безобидным. Остановить часы или занести в журнал.")
	button(Rect2(at,655,256,36),"Свет   L    ·   "+("горит" if s.lamp else "погашен"),"light",BRASS,s.lamp,"Свет улучшает обзор и добычу, но привлекает внимание.")

func action_hint():
	var s=x.s
	if s.phase=="ready":return "Enter   Выйти к жиле. Сразу начнётся добыча. Укажите посты до выхода или в пути."
	if s.phase=="end":return "J   Доклады и разбор причин. N   Ещё один поход на том же зерне."
	if s.paused:
		if s.stop.begins_with("Предупреждение"):return "H   Укрыться     B   Дать бой     R   Отойти с грузом     Затем пробел."
		if s.stop in ["Снова тихо","После боя","Конец разведки"]:return "C   Продолжить прерванное дело. При необходимости перевяжите раненых."
		if s.stop in ["Смена окончена","Груз на пределе","Привал окончен","Ночлег окончен"]:return "V   Привал     Z   Ночлег     R   Домой     G   Ещё одна смена."
		if s.stop=="Нужна перевязка":return "A   Ближайший поможет. Выберите одного, чтобы назначить его лично."
	if s.phase=="fight":return "ЛКМ   Выбрать цель     ПКМ   Удар или шаг     Q   Заслон     W   Стрела     E   Магия"
	return "1–6   Выбрать     0   Вместе     ПКМ   Идти     Shift   Очередь     F   Приблизить     Tab   Общий вид"

func toolbar():
	var s=x.s
	panel(Rect2(12,716,970,172))
	var col=RED if s.stop.begins_with("Предупреждение") or s.stop in ["Ближняя угроза","Нужна перевязка","Угроза остаётся"] else BRASS
	var status="ПАУЗА    "+s.stop if s.paused else ("ВРЕМЯ   ×%d"%min(SPEEDS[rate],12 if s.phase=="fight" else 4800))
	label(Vector2(26,743),status,18,col if s.paused else MINT,bold)
	if s.paused and s.stop.begins_with("Предупреждение") and s.reports.has(s.alert_id):
		var r=s.reports[s.alert_id]
		var point="Y   К сигналу    ·    %s    ·    %d м от артели    ·    %d с назад"%[r.dir,roundi(r.p.distance_to(x.watch.centre(x))),s.t-r.at]
		button(Rect2(469,721,499,29),point,"signal",RED,false,"Показать место, переданное наблюдателем. Знак вопроса означает последнее известное место.",15)
	elif s.phase=="work":label(Vector2(497,743),"Кирки   %d    ·    Посты   %d    ·    %.1f кг добыто"%[s.active,x.posts().size(),x.m.dug*.001],16,PALE)
	elif s.phase=="ready":
		label(Vector2(468,743),"Впереди   %s    ·    %s"%[L.NAMES[s.site],X.ORDERS[s.plan] if s.custom.is_empty() else "Свои посты"],16,PALE)
	elif s.phase=="end":label(Vector2(485,743),"Доставлено   %.1f кг    ·    Бои   %d    ·    Потери   %d"%[x.m.delivered*.001,x.m.battles,x.m.lost],16,MINT)
	elif s.phase=="fight":label(Vector2(502,743),"В бою до ×12    ·    Цель   "+(s.reports[aim].title if aim>=0 and s.reports.has(aim) else "ближайшая"),16,PALE)
	var actions=[
		["Укрыться H","hide","Уйти с места работы, погасить свет и проверить, пройдёт ли стая.",MINT],
		["Дать бой B","fight","Бросить работу, приготовиться к обороне. Стражи встречают, стрелки прикрывают.",RED],
		["Дальше C","resume","Вернуть отряд к прерванной задаче с сохранением оставшегося времени.",MINT],
		["Добыча G","work","Начать новую восьмичасовую смену на выбранной жиле.",TEXT],
		["Привал V","rest","Один час отдыха. Часовые остаются на посту.",TEXT],
		["Ночлег Z","night","Восемь часов сна с караулом. Свет погаснет.",TEXT],
		["Домой R","back","Ко входу с грузом и ранеными. Стоянка завершится.",BRASS],
		["Заслон Q","shield","Сава прикрывает своих в радиусе 9 м на 18 с. Можно прикрыть отход.",SKY],
		["Стрела W","pin","Мира задержит одну видимую цель на 14 с. До 36 м.",SKY],
		["Вспышка E","magic","Рен оглушает на 9 с в пределах 36 м. Вспышку заметят другие.",PURPLE],
		["Помощь A","aid","Перевязать упавшего за 14 с. Если никто не выбран, поможет ближайший.",MINT],
		["Бросить U","drop","Оставить до 12 кг груза. Отряд пойдёт быстрее.",BRASS],
		["Стой X","stop","Отменить очередь выбранных. Всей группой можно остановить работу.",TEXT],
		["К отряду F","focus","Укрупнить карту у выбранных людей. Tab возвращает общий вид.",PALE]]
	for i in actions.size():
		var a=actions[i]
		var ok=not s.phase in ["ready","end"] or i==13
		if i==2:ok=ok and not s.saved.is_empty()
		if i in [4,5]:ok=ok and s.phase not in ["out","back","recon"]
		if i==10:ok=ok and s.kits>0 and x.people.any(func(u):return u.hp==0 and not u.lost)
		if i==11:ok=ok and s.goods>0
		if i in [7,8,9]:
			var u=x.people[i-7]
			if u.skill>s.t:
				ok=false
				a[0]="ещё %d с"%(u.skill-s.t)
			if not x.alive(u) or u.power<32:ok=false
			if i in [8,9] and not x.s.seen_now.any(func(id):return s.reports.has(id) and s.t-s.reports[id].at<=6 and s.reports[id].certainty>=2):ok=false
		var r=Rect2(24+i%7*136,756+int(i/7)*43,130,37)
		button(r,a[0],a[1] if ok else "",a[3],false,a[2],16)

func reports():
	var s=x.s
	panel(Rect2(994,716,594,172))
	heading(Vector2(1008,742),"ПОСЛЕДНИЕ ДОНЕСЕНИЯ   /   J",565)
	var y=770
	for i in range(s.feed.size()-1,maxi(-1,s.feed.size()-5),-1):
		var e=s.feed[i]
		var msg=e[2]
		var tone=KEY_COLOUR.get(e[1],TEXT)
		var font=bold if i==s.feed.size()-1 else body
		var n=16
		label(Vector2(1007,y),X.stamp(e[0]).right(8),15,PALE)
		var lines=wrap_words(msg,478,font,n)
		for t in lines:
			if y>877:return
			label(Vector2(1089,y),t,n,tone,font)
			y+=20
		y+=7
	hit(Rect2(994,716,594,172),"book","Открыть журнал.")

func wrap_words(text,width,f=body,n=17):
	var key=[text,width,f.get_instance_id(),n]
	if wrap_cache.has(key):return wrap_cache[key]
	var out=[]
	var row=""
	for word in text.split(" "):
		var candidate=word if row.is_empty() else row+" "+word
		if f.get_string_size(candidate,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x>width and not row.is_empty():
			out.append(row)
			row=word
		else:row=candidate
	if not row.is_empty():out.append(row)
	if wrap_cache.size()>500:wrap_cache.clear()
	wrap_cache[key]=out
	return out

func hud():
	zones.clear()
	hint=""
	rect(Rect2(0,0,1600,88),BG)
	rect(Rect2(0,88,240,616),BG)
	rect(Rect2(1296,88,304,616),BG)
	rect(Rect2(0,704,1600,196),BG)
	draw_top()
	roster()
	controls()
	toolbar()
	reports()
	var text=action_hint()
	var col=PALE
	if not hint.is_empty():
		text=hint
		col=TEXT
	if Time.get_ticks_msec()<notice_end:
		text=notice
		col=BRASS
	var n=17
	while n>13 and body.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,n).x>940:n-=1
	label(Vector2(25,869),text,n,col)
