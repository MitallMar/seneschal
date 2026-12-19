extends RefCounted

const Ink := preload("res://ink.gd")
const FIELDS := ["through","wide","exact","steps"]
const TITLES := ["В пределах 20 м","В пределах 60 м","Все шаги открыты","Доля старых шагов"]
const LEGEND := [
	"Доля целей, куда можно дойти и вернуться, отклоняясь от старого пути в каждом направлении не более чем на 20 м.",
	"Та же проверка с более широким допуском. Включает дороги, сохранившиеся в пределах 20 м.",
	"Доля целей без единого обрыва на старых линиях. Сдвиг самой лестницы здесь не учитывается.",
	"Средняя доля проходимых шагов на прежних дорогах туда и обратно. Один обрыв может отрезать всю дорогу."]
var metric := 0
var valid := false
var data: Dictionary
var timeline: Dictionary

func read_file(path: String) -> void:
	if not FileAccess.file_exists(path):
		return
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary or parsed.get("schema","")!="dolya.seasons/1":
		return
	if parsed.get("rows",[]).size()!=10 or parsed.get("seeds",[]).is_empty():
		return
	for i in 10:
		var row: Dictionary = parsed.rows[i]
		if row.depth!=i+1 or row.cells.size()!=3:
			return
		for j in 3:
			var c: Dictionary = row.cells[j]
			if c.age!=[1,6,12][j] or c.n!=parsed.seeds.size()*(3 if i==9 else 5):
				return
	data=parsed
	valid=true
	var extra := path.get_base_dir().path_join("months.json")
	if not FileAccess.file_exists(extra):
		return
	var history = JSON.parse_string(FileAccess.get_file_as_string(extra))
	if not history is Dictionary or history.get("schema","")!="dolya.months/1" or history.get("rows",[]).size()!=5:
		return
	for s in history.seeds:
		if s not in data.seeds:
			return
	for i in 5:
		var r: Dictionary = history.rows[i]
		if r.depth!=i+3 or r.months.size()!=12 or r.n!=5*history.seeds.size() or r.always+r.reopened!=r.months[11]:
			return
	timeline = history

func render(ui) -> void:
	var left: float = (ui.size.x-1232)/2
	if not valid:
		ui.txt(left,158,"Не удалось открыть study.json. Нажмите Esc для возврата к карте.",20,Ink.RED)
		return
	var top: float = (ui.size.y-820)*.5
	ui.txt(left,top+115,"Как долго служит карта",25,Ink.FG)
	ui.txt(left+718,top+115,"Число миров   %d     /     Зерно на карте   %d"%[data.seeds.size(),ui.seed_value],16,Ink.MINT,514,HORIZONTAL_ALIGNMENT_RIGHT)
	for j in 4:
		ui.button("metric%d"%j,Rect2(left+j*245,top+146,234,37),TITLES[j],metric==j,Ink.BLUE)
	if not timeline.is_empty():
		ui.button("metric4",Rect2(left+980,top+146,234,37),"По месяцам",metric==4,Ink.BLUE)
	if metric==4:
		render_months(ui,left,top)
		return
	ui.txt(left,top+207,LEGEND[metric],16,Ink.SOFT)
	ui.txt(left+8,top+249,"ЯРУС",13,Ink.SOFT)
	ui.txt(left+111,top+249,"УСЛОВИЯ",13,Ink.SOFT)
	for j in 3:
		ui.mid(left+509+j*287,top+249,["Через месяц","Через полгода","Через год"][j],17,Ink.FG)
	for i in 10:
		var y: float = top+266+43*i+(14 if i==9 else 0)
		var d := i+1
		var active: bool = ui.depth==d
		if d==6 or active:
			ui.box(Rect2(left,y,1226,39),Color(Ink.GOLD if d==6 else Ink.BLUE,.10),6)
		var tone: Color = Ink.GOLD if d==6 else (Ink.BLUE if active else Ink.FG)
		ui.txt(left+24,y+19,"%02d"%d,17,tone)
		var label: String = ["Постоянный","Постоянный","Редкие перемены","Отдельные проходы",
			"Местные обходы","Переходный","Смена районов","Смещение ходов","Смена проходов","Каждый новый поход"][i]
		ui.txt(left+111,y+19,label,16,tone)
		for j in 3:
			var c: Dictionary = data.rows[i].cells[j]
			var num: float = c[FIELDS[metric]]
			var pct: float = num if metric==3 else 100.0*num/c.n
			var x: float = left+372+j*287
			var r := Rect2(x,y,274,38)
			var id := "age_%d_%d"%[d,j+1]
			if ui.job<0:
				ui.hits[id] = r
			var shade: Color = Ink.RED.lerp(Ink.GOLD,minf(pct/50,1)).lerp(Ink.MINT,maxf(0,(pct-50)/50))
			ui.box(r,Ink.PANEL,5,Ink.FG if ui.over==id else Ink.EDGE)
			if pct>0:
				ui.box(Rect2(x+2,y+2,270*pct/100.0,34),Color(shade,.21),4)
			var value := ("%.1f%%" % pct).replace(".0%","%").replace(".",",")
			ui.txt(x+13,y+19,value,17,Ink.FG)
			var sample := "%d из %d"%[num,c.n] if metric!=3 else "%d дорог"%c.n
			if i==9:
				sample = "Поход %d   ·   "%(int(c.age)+1)+sample
			ui.txt(x+71,y+19,sample,14,Ink.SOFT,189,HORIZONTAL_ALIGNMENT_RIGHT)
	ui.txt(left,top+739,"На десятом ярусе вместо дат взяты походы 2, 7 и 13. Сравниваются только три спуска, поскольку залы перемещаются.",15,Ink.SOFT)
	ui.txt(left,top+780,"Щёлкните по ячейке, чтобы посмотреть этот срок на выбранном зерне. В сводке приведён результат всей серии.",16,Ink.GOLD)

