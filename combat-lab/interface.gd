extends Control
const C = preload("res://cavern.gd")
const T = preload("res://trial.gd")
const INK = Color("101b24")
const DEEP = Color("0b131b")
const LINE = Color("32424c")
const TEXT = Color("f5edda")
const MUTED = Color("a6bbc4")
const GOLD = Color("f3c479")
const BAD = Color("ff886b")
const GOOD = Color("73e0c3")
const BLUE = Color("9bd3fe")
const TEAM = [GOLD,GOOD,BLUE]
const TOOLS = ["shield","pin","storm","guard","aid","stop","back"]
const LABELS = ["Заслон","Пригвоздить","Гроза","Защита","Помочь","Отмена","К выходу"]
const KEYS = ["Q","W","E","D","H","X","R"]
const TIPS = {
	"shield":"Страж · 32 силы. На 4,5 с отвлекает ближних врагов и гасит 82% урона в круге 3,3 м.",
	"pin":"Разведчик · 35 сил. Выберите врага. 33 урона и остановка на 4,5 с. Дальность 12 м.",
	"storm":"Маг · 48 сил. Выберите врага. Удар на 51 в круге 3,4 м и оглушение на 2,3 с. Дальность 10 м.",
	"guard":"Выбранные · 3 с. Гасит 70% урона и быстро возвращает силы. Новый приказ прерывает защиту.",
	"aid":"Повязка поднимает упавшего за 2,4 с. Можно нажать на его карточку. Ранение замедляет шаг.",
	"back":"Всем ко входу кратчайшим путём. Для тихого отхода расставьте точки и добавьте Shift + R.",
	"stop":"Снять очередь выбранных. Спутники снова действуют по распоряжению.",
	"train":"V меняет опыт. Ветераны стреляют издали, перехватывают у мага и помогают в затишье.",
	"rule":"T меняет поведение свободных спутников. Самооборона действует вблизи. Прямой приказ важнее.",
	"alarm":"P меняет реакцию. Пауза хранит очередь. Доклад не мешает пути. Стой снимает марш и добычу.",
	"slow":"Tab меняет скорость. На половинной скорости больше времени на решение.",
	"reset":"F5 начинает эту встречу заново с теми же распоряжениями.",
	"log":"J показывает последние события и останавливает время.",
	"pause":"Пробел останавливает и пускает время. Давайте приказы на паузе. Shift добавляет их в очередь.",
	"team":"0 выбирает всех. ЛКМ на земле даёт путь, на противнике — атаку. Приказ ждёт снятия паузы."
}
var game
var b
var buttons = {}
var font = SystemFont.new()
var heavy = SystemFont.new()
var title = SystemFont.new()

func _ready():
	font.font_names = PackedStringArray(["Segoe UI","Arial"])
	heavy.font_names = font.font_names
	heavy.font_weight = 650
	title.font_names = PackedStringArray(["Georgia","Times New Roman"])
	title.font_weight = 650

func txt(p,s,size=17,col=TEXT,f=font,width=-1,align=HORIZONTAL_ALIGNMENT_LEFT):
	draw_string(f,p,s,align,width,size,col)

func center(p,s,size=17,col=TEXT,f=font):
	txt(p-Vector2(ceil(f.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x*.5),0),s,size,col,f)

func line(a,d,col=LINE,w=1.0):
	draw_line(a,d,col,w,true)

func box(r,fill,edge=Color.TRANSPARENT):
	draw_rect(r,fill)
	if edge.a>0:
		draw_rect(r,edge,false,1)

func button_at(p):
	for key in buttons:
		if buttons[key].has_point(p):
			return key
	return ""

func boxbtn(id,r,on=false):
	buttons[id]=r
	var over = r.has_point(game.mouse)
	box(r,Color("3b3931") if on else (Color("273b49") if over else INK),GOLD if over or on else LINE)

