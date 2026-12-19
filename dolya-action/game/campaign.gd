extends RefCounted
## The town ledger is committed at the surface. An expedition never writes a partial balance.
var save_file = "user://pier1.json"
const GOODS = {
    "chip":["Светлая крошка",1,1,1,3,"Мелкие осколки идут на растопку. Дешевле всего уносить их на обратном пути."],
    "iron":["Чёрная коса",2,6,3,14,"Тяжёлая руда на скобы. Целый пласт Тала делит на два тюка."],
    "rare":["Целый фитилёк",0,1,1,42,"Кристалл без белого излома. Потянет светильник под водой. За первый платят особо."],
    "tusk":["Панцирь борзой",3,2,2,7,"Плотные щитки поверх лопаток. Мастер берёт целые пластины на наручи."],
    "core":["Сердце звонаря",11,3,2,18,"Высушенное сердце слышит второй стук. В Устье его заберёт мастер оберегов."]
}
const ROLES = ["Капитан  ·  Страж","Страж  ·  Второй щит","Разведчик","Стрелок  ·  Сборщица","Маг огня и льда","Лекарь"]
const STORIES = [
    "У перевоза порвался канат. Сестра Лада держит лодку на берегу, пока Радан не принесёт свою долю.",
    "Прикрывает тех, кто отступает. На ремне щита вырезаны имена товарищей, которых она вывела из теснин.",
    "Первым входит под низкий свод. Бежит быстрее остальных и видит опасность до того, как стая бросится.",
    "На слух отличает живой камень от слюды. Дальше замечает скрытые швы, быстрее работает и снимает больше.",
    "Двадцать лет отдала двору магов. Держит стаю на расстоянии, пока щиты собирают строй.",
    "Дома у него сушится чистое полотно. В бою сам выбирает, кого из раненых перевязать первым."
]
const OUTFITS = [[0,1,2,3,12,10],[0,2,3,12,7,10],[4,12,7,11,13,10],[4,5,6,7,13,10],[8,9,10,11,14,13],[8,11,14,9,13,10]]
const EQUIP = ["Шлем","Плащ","Стёганка","Щит","Капюшон","Тисовый лук","Колчан","Наручи","Мантия","Тубус","Сапоги","Сума","Клинок","Нож","Скатка"]
var state = {
    "v":1, "day":12, "sorties":0, "fund":14, "purse":2, "hired":false, "home":0,
    "injury":[0,0,0,0,0,0], "cargo":{}, "tracks":{}, "spent":{}, "notes":{}, "villagers":false,
    "path_id":0, "aided":false, "forged":false, "paid":"", "wick":false,
    "kills":0, "last":"", "rested":true, "rest_days":0, "receipt":"", "elapsed":0., "medic":0
}
var disk=true
var saved=true

func restore():
    if not disk:return false
    for path in [save_file,save_file+".bak"]:
        if not FileAccess.file_exists(path): continue
        var f=FileAccess.open(path,FileAccess.READ)
        if f==null:continue
        var s=JSON.parse_string(f.get_as_text())
        if not s is Dictionary or s.get("v")!=1 or not s.has_all(state.keys()):continue
        if not valid(s):continue
        for k in state:
            if state[k] is int:s[k]=int(s[k])
        for k in s.cargo:s.cargo[k]=int(s.cargo[k])
        state=s
        return true
    return false

func valid(s):
    for k in state:
        if state[k] is int or state[k] is float:
            if not (s[k] is int or s[k] is float) or s[k]<0:return false
        elif typeof(state[k])!=typeof(s[k]):return false
    if s.path_id>2 or s.home>3 or s.injury.size()!=6:return false
    for value in s.injury:
        if not (value is int or value is float) or value<0 or value>55:return false
    for k in s.cargo:
        if not GOODS.has(k) or not (s.cargo[k] is int or s.cargo[k] is float) or s.cargo[k]<1 or s.cargo[k]>42:return false
    for k in s.tracks:
        if not str(k).is_valid_int() or not (s.tracks[k] is int or s.tracks[k] is float) or s.tracks[k]<0 or s.tracks[k]>5:return false
    for k in s.notes:
        if s.notes[k] not in ["iron","rare","chip","mica"]:return false
    return true

