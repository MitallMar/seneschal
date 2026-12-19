extends RefCounted
## Отдельная проба интерфейса. Цены, часы, роли и исходы заданы для одной сцены.
## Деньги в четвертях медяка, масса в г, объём в мл, время в игровых секундах.
const H = 3600
const CLOSE = 18 * H
const WICK = "wick"
const ORE = "ore"
const FAST = "boat"
const SLOW = "ridge"
const ITEMS = {
    "wick": ["Фитильки",0,30,40,"Тала","Три целых огонька нужны снарядчику. Без белого излома он возьмёт их дороже."],
    "ore": ["Чёрная коса",2,6000,2400,"Радан","Железо на скобы. За целый тюк кузнец у переправы даёт 12 медяков."],
    "rope": ["Моток верёвки",4,5000,9000,"Радан и Тала","По 50 м в каждом мотке. Одним спускают вещи, второй оставляют на подъём."],
    "pick": ["Кайло",5,2100,1100,"Радан","Годится для руды. Если бить по друзе, концы кристаллов раскрошатся."],
    "lamp": ["Ручной фонарь",6,950,1250,"Вея","Створку можно закрыть одним движением. Кружник бросается на бегающий свет."],
    "hook": ["Крюк",7,250,130,"Тала","Два крюка для крепления верёвок. Один из них Лада выправила у переправы."],
    "water": ["Вода",8,1000,1100,"Отряд","Две полные фляги на обратную дорогу. Вода у берега здесь солоноватая."],
    "meal": ["Дорожный хлеб",9,400,640,"Отряд","По одному свёртку на человека. До вечернего привала хватит."],
    "cloth": ["Повязка",10,120,220,"Вея","В чистой ткани завернуть рану можно на месте. После перевязки руке нужен покой."],
    "ward": ["Оберег Веи",11,150,90,"Вея","Держит запас для перехода через ступень. Вея носит его у ключицы."],
    "wedge": ["Костяной клин",1,120,100,"Тала","Снять светящийся камень с тёмного края, сохранив кончик. Клин у Талы с первого похода."]
}
const PEOPLE = [
    ["Радан","Капитан  /  Страж","Защитить товарища","Если удар виден заранее, успевает подставить щит. С тюком в руках опаздывает.","Лада просила смолёную прядь для нового каната. Хочу вернуться к вечеру и помочь сестре.","Щит с кожаной кромкой","Держать проход"],
    ["Тала","Сборщица  /  Передовая","Узнать по свету","Отличает фитильки от слюды. Снимает все три костяным клином и укладывает в войлок.","Нашла дедов фонарь, когда пасла овец. Под крышкой до сих пор имена тех, кому она давала его на ночь.","Клин и войлок","Звать при находке"],
    ["Вея","Маг  /  Хранительница огня","Вспышка","Может отогнать Кружника вспышкой. Для неё придётся потратить один из найденных огоньков.","После долгого отдыха вернулась на лёгкую дорогу. Хочет научиться у кузнеца ставить защиту на инструмент.","Оберег и посох","Беречь кристаллы"]
]
var phase = "bank"
var seconds = 16 * H + 40 * 60
var day = 12
var counts = {"wick":0,"ore":1,"rope":2,"pick":1,"lamp":1,"hook":2,"water":2,"meal":3,"cloth":2,"ward":1,"wedge":1}
var injured = false
var dressed = false
var on_post = false
var plan = "boat"
var ground = false
var taken = false
var spent = 0
var encounter = ""
var purse = 7 * 4
var reserve = 16 * 4
var settled = false
var invoice = {}
var gesture = ""
var rested = false
var visited = false
var heard = false
var verified = false
var second = false
var reclaimed = false
var investigated = false
var post_default = true
var notified = false
var slow_detour = false
var portrait_health = [95,88,92]
var portrait_force = [82,76,62]
var notes = []

func _init():
    remember("Внизу у воды", "Кузнец берёт тюк на скобы. Снарядчик ждёт три огонька до шести.", 0)

func health(i):
    if rested: return 100
    if i==0 and injured:return 66 if dressed else 50
    return portrait_health[i]