func hot(id,x,y,w,label,on=false,h=34):
	var rect = Rect2(x,y,w,h)
	boxbtn(id,rect,on)
	center(rect.get_center()+Vector2(0,6),label,17,GOLD if on else TEXT,heavy)

func pip(p,r,col):
	draw_colored_polygon(PackedVector2Array([p+Vector2.UP*r,p+Vector2.RIGHT*r,p+Vector2.DOWN*r,p+Vector2.LEFT*r]),col)

func ring(p,r,col,w=1.7,fraction=1.0):
	draw_set_transform(p,0,Vector2(1,.8))
	draw_arc(Vector2.ZERO,r,-PI*.5,TAU*fraction-PI*.5,56,col,w,true)
	draw_set_transform(Vector2.ZERO)

func emblem(i,p,col):
	draw_circle(p,19,DEEP)
	draw_circle(p,19,col,false,1.3,true)
	if i==0:
		var pts = PackedVector2Array()
		for q in [Vector2(-9,-7),Vector2(0,-10),Vector2(9,-7),Vector2(7,4),Vector2(0,11),Vector2(-7,4),Vector2(-9,-7)]:
			pts.append(p+q)
		draw_polyline(pts,col,2,true)
		line(p+Vector2.UP*8,p+Vector2.DOWN*10,col,2)
	elif i==1:
		draw_arc(p+Vector2(-7,7),16,-1.77,.2,16,col,2,true)
		line(p+Vector2(-10,10),p+Vector2(10,-10),col,2)
		line(p+Vector2(-10,-9),p+Vector2(9,10),col,1.4)
	else:
		pip(p,12,col)
		pip(p,6,DEEP)
		for s in [-1,1]:
			line(p+Vector2(s*11,-7),p+Vector2(s*11,7),col,1.4)

func header():
	box(Rect2(0,0,1440,82),DEEP)
	line(Vector2(0,81),Vector2(1440,81),LINE)
	txt(Vector2(22,28),"УСТЬЕ    /    ПРОБА  02",15,GOLD,heavy)
	txt(Vector2(21,62),"Бой у жилы",27,TEXT,title)
	for i in 3:
		var x = 267+i*221
		var sel = b.scenario==i
		buttons["level%d"%i] = Rect2(x,5,219,72)
		var col = GOLD if sel or buttons["level%d"%i].has_point(game.mouse) else MUTED
		txt(Vector2(x+12,29),"F%d     ВСТРЕЧА  0%d"%[i+2,i+1],14,col,heavy)
		txt(Vector2(x+12,58),T.TITLES[i],20,TEXT if sel else MUTED,heavy)
		if sel:
			line(Vector2(x,80),Vector2(x+202,80),GOLD,3)
	hot("reset",944,20,115,"F5   Снова",false,42)
	hot("help",1069,20,132,"F1   Правила",false,42)
	hot("slow",1211,20,72,"½ ×" if game.slow else "1 ×",game.slow,42)
	center(Vector2(1360,51),"%02d:%02d"%[int(b.clock/60),int(b.clock)%60],26,TEXT,heavy)

