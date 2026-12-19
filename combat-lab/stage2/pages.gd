extends "res://notebook.gd"
## Pause overlays. No causal data is offered before the expedition ends.
const HELP=[
	["01   Выход и часы",[
		"Выберите жилу и подход. Укажите состав справа. Enter выводит отряд и запускает смену. По умолчанию часы идут в 1200 раз быстрее.",
		"Пробел останавливает и пускает время. Кнопки ×1…×4800 меняют темп. При тревоге игра остановится на моменте доклада. Отдайте приказ и нажмите пробел.",
		"G начинает новую смену на восемь часов. V даёт час отдыха, Z оставляет артель на ночь с караулом. R возвращает ко входу. На поход есть трое суток."]],
	["02   Посты и сигналы",[
		"Клавиши 1–6 выбирают человека, 0 выбирает всех. Нажмите P для поста или D для дозора. Щёлкните место и затем точку, куда смотреть. Правый щелчок отменяет установку.",
		"Сектор показывает дальность взгляда в идеальных условиях. В боковой тени и на ходу обзор слабее. Верхняя полоска — здоровье, ниже — выносливость и усталость.",
		"Общий сигнал меняется при выборе всех. Свисток доходит до 91 м, голос до 38 м. Флажок виден до 65 м без препятствий. J открывает донесения."]],
	["03   Угроза и бой",[
		"Знак вопроса отмечает слух или последнее известное место. Красный ромб — текущая цель. Время возле подписи показывает давность сообщения. Линия к человеку предупреждает о броске.",
		"H гасит свет и уводит от жилы. После затишья C возвращает к прежнему занятию. X останавливает выбранных, L меняет свет. U оставляет до 12 кг груза. B собирает оборону.",
		"Q ставит заслон Савы, W пригвождает стрелой, E оглушает и выдаёт мага вспышкой. На перевязку есть пять минут. Нажмите A для помощи. Раненые несут меньше."]],
	["04   Приказы и карта",[
		"ЛКМ выбирает бойца или цель. ПКМ приказывает идти или атаковать. Shift + ПКМ добавляет точки к пути. Увеличьте карту колёсиком для точных приказов.",
		"F приближает отряд или выбранного. Средняя кнопка двигает карту. Tab возвращает общий вид. Разведка перед выходом отправляет Миру вперёд одну.",
		"N начинает заново с выбранным зерном. F5 сохраняет, F9 загружает на паузу, M отключает сигналы. Журнал причин доступен только в итоге. Все пороги и виды пробные."]]
]

func popup_base(width,height,title,subtitle):
	var r=Rect2((Vector2(1600,900)-Vector2(width,height))*.5,Vector2(width,height))
	zones.clear()
	rect(Rect2(0,0,1600,900),Color("040c11c7"))
	rect(r,INK,Color("789084"))
	rect(Rect2(r.position,Vector2(width,4)),BRASS)
	label(r.position+Vector2(31,51),title,30,TEXT,serif)
	label(r.position+Vector2(32,82),subtitle,17,PALE)
	button(Rect2(r.end.x-145,r.position.y+25,115,39),"К карте   Esc","close",PALE,false,"",16)
	line(r.position+Vector2(30,104),Vector2(r.end.x-30,r.position.y+104))
	return r

func show_help():
	var r=popup_base(1360,794,"Памятка капитана","Верхний ярус    /    02Б    ·    Проба поведения, обозначений и умений")
	for i in 4:
		var col=HELP[i]
		var at=r.position+Vector2(33+661*(i%2),141+327*int(i/2))
		label(at,col[0],22,BRASS,serif)
		var y=at.y+31
		for note in col[1]:
			for row in wrap_words(note,617,body,17):
				label(Vector2(at.x,y),row,17,TEXT)
				y+=22
			y+=9

func seed_page():
	var r=popup_base(770,395,"Новый поход","Измените зерно или нажмите Enter, чтобы повторить те же условия.")
	var a=r.position+Vector2(32,131)
	rect(Rect2(a,Vector2(705,62)),BG,LINE)
	label(a+Vector2(18,40),typed+"_",29,BRASS,bold)
	label(a+Vector2(0,103),"Цифры   ·   Backspace удаляет последнюю цифру. Текущий поход будет оставлен.",17,PALE)
	label(a+Vector2(0,133),"Сохранятся жила, маршрут и выбранный способ расстановки.",17,PALE)
	button(Rect2(a+Vector2(0,174),Vector2(223,50)),"Сначала    Enter","new",MINT,true,"",19)
	button(Rect2(a+Vector2(240,174),Vector2(225,50)),"Следующее зерно","nextseed",BRASS)
	button(Rect2(a+Vector2(482,174),Vector2(223,50)),"Вернуть 3417","resetseed",PALE)