func strength(i):
    if rested:return 97 if not second else 82
    var vigor=portrait_force[i]
    if taken:vigor-=8 if i!=0 or not on_post else 3
    if i==2 and spent:vigor-=28
    if i==0 and injured:vigor-=31
    return vigor

func remember(title, body, who = -1):
    notes.append({"time":seconds,"day":day,"title":title,"body":body,"who":who})

func mass():
    var m = 0
    for k in counts:
        m += counts[k] * ITEMS[k][2]
    return m

func volume():
    var m = 0
    for k in counts:
        m += counts[k] * ITEMS[k][3]
    return m

func max_g():
    return 20000 if injured else 30000

func max_ml():
    return 32000 if injured else 40000

func overload():
    return mass() > max_g() or volume() > max_ml()

func time_label(t = null, with_seconds = false):
    if t == null: t = seconds
    var a = int(t)
    var s = "%02d:%02d" % [floori(a / 3600.0) % 24, floori(a / 60.0) % 60]
    return s + (":%02d" % (a % 60) if with_seconds else "")

static func num(n, div = 1000, digits = 2):
    var t = (("%." + str(digits) + "f") % (float(n)/float(div))).replace(".",",")
    if t.contains(","):
        while t.ends_with("0"): t = t.left(-1)
        if t.ends_with(","): t = t.left(-1)
    return t

static func coin(q):
    var v = int(abs(q))
    var whole = floori(v / 4.0)
    var tail = ["","¼","½","¾"][v % 4]
    return ("−" if q < 0 else "") + (str(whole) if whole > 0 or v == 0 else "") + tail

func city():
    return phase in ["market","town"]

func route_s(route):
    return (34 if route == FAST else 70) * 60

func arrival(route):
    return seconds + route_s(route)

func lodging():
    return (5 if injured else 3) * 4

func quote(route, at):
    var n = counts.wick
    var offer = (36 if at <= CLOSE else 24) if n == 3 else n * 6
    var iron = counts.ore * 12
    var gross = offer + iron
    var duty = floori(gross/6.0)
    var dues = floori(gross/12.0)
    var costs = 8 + (4 if route == FAST else 0)
    var net = gross - duty - dues - costs
    # Все возможные продажи кратны 12. Остаток делится между тремя людьми и котлом.
    var share = maxi(0,net)
    var pot = maxi(net,0) + mini(net,0)*4
    return {"wick_q":4*offer,"ore_q":4*iron,"gross":gross*4,"duty":4*duty,"dues":4*dues,
        "prep":32,"fare":4*(costs-8),"share":share,"pot":pot,"n":n,"bales":counts.ore,
        "at":at,"trip":route,"stay":lodging()}

func days():
    return 2 if injured else 1

func change_bale():
    if city() or second or phase == "danger": return false
    if counts.ore:
        counts.ore = 0
        ground = true
        remember("У двойной зарубки", "Оставили шесть килограммов железа в сухой нише.", 0)
        return true
    if not ground or mass()+6000 > max_g() or volume()+2400 > max_ml(): return false
    counts.ore = 1
    ground = false
    remember("Тюк снова с нами", "У зарубки ничего не осталось.", 0)
    return true