func sidebar():
	box(Rect2(0,82,251,565),DEEP)
	hot("team",16,98,220,"0     Весь отряд",b.selected<0,40)
	for i in 3:
		var u = b.team[i]
		var y = 149+i*111
		var col = TEAM[i]
		var sel = b.selected==i
		boxbtn(str(i),Rect2(16,y,220,102),sel)
		if b.selected<0 and b.active(u):
			box(Rect2(16,y,3,102),col)
		emblem(i,Vector2(47,y+34),col)
		txt(Vector2(75,y+26),"%d   %s"%[i+1,u.name],18,TEXT,heavy)
		if u.scar:
			txt(Vector2(211,y+26),"+",23,BAD,heavy)
		for j in 2:
			var frac = float(u.hp)/u.cap if j==0 else u.energy/100.0
			box(Rect2(75,y+37+j*14,94,7),DEEP)
			box(Rect2(75,y+37+j*14,frac*94,7),GOOD if j==0 else GOLD)
			txt(Vector2(177,y+45+j*15),str(u.hp if j==0 else int(u.energy)),14,TEXT,heavy)
		var state = u.state
		if b.paused and not u.q.is_empty():
			state = T.COMMANDS[u.q[0].cmd]
		if u.wall>0:
			state = "Заслон %.1f"%u.wall
		txt(Vector2(30,y+87),state,16,BAD if not b.active(u) else col,heavy,164)
		if not u.q.is_empty():
			txt(Vector2(199,y+87),"×%d"%u.q.size(),15,TEXT,heavy)
	for k in 3:
		var name = ["train","rule","alarm"][k]
		var rect = Rect2(16,490+45*k,220,39)
		boxbtn(name,rect)
		txt(rect.position+Vector2(10,25),["V  Опыт","T  Бой","P  Тревога"][k],15,MUTED)
		txt(rect.position+Vector2(82,25),["Ветераны" if b.veteran else "Новички",T.RULES[b.rule],T.ALARMS[b.alarm]][k],16,TEXT,heavy,128,HORIZONTAL_ALIGNMENT_RIGHT)
	txt(Vector2(21,642),"Повязки   %d     ·     Раны   %d"%[b.kits,b.team.filter(func(u):return u.scar).size()],15,MUTED)

func tag(at,label,col):
	var w = heavy.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,16).x+24
	box(Rect2(at-Vector2(w*.5,15),Vector2(w,30)),Color("0e1821ec"),Color(col,.55))
	center(at+Vector2(0,6),label,16,col,heavy)

func paths():
	var shown = false
	var marks = {}
	for u in b.selected_team():
		if u.q.is_empty():
			continue
		var from = u.p
		var col = TEAM[u.id]
		for i in u.q.size():
			var o = u.q[i]
			if o.cmd in ["guard","shield"]:
				continue
			var goal = o.p
			if o.target>=3 and not b.units[o.target].seen:
				continue
			if o.cmd in ["attack","pin","storm","aid"]:
				draw_dashed_line(C.screen(from),C.screen(goal),Color(col,.85),1.6,6)
			else:
				for next in b.ground.path(from,goal):
					draw_dashed_line(C.screen(from),C.screen(next),Color(col,.9 if not shown else .32),1.6,7)
					from=next
				var g = C.screen(goal)
				if not shown:
					var pin = g
					for at in marks:
						if g.distance_to(at)<24:
							pin=at
							break
					if not marks.has(pin):
						marks[pin]=[str(i+1),col]
					else:
						marks[pin][0]+="·"+str(i+1)
		shown=true
	for p in marks:
		var s = marks[p][0]
		var col = marks[p][1]
		var width = heavy.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,15).x+14
		box(Rect2(p-Vector2(width/2,12),Vector2(width,24)),DEEP,col)
		center(p+Vector2(0,5),s,15,col,heavy)