func persist():
    if not disk:return
    saved=false
    var f=FileAccess.open(save_file+".tmp",FileAccess.WRITE)
    if f==null:return
    f.store_string(JSON.stringify(state))
    f.flush()
    var ok=f.get_error()==OK
    f.close()
    if not ok:return
    var dir=DirAccess.open(save_file.get_base_dir())
    if dir==null:return
    if dir.file_exists(save_file) and dir.rename(save_file,save_file+".bak")!=OK:return
    saved=dir.rename(save_file+".tmp",save_file)==OK

func capacity():
    return Vector2i(26,18)+(Vector2i(16,12) if state.hired else Vector2i.ZERO)

func burden(goods):
    var m=Vector2i.ZERO
    for k in goods:m+=Vector2i(GOODS[k][2],GOODS[k][3])*int(goods[k])
    return m

func price(goods):
    var amount=0
    for k in goods:amount+=GOODS[k][4]*int(goods[k])
    return amount+(28 if goods.get("rare",0)>0 else 0)

func max_hp(i):
    return preload("res://battle.gd").HEALTH[i]+(10. if state.forged else 0.)

func sell():
    var total=price(state.cargo)
    if total==0:return "На весах пусто."
    # Seven shares. Each companion gets the same share as the captain.
    var share=floori(total/7.)
    state.fund+=total-6*share
    state.purse+=share
    state.receipt="Выручка %d м.   ·   Семь долей\nРадану %d м.   ·   В казну %d м.\nПятерым спутникам %d м."%[total,share,total-6*share,share*5]
    state.cargo.clear()
    persist()
    if share==0:return "На семь долей не хватило. Мелочь пошла в казну."
    return "Радан получил %d м. В казне отряда %d м."%[share,state.fund]

func treatment():
    return 3+state.rest_days

func service(action):
    match action:
        "sell":return sell()
        "rest","work":
            if state.rested:return "Отряд уже отдохнул."
            if action=="rest":
                if state.fund<treatment():return "Не хватает общих денег. Можно отработать постой."
                state.fund-=treatment()
            state.day+=state.rest_days+(2 if action=="work" else 0)
            state.rested=true
            state.injury.fill(0)
            state.rest_days=0
        "hire":
            if state.hired or state.fund<6:return "На наём нужно 6 общих медяков."
            state.fund-=6
            state.hired=true
        "medic":
            if state.medic or state.fund<3:return "За две лишние повязки нужно 3 медяка."
            state.medic=2
            state.fund-=3
        "home":
            if state.purse<8 or state.home>=3:return "Для следующей работы нужны 8 личных медяков."
            state.home+=1
            state.purse-=8
        _:
            return ""
    persist()
    return {"hire":"Носильщик ждёт у подъёма. Ещё 16 кг и 12 л на один выход.",
        "rest":"Все шестеро в строю. Раны затянулись.","work":"Постой отработан. Завтра можно снова вниз.",
        "home":"Перевоз снова приносит деньги. Лада отложит часть после каждого выхода.",
        "medic":"Две запасные повязки взяли в поход."}[action]

func arrive(trip,rescue):
    state.paid=""
    trip.errands.reward(trip,rescue)
    state.sorties+=1
    state.day+=1
    state.elapsed=trip.time
    state.kills=trip.kills
    state.cargo={} if rescue else trip.bag.duplicate()
    state.tracks=trip.visited.duplicate()
    state.notes=trip.notes.duplicate()
    state.spent=trip.spent.duplicate()
    state.villagers=trip.met
    state.hired=false
    state.medic=0
    state.receipt=""
    state.purse+=state.home
    state.rested=false
    var wounds=0
    for h in trip.b.heroes:
        state.injury[h.id]=clampi(roundi((1.-h.hp/h.max_hp)*55.),0,55)
        if h.hp<=0:wounds+=1
    state.rest_days=1+wounds+mini(3,floori(trip.time/300.))
    state.last=("Караул вынес людей. Поклажу пришлось бросить." if rescue else "Вернулись к подъёму. Добыча на весах у кузнеца." if not state.cargo.is_empty() else "Дело исполнено. Деньги уже разделили." if state.paid!="" else "Вернулись без добычи.")
    persist()