func take(command):
    match command:
        "look":
            if phase != "bank" or second: return false
            phase = "find"
            if not notified:
                notified=true
                seconds += 20
                remember("Три фитилька", "Свет под ладонью не гаснет. У меня с собой клин.", 1)
        "post","all":
            if phase != "find" or taken: return false
            on_post = command == "post"
            seconds += 80 + (300 if on_post else 0)
            counts.wick = 3
            taken = true
            phase = "danger"
            remember("Кружник", "На повороте. Есть время закрыть фонарь." if on_post else "Сверху! Увидела уже у самого огня.",1)
        "shade","flash","block":
            if phase != "danger" or encounter != "": return false
            if command == "shade":
                if not on_post: return false
                seconds += 6 * 60
                remember("Прошёл мимо", "Вея спрятала огонь. Кружник ушёл вдоль воды.",2)
            elif command == "flash":
                seconds += 20
                counts.wick -= 1
                spent += 1
                remember("Вспышка", "Улетел. Один огонёк выгорел, осталось два.",2)
            else:
                seconds += 90
                injured = true
                remember("Выбило плечо", "Щит удержал удар. Этой рукой тюк не поднять.",0)
            encounter = command
            phase = "hurt" if injured else "safe"
        "bind":
            if phase != "hurt" or dressed or counts.cloth < 1: return false
            counts.cloth -= 1
            dressed = true
            seconds += 2 * 60
            if overload(): change_bale()
            remember("Рука на перевязи","Радан идёт сам. Тюк оставили у зарубки.",2)
            phase = "safe"
        "home":
            if phase not in ["bank","find","safe"]: return false
            phase = "route"
        "rethink":
            if phase != "route": return false
            phase = "safe" if taken else ("find" if notified else "bank")
        "boat","ridge":
            if phase != "route" or overload() or (injured and not dressed): return false
            plan = command
            seconds = arrival(plan)
            phase = "market"
            invoice = quote(plan,seconds)
            remember("Вернулись втроём","По воде к весам." if plan == FAST else "Прошли гребнем и вышли у весов.",0)
        "sell":
            if phase != "market" or settled: return false
            settled = true
            var r = invoice
            purse += r.share
            # 8 медяков уже были выданы из котла при подготовке. Перевоз оплачивается у весов.
            reserve += r.prep + r.pot
            counts.ore = 0
            counts.wick = 0
            phase = "town"
            remember("У весов","На личную долю %s мед. До выхода на жизнь понадобится %s." % [coin(r.share),coin(r.stay)],0)
        "light","sister":
            if phase!="town" or gesture!="" or rested: return false
            if command=="light" and invoice.n != 3: return false
            var cost = 24 if command=="light" else 20
            if purse < cost+lodging(): return false
            purse -= cost
            gesture = command
            if gesture == "light":
                remember("Для общего зала","Оплатили оправу. Тала убедила мастера поставить ночник у лестницы.",1)
            else:
                remember("Для Лады","Сестра купит смолёную прядь. Перевозчики расскажут о дороге.",0)
        "talk":
            if not city() or visited: return false
            visited = true
            remember("Весть с переправы","Пока нас не было, к двойной зарубке ушла другая артель.",0)
        "sleep":
            if phase!="town" or rested or purse < lodging(): return false
            purse -= lodging()
            day += days()
            rested = true
            injured = false
            seconds = 7 * H + 10 * 60
            if gesture != "":
                heard = true
                if gesture=="light":
                    remember("Олеш вернулся","Настил сняли. Олеш сам прошёл по гребню.",1)
                else:
                    remember("Лада принесла весть","Перевозчик до вечера не ходит. О гребне он не знает.",0)
            else:
                remember("Утро у двора","О дороге за ночь ничего не узнали.")
        "again","again_ridge","again_boat":
            if phase!="town" or not rested or second: return false
            second = true
            phase = "return"
            slow_detour=command=="again_boat" or (command=="again" and not heard)
            seconds += 90*60 if slow_detour else 70*60
            var news="Прошли по гребню, как показал Олеш." if gesture=="light" else "Прошли по гребню. У лодок не задержались."
            if slow_detour: news="У лодок потеряли 20 минут. Пришлось идти по гребню."
            remember("Новый выход",news,0)
        "verify":
            if phase!="return" or verified: return false
            seconds += 120
            verified = true
            remember("Настил разобран","Старая пометка осталась в книге. Дальше только по гребню.",1)
        "inspect":
            if phase!="return" or investigated: return false
            seconds += 20
            investigated = true
            remember("Сухая ниша", "Пятка срезана нашим клином." if taken else "Недавний излом. Успели другие.",1)
        "retrieve":
            if phase!="return" or not ground or reclaimed or not investigated: return false
            counts.ore += 1
            reclaimed = true
            ground = false
            seconds += 30
            remember("Нашли свой тюк","Кожа сухая. Шесть килограммов снова в поклаже.",0)
        "finish":
            if phase!="return" or not investigated or not verified or ground: return false
            phase="complete"
        _: return false
    return true