func field():
	paths()
	if not b.obtained:
		ring(C.screen(T.VEIN),46,GOOD)
		tag(C.screen(T.VEIN)-Vector2(0,100),"G   Жила",GOOD)
	tag(C.screen(T.HOME)-Vector2(0,141),"R   Выход",GOLD)
	if b.scenario==0:
		for i in 6:
			var p = C.screen(T.TRACK)+Vector2(10*i,(i%2)*8)
			draw_circle(p,3.8,Color("382d26"))
			for j in 3:
				draw_circle(p+Vector2(4+j%2*2,j*3-3),1.44,GOLD)
		if game.mouse.distance_to(C.screen(T.TRACK)+Vector2(24,4))<50:
			tag(C.screen(T.TRACK)+Vector2(52,-38),"Следы стаи   ·   юг чист",GOLD)
	if b.overhead>0:
		var place = C.screen(b.impact)
		ring(place,101,BAD,3)
		ring(place,96,GOLD,4,b.overhead/2.6)
	var hovered = game.hit_unit(game.mouse,true)
	if game.action in ["pin","storm"]:
		var cfg = T.POWERS[game.action]
		var src = b.team[cfg[2]]
		ring(C.screen(src.p),cfg[4]*35,Color(TEAM[src.id],.72),1.8)
		if hovered>=0:
			var p = b.units[hovered].p
			line(C.screen(src.p),C.screen(p),GOOD if b.sees(src,p) and src.p.distance_to(p)<=cfg[4] else BAD,2)
			if game.action=="storm":
				ring(C.screen(p),119,BLUE,2.1)
	if b.team[0].wall>0:
		ring(C.screen(b.team[0].p),115.5,GOLD,3)
	for u in b.units:
		if u.role>=3 and not u.seen:
			continue
		var p = C.screen(u.p)
		var ally = u.id<3
		var col = TEAM[u.id] if ally else BAD
		if not b.active(u):
			tag(p-Vector2(0,15),"H   Помочь",BAD)
			continue
		var selected = (b.selected in [-1,u.id]) if ally else hovered==u.id
		ring(p,24,col if selected else Color(col,.62),2.6 if selected else 1.15)
		if b.defend(u):
			ring(p,29,GOOD,3)
		if u.wind>0:
			draw_dashed_line(p,C.screen(b.units[u.aim].p),BAD,2.2,6)
			ring(p,32,BAD,4,u.wind/(1.15 if u.role==4 else .65))
		var slot = p-Vector2(21,55 if ally else 47)
		box(Rect2(slot-Vector2(1,1),Vector2(44,7)),DEEP)
		box(Rect2(slot,Vector2(42*float(u.hp)/u.cap,5)),col if u.flash<=0 else Color.WHITE)
		if ally:
			draw_circle(slot-Vector2(8,-2),10,DEEP)
			center(slot-Vector2(8,-7),str(u.id+1),13,col,heavy)
		elif u.pin>0 or u.stun>0:
			center(slot+Vector2(21,-6),"%.1f"%maxf(u.pin,u.stun),16,GOLD,heavy)
		elif u.warn:
			center(slot+Vector2(21,-6),"Уходит",14,GOLD,heavy)
		elif u.role==4:
			var a = u.face.angle()
			draw_arc(p,33,a-1.09,a+1.09,21,GOLD,4,true)
	for f in b.fx:
		effect(f)
	if hovered>=3:
		var e = b.units[hovered]
		var p = C.screen(e.p)
		tag(Vector2(clampf(p.x,403,1283),maxf(109,p.y-97)),"%s   %d   ·   %s"%[e.name,e.hp,e.state],BAD)

func effect(f):
	var a = C.screen(f.a,.86)
	var d = C.screen(f.b,.86)
	var t = 1.0-f.t/f.span
	var col = BLUE if f.style in ["bolt","storm"] else (BAD if f.style in ["hurt","bite","stone","drop"] else (GOOD if f.style=="aid" else GOLD))
	if f.n>0:
		var p = d+Vector2(19,-26-39*t)
		var s = ("+" if f.style=="aid" else "−")+str(f.n)
		center(p+Vector2(1,2),s,21,DEEP,heavy)
		center(p,s,21,col,heavy)
	elif f.style in ["storm","drop","shield"]:
		ring(C.screen(f.b),31+84*t,Color(col,1-t),5)
		for j in 9:
			var offset = Vector2.from_angle(j*TAU/9)*t*82
			line(d+offset,d+offset+Vector2(4,-49*(1-t)),Color(col,1-t),3)
	elif f.style=="miss":
		center(d,"Мимо",16,MUTED,heavy)
	else:
		var head = a.lerp(d,minf(t*2.7,1.0))
		line(a.lerp(head,.48),head,Color(col,1-t),3.7)
		draw_circle(head,5*(1-t),TEXT)