func make_log():
	var rows=[]
	if page=="truth" and x.s.phase=="end":
		for row in x.s.truth:
			rows.append([row[0],"#%d"%row[1],row[2],BRASS if row[2].contains("Доклад") else TEXT])
		for row in x.wild.causes:
			var title=x.wild.KIND[x.find_pack(row[1]).kind]
			rows.append([row[0],"#%d"%row[1],"%s · %s    %s → %s"%[title,row[2],row[3].snapped(Vector2.ONE),row[4].snapped(Vector2.ONE)],SKY])
		rows.sort_custom(func(a,b):return a[0]<b[0])
		rows.reverse()
	else:
		for i in range(x.s.feed.size()-1,-1,-1):
			var e=x.s.feed[i]
			rows.append([e[0],"",e[2],KEY_COLOUR.get(e[1],TEXT)])
	return rows

func book_page():
	var ended=x.s.phase=="end"
	var truth=ended and page=="truth"
	var r=popup_base(1250,764,"После похода" if ended else "Журнал артели","Путь к жиле «%s»    ·    зерно %d    ·    новые записи сверху"%[L.NAMES[x.s.site],x.s.seed])
	var at=r.position+Vector2(32,123)
	if ended:
		button(Rect2(at,Vector2(173,38)),"Донесения","book",MINT,not truth)
		button(Rect2(at+Vector2(187,0),Vector2(184,38)),"Причины   I","truth",BRASS,truth)
		button(Rect2(at+Vector2(1007,0),Vector2(176,38)),"Ещё раз   N","seed",MINT)
		label(at+Vector2(395,27),x.s.result,22,BRASS,bold)
		at.y+=58
		var m=x.m
		var vals=[["Добыто","%.1f кг"%(m.dug*.001)],["Доставлено","%.1f кг"%(m.delivered*.001)],["Сближения",str(m.meet)],["Без боя",str(m.avoided)],["Бои",str(m.battles)],["Ранены",str(m.wounds)],["Потери",str(m.lost)],["Автопаузы",str(m.auto)]]
		for i in vals.size():
			var p=at+Vector2(i*149,0)
			rect(Rect2(p,Vector2(140,67)),ELEV,LINE)
			label(p+Vector2(11,23),vals[i][0],15,PALE,bold)
			label(p+Vector2(11,52),vals[i][1],22,MINT if i==1 else (RED if i>=5 and i<7 and int(vals[i][1])>0 else TEXT),bold)
		at.y+=99
		label(at,"# — номер группы. Голубые записи показывают ход стаи. Координаты в метрах от северо-запада." if truth else "Записи артели приведены в момент получения. В разборе можно проверить, что случилось до доклада.",17,PALE)
	else:
		label(at+Vector2(0,17),"Время получения    /    наблюдатель    ·    сигнал    ·    примета    ·    направление и уверенность",18,BRASS,bold)
		at.y+=22
	at.y+=24
	var h=35
	var count=int((r.end.y-84-at.y)/h)
	var pages=maxi(1,ceili(float(log_cache.size())/count))
	page_n=clampi(page_n,0,pages-1)
	for i in count:
		var j=page_n*count+i
		if j>=log_cache.size():break
		var e=log_cache[j]
		var p=at+Vector2(0,h*i)
		if i%2==0:rect(Rect2(p,Vector2(1183,h-1)),ELEV)
		label(p+Vector2(9,24),X.stamp(e[0]),16,PALE,bold)
		if truth:label(p+Vector2(146,24),e[1],17,BRASS,bold)
		label(p+Vector2(194 if truth else 149,24),e[2],17,e[3])
	var y=r.end.y-59
	button(Rect2(at.x,y,144,36),"‹  Новее","newer" if page_n>0 else "",PALE)
	button(Rect2(at.x+154,y,144,36),"Старше  ›","older" if page_n<pages-1 else "",PALE)
	label(Vector2(at.x+328,y+24),"%d / %d    ·    Колесо или PgUp / PgDn"%[page_n+1,pages],17,PALE)
	if ended:label(Vector2(at.x+893,y+24),"%d приказов    ·    простой %d мин"%[x.m.commands,int(x.m.delay/60)],17,BRASS)

func show_page():
	match page:
		"help":show_help()
		"seed":seed_page()
		"destination":destination_page()
		"truth","book":book_page()

func destination_page():
	var r=popup_base(870,360,"Смена района","Переход прервёт нынешнее дело. Груз останется с вами. Выберите жилу.")
	for j in 3:
		var at=r.position+Vector2(32+272*j,134)
		button(Rect2(at,Vector2(260,50)),L.NAMES[j],"to%d"%j if j!=x.s.site else "",BRASS,j==typed.to_int())
	label(r.position+Vector2(32,226),AREA_HINTS[typed.to_int()],18,PALE)
	button(Rect2(r.position+Vector2(32,270),Vector2(324,50)),"Перейти к жиле    Enter","change",MINT,true)