func render_months(ui,left: float,top: float) -> void:
	var worlds: int = timeline.seeds.size()
	var n := worlds*5
	ui.txt(left,top+209,"Первые %d миров серии   /   %d дорог на ярус   /   Условие для обоих направлений — не дальше 20 м от старого пути"%[worlds,n],15,Ink.SOFT)
	ui.txt(left+9,top+251,"ЯРУС",13,Ink.SOFT)
	for j in 12:
		ui.mid(left+129+j*96,top+251,"%d мес."%(j+1),14,Ink.GOLD if j in [0,5,11] else Ink.SOFT)
	for i in 5:
		var row: Dictionary = timeline.rows[i]
		var y := top+271+i*47
		var tone: Color = Ink.GOLD if i==3 else Ink.FG
		ui.txt(left+21,y+20,"%02d"%(i+3),18,tone)
		for j in 12:
			var frac: float = row.months[j]/row.n
			var rect := Rect2(left+83+j*96,y,90,40)
			var id := "month_%d_%d"%[i+3,j+1]
			if ui.job<0:
				ui.hits[id] = rect
			var color: Color = Ink.RED.lerp(Ink.GOLD,minf(frac*2,1)).lerp(Ink.MINT,maxf(0,frac*2-1))
			ui.box(rect,Ink.PANEL,5,Ink.FG if ui.over==id else (Ink.GOLD if i==3 else Ink.EDGE))
			if frac>0:
				ui.box(Rect2(rect.position+Vector2(2,2),Vector2(86*frac,36)),Color(color,.24),4)
			ui.mid(rect.get_center().x,y+20,"%d%%"%roundi(frac*100),16,Ink.FG)
	ui.txt(left,top+532,"К концу года",21,Ink.FG)
	ui.txt(left+179,top+532,"Число знакомых дорог из %d"%n,15,Ink.SOFT)
	var labels := ["Проходимы во все 12 проверок","Снова открылись после перерыва","Всего по начальной карте","По карте месячной давности"]
	for i in 5:
		var x := left+540+149*i
		var row: Dictionary = timeline.rows[i]
		var numbers := [row.always,row.reopened,row.months[11],row.fresh]
		ui.mid(x,top+534,"Ярус %d"%(i+3),15,Ink.GOLD if i==3 else Ink.SOFT)
		for j in 4:
			var y := top+572+34*j
			var color: Color = Ink.MINT if j==3 else (Ink.BLUE if j==2 else Ink.FG)
			if not i:
				ui.txt(left+8,y,labels[j],16,color)
				ui.draw_line(Vector2(left+4,y+17),Vector2(left+1228,y+17),Ink.EDGE)
			ui.mid(x,y,str(int(numbers[j])),17,color)
	ui.txt(left,top+739,"Вверху дорога сравнивается с первым походом. В последней строке отряд заново разведал путь перед последним месяцем.",15,Ink.SOFT)
	ui.txt(left,top+780,"Щёлкните по месяцу, чтобы открыть карту выбранного зерна. Расчёт промежуточного срока займёт несколько секунд.",16,Ink.GOLD)