func footer():
	box(Rect2(0,649,1440,161),DEEP)
	line(Vector2(0,650),Vector2(1440,650),LINE)
	hot("pause",16,663,220,"Пробел    Пуск" if b.paused else "Пробел    Пауза",b.paused,53)
	for k in TOOLS.size():
		var id = TOOLS[k]
		var r = Rect2(255+k*169,663,160,53)
		boxbtn(id,r,game.action==id)
		txt(r.position+Vector2(12,32),KEYS[k],18,GOLD,heavy)
		txt(r.position+Vector2(39,32),LABELS[k],16,TEXT,heavy)
		if k<3:
			var cd = b.team[k].special
			var power = T.POWERS[id]
			if cd>0:
				box(Rect2(r.position+Vector2(0,48),Vector2(160*cd/power[5],4)),TEAM[k])
				center(r.position+Vector2(87,14),"%.1f с"%cd,13,TEAM[k],heavy)
			else:
				box(Rect2(r.position+Vector2(0,49),Vector2(160,3)),TEAM[k])
	var label = "ПАУЗА" if b.paused else ("В БОЮ" if b.foes.any(func(e):return e.awake and e.seen) else "В ПУТИ")
	txt(Vector2(21,750),label,20,GOLD if b.paused else TEXT,heavy)
	hot("mute",126,725,110,"M  Без звука" if game.sound.quiet else "M  Звук",false,30)
	hot("log",16,760,220,"J    Журнал",false,34)
	var id = button_at(game.mouse)
	var desc = "ЛКМ    путь или атака      ·      Shift    в очередь      ·      ПКМ    приказ      ·      F1    управление"
	if game.action!="":
		desc = TIPS[game.action]+"    ПКМ — отменить."
	elif TIPS.has(id):
		desc = TIPS[id]
	elif id in ["0","1","2"]:
		var u = b.team[int(id)]
		var names = PackedStringArray()
		for o in u.q:
			names.append(T.COMMANDS[o.cmd])
		desc = "Очередь пуста" if names.is_empty() else "   →   ".join(names)
		desc = "%s   ·   %d/%d   ·   "%[u.name,u.hp,u.cap]+desc
	elif game.at_vein(game.mouse):
		desc = "G или щелчок по жиле. Подойти и взять образец за 2 с. Верните всех ко входу."
	elif game.hit_unit(game.mouse,true)>=3:
		var e = b.units[game.hit_unit(game.mouse,true)]
		var details = []
		for u in b.selected_team():
			var d = u.p.distance_to(e.p)
			details.append(u.name+(" · за скалой" if not b.sees(u,e.p) else (" · ближе на %.1f м"%(d-u.reach) if d>u.reach else " · достаёт")))
		desc = "Атака     "+"       /       ".join(details)
	txt(Vector2(257,744),desc,17,MUTED,font,1157)
	var event = b.events.back()
	for i in range(b.events.size()-1,-1,-1):
		if b.events[i][2]!="detail":
			event=b.events[i]
			break
	txt(Vector2(257,782),"%02d:%02d"%[int(event[0]/60),int(event[0])%60],17,MUTED,heavy)
	txt(Vector2(325,782),event[1],19,{"hint":GOLD,"danger":BAD,"good":GOOD}.get(event[2],TEXT),heavy,1090)

func overlay():
	box(Rect2(0,0,1440,810),Color("030912ad"))
	if game.help or game.log_open:
		box(Rect2(206,74,1028,661),INK,LINE)
		txt(Vector2(251,132),"Как вести отряд" if game.help else "Журнал вылазки",32,TEXT,title)
		txt(Vector2(956,130),"Esc   Вернуться в зал",18,GOLD,heavy)
		line(Vector2(248,156),Vector2(1192,156))
		if game.help:
			var rows = [
				["Цель","Взять образец у зелёной жилы и вернуть всех ко входу слева."],
				["ЛКМ   ·   1–3   ·   0","Выбрать одного или всех. Земля — идти, враг — бить, жила — взять."],
				["Пробел   ·   Tab","Пауза и половинная скорость. Игра начинается на паузе."],
				["Shift   ·   X","Добавить в очередь до десяти приказов или снять её. Наведите на карточку."],
				["Q   ·   W   ·   E","Заслон стража, стрела разведчика, гроза мага. Исполнитель выбран заранее."],
				["Атака","Бьют до победы. Если далеко или мешает камень, сами подойдут."],
				["D   ·   H","Защита возвращает силы. Помощь поднимает упавшего за одну повязку."],
				["V   ·   T   ·   P","Опыт, поведение без приказа и реакция на угрозу. Пауза сохраняет путь."],
				["G   ·   R","Образец и общий отход. Прямой путь опасен. Проведите отряд через юг."],
				["Шкалы","Зелёная — здоровье, золотая — силы. Красный крест — замедляющая рана."],
				["F2–F4   ·   F5","Новая встреча или повтор. Наведите мышь на кнопку для подробностей."],
				["M   ·   Звук","Все виды и способности пробные. Сохранения похода нет."]
			]
			for i in rows.size():
				txt(Vector2(250,196+i*44),rows[i][0],18,GOLD,heavy)
				txt(Vector2(482,196+i*44),rows[i][1],18,TEXT,font,716)
		else:
			var rows = b.events.slice(maxi(0,b.events.size()-13))
			for i in rows.size():
				var e = rows[i]
				txt(Vector2(250,199+i*37),"%05.1f с"%e[0],17,MUTED,heavy)
				txt(Vector2(363,199+i*37),e[1],18,{"good":GOOD,"danger":BAD,"hint":GOLD}.get(e[2],TEXT))
			txt(Vector2(251,694),"Приказы   %d      ·      Ручные паузы   %d      ·      Автопаузы   %d      ·      Реакции   %d"%[b.stats.orders,b.stats.manual,b.stats.auto,b.stats.react],17,MUTED,heavy)
	elif b.result!="":
		box(Rect2(381,220,678,365),INK,GOLD)
		center(Vector2(720,267),"ВЫЛАЗКА    /    %.1f С"%b.clock,17,GOLD,heavy)
		center(Vector2(720,331),b.result,37,GOOD if b.result=="Образец доставлен" else BAD,title)
		center(Vector2(720,378),"Урон отряду   %d       ·       Падения   %d       ·       Повязки   %d"%[b.stats.harm,b.stats.falls,b.stats.help],19,TEXT)
		center(Vector2(720,414),"Приказы   %d       ·       Автопаузы   %d       ·       Ручные   %d"%[b.stats.orders,b.stats.auto,b.stats.manual],18,TEXT)
		center(Vector2(720,457),"Без единой схватки" if not b.contact else "Самостоятельных атак   %d"%b.stats.react,19,GOLD,heavy)
		hot("reset",431,491,177,"F5   Ещё раз",true,52)
		hot("log",624,491,160,"J   Журнал",false,52)
		hot("level%d"%((b.scenario+1)%3),800,491,211,"Другая встреча",false,52)

func _draw():
	if not game or not game.b:
		return
	b=game.b
	buttons.clear()
	field()
	box(Rect2(277,90,462,37),Color("0b141ce8"))
	pip(Vector2(296,108),6,GOOD if b.obtained else GOLD)
	txt(Vector2(315,115),"Образец взят   ·   Вернитесь ко входу" if b.obtained else "Возьмите образец и вернитесь втроём",18,TEXT,heavy)
	header()
	sidebar()
	footer()
	if b.overhead>0:
		var p = C.screen(b.impact)
		tag(Vector2(clampf(p.x,360,1330),maxf(146,p.y-126)),"СВЕРХУ    %.1f с"%b.overhead,BAD)
	if game.help or game.log_open or b.result!="":
		buttons.clear()
		overlay()
