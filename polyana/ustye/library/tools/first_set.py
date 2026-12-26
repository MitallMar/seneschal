"""Reproduce the first intake only, into an unused directory. No discovery by mtime."""
from pathlib import Path
import sys
import csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from registry import Files, load_json, validate, write_json, require

H="Hound01/"
S="ShiftI26/"
ST=S+"00-stage/"
STAND=ST+"Stand01/"
FAMILY=["Косоходы","Борзые","Лобачи","Складни","Кольчатники","Венечники"]
SCENE="ShiftI26 · Старые озёра"
HOUND="Hound01 · форма и карты v05, привязка v08"
TRIPO="Внешняя художественная проба. Право включения в поставку требует проверки."
SPRINT="Сигналы Mesh2Motion Fox, постановка и коррекция опор под Гончую."
def ref(i):return f"DI-{i:04d}"
def file(slot,role,label,path):
    return dict(slot=slot,role=role,label=label,path=path)
def model(path,label="Основная модель"):return file("glb","model",label,path)
def poster(path,label="Кадр модели"):return file("view","image",label,path)
def illustration(path,label="Рисунок формы"):return file("art","reference",label,path)
def report(path,label="Проверка и ограничения"):return file("proof","report",label,path)
def master(path,label="Исходник Blender"):return file("master","master",label,path)
def video(path,label="Движение"):return file("video","movie",label,path)
def copy(path,label="Совпадающий файл стенда",slot="copy"):return file(slot,"copy",label,path)
def viewset(parent,role="reference"):
    return [file(f"view{i+1}",role,label,parent+f"{i+1:02d}_{name}.png") for i,(name,label) in enumerate([
        ("front","Анфас"),("nose_left","Нос влево"),("back","Вид сзади"),("nose_right","Нос вправо")])]
def ver(key,files,note,origin=SCENE,state="study",rights="review",cover=None,primary=None):
    if cover is None:
        cover=next((x["slot"] for x in files if x["role"] in ("image","reference")),"")
    return dict(rev=key,state=state,rights=rights,note=note,origin=origin,files=files,primary=primary or files[0]["slot"],poster=cover)
def readrows(path,sep=","):
    with path.open(encoding="utf-8-sig",newline="") as fp:
        return list(csv.DictReader(fp,delimiter=sep))

def seed(art):
    entries={}
    fs=Files(art)
    def card(i,name,family,versions,aliases="",tags="",kind="creature",links=()):
        code=ref(i)
        require(code not in entries,code)
        entries[code]=dict(schema=1,id=code,title=name,family=family,kind=kind,aliases=aliases.split(),tags=tags.split(),
            links=[dict(to=ref(k),note=reason) for k,reason in links],current=versions[-1]["rev"],
            versions=[fs.freeze(code,v) for v in versions])
    rows=readrows(art/(S+"90-review/ART-I-RIGHTS.csv"),";")
    ledger={r["Код"]:r for r in rows}
    def path(key):
        row=ledger[key]
        require(row["Статус"] not in ("Отклонено","Отложено"),key)
        p=S+row["Файл и версия"]
        require(fs.describe(p)["sha256"]==row["SHA256"].lower(),"Старая ведомость не совпала "+p)
        return p
    def art_key(key):return illustration(path(key))
    def old_views(k):
        return [file("view"+str(i),"reference",name,path(f"{k}-V0{i}")) for i,name in enumerate(["Анфас","Нос влево","Вид сзади","Нос вправо"],1)]
    def maps(k):
        return [file(key.lower(),"map",title,path(k+"-"+key)) for key,title in [("BaseColor","Цвет"),("Normal","Нормали"),("ORM","ORM")]]
    # Revision names belong to the record. Machine-generated data never chooses the current model.
    packed=H+"30-surface/v05/Hound-M-2k-v08.glb"
    spec=load_json(art/(H+"00-contract/workshop.json"))["models"][0]
    require(fs.describe(packed)["sha256"]==spec["sha256"],"Не тот GLB Гончей")
    old=[model(H+"20-motion/v07/M/Hound.glb","Сетка M до правки плеча"),
        file("motion","motion","Траектории v07",H+"20-motion/v07/M/motion.json"),
        poster(H+"50-trials/quality07/turn.png","Кадр H той же ревизии"),
        report(H+"20-motion/source/README.md")]
    current=[model(packed,"Модель M со встроенными картами 2K"),
        master(H+"30-surface/v05/Proof-Master.blend","Скульптура с картами 4K"),
        file("sculpt","master","Слои скульптуры",H+"10-master/v05/sculpt3b/Master.blend"),
        file("controls","rig","Скелет с управлением лапами",H+"20-motion/v08/Hound-Controls.blend"),
        file("posed","source","Анимации H и карты 4K",H+"30-surface/v05/Proof-Hound-v08.blend"),
        file("cage","source","Основа геометрии",H+"10-master/v05/Hound.blend"),
        file("motion","motion","Путь, опоры и события",H+"20-motion/v08/H/motion.json"),
        file("rest","anchors","Суставы в покое",H+"20-motion/source/rest.json"),
        file("profile","profile","Профиль мастерской",H+"00-contract/workshop.json"),
        file("paws","anchors","Локальные точки лап",H+"00-contract/paws.json"),
        file("kit","package","Пример для Godot 4.8",H+"M2-1-Godot48.zip"),
        art_key("M2-1"),file("turns","reference","Вспомогательные виды",H+"00-contract/construction-v01.png"),
        poster(H+"50-trials/quality08/dive.png","Бросок · H в Godot"),video(H+"60-gallery/films/portrait.mp4"),
        file("combat","movie","Три исхода и стая",H+"60-gallery/films/decisions.mp4"),
        report(H+"90-review/RESULT.md"),file("terms","report","Происхождение",H+"90-review/RIGHTS.md"),
        copy(H+"00-contract/Hound-M-2k-v08.glb","Копия для независимой приёмки")]
    for tier in "HML":
        current.append(file("lod-"+tier,"model","Сетка "+tier+" без карт",H+f"20-motion/v08/{tier}/Hound.glb"))
    for res in ("1k","2k","4k"):
        for stem,title in [("albedo","Цвет"),("normal","Нормали"),("orm","ORM")]:
            current.append(file(stem+"-"+res,"map",f"{title} · {res.upper()}",H+f"30-surface/v05/maps/{res}/{stem}.png"))
    card(1,"Гончая","Борзые",[
        ver("v07",old,"Предыдущая привязка. На сгибе край лопасти мог уйти в плечо. Без встроенных карт.","Hound01 · привязка v07","archive"),
        ver("v08",current,"2,25 м с хвостом, 1,04 м в холке. Сетка M для игры, H для крупного плана, L для дали. В Godot импорт 60 Гц без оптимизации ключей. Путь добавляется один раз из motion.json. "+SPRINT,HOUND,"tested")],
        "M2-1 Hound01","хищник волк четвероногие собака бег укус погоня",links=[(2,"На Матёрой проверены бег и укус."),(3,"Похожая форма. Перенос ещё не проверен."),(25,"Другая архивная фигура для масштаба.")])
    card(2,"Матёрая","Борзые",[ver("v07",[model(H+"20-motion/v07/Matron/Hound.glb","Проба без окраски"),
        master(H+"10-master/v04/matron/Hound.blend"),file("rig","rig","Анимации в Blender",H+"20-motion/v07/Matron/Hound.blend"),
        file("motion","motion","Путь и опоры",H+"20-motion/v07/Matron/motion.json"),
        file("rest","anchors","Восемь поправок к Гончей",H+"20-motion/source/matron.json"),
        art_key("M2-3"),poster(H+"50-trials/finalfilm08/family_run.png","Слева Матёрая, справа Гончая"),
        video(H+"60-gallery/films/family.mp4"),report(H+"20-motion/source/README.md")],
        "3,21 м в длину, 1,54 м в холке. Масштаб запечён. Проверены только run и bite на версии v07. Увеличены грудь и плечевой пояс. Финальной окраски нет.",
        "Hound01 · контроль переноса v07","transfer",cover="art")],"M2-3 Matron","волк четвероногие крупная родство бег укус",links=[(1,"Основа для переноса. При одинаковом темпе пробег за цикл 3,50 вместо 2,45 м.")])
    forms=load_json(art/(ST+"source/species.json"))
    ids={1:[4,5,6,7],2:[1,3,2],3:[8,9,10],4:[11,12,13],5:[14,15,16],6:[17,18,19]}
    active={4:("K01","K01_v01","combat"),8:("M3","M3_v01","combat"),12:("M4","M4_v02","combat2"),
        14:("M5","M5_v01","combat"),17:("M6","M6_v01","combat2")}
    for group in forms:
        num=int(group["id"][1:])
        for j,kind in enumerate(group["kinds"]):
            i=ids[num][j]
            if i in (1,2,5):continue
            alias=f"M{num}-{j+1}"
            title=kind[0]
            text=" ".join(kind[1:4])
            files=[art_key(alias)]
            state="concept"
            rev="drawing01"
            links=[]
            if i in active:
                code,stem,film=active[i]
                exported=path(code+"-MODEL")
                base={4:S+"20-motion/ready/K01/засада/v01/K01.blend",12:ST+"assets/sail02/M4.blend"}.get(i,exported[:-3]+"blend")
                ref_glb=STAND+"animals/"+stem+".glb"
                require(fs.describe(exported)["sha256"]==fs.describe(ref_glb)["sha256"],stem)
                files=[model(exported),master(base),*files,copy(ref_glb),video(ST+f"Motion/{film}/{code}.mp4"),report(S+"90-review/RESULT.md")]
                if i in (4,8,14):files.append(file("feet","anchors","Разметка стенда",ref_glb[:-3]+"json"))
                if i==4:
                    files+=maps("K01")
                    text+=" В стенде масштаб родителя 1,5. Удар по дуге, маскировка."
                    links=[(28,"Ранняя форма и боковой шаг."),(5,"Общая конструкция ходовых ног.")]
                if i==14:text+=" Импортировать с отключённым разбором суффиксов имени."
                state="tested"
                rev=stem.split("_")[1]
                alias+=" "+code
            else:
                text+=" Стенду передан рисунок. Отдельная модель этой формы не зарегистрирована."
                links=[(ids[num][0] if num!=4 else 12,"Ориентир семейства. Совместимость не проверялась.")]
            card(i,title,group["name"],[ver(rev,files,text,state=state,cover="art")],alias,group["home"]+(" волк четвероногие обход" if i==3 else ""),links=links)

    for i,code,name,family,stem,film in [
        (28,"F01","Осыпник · ранняя форма","Косоходы","F01_v02_ink","Motion/F01.mp4"),
        (5,"F03","Перевозчик","Косоходы","F03_v01_ink","Motion/combat2/F03.mp4"),
        (20,"F02","Скребок","Мелкая фауна","F02_v01_ink","Motion/v02/F02.mp4"),
        (21,"F04","Кружник","Мелкая фауна","F04_v01",""),
        (22,"F05","Плотовик","Береговая фауна","F05_v01","Motion/combat/F05.mp4")]:
        stage=ST+"Etude/animals/"+stem
        main=path(code+"-GLB")
        require(fs.describe(stage+".glb")["sha256"]==fs.describe(main)["sha256"],stem)
        files=[model(main),master(path(code+"-M")),copy(stage+".glb","Копия для этюда"),
            file("feet","anchors","Опоры",stage+".json"),*old_views(code),report(S+"90-review/RESULT.md")]
        if code in ("F01","F02","F03"):files+=maps(code)
        if film:files.append(video(ST+film))
        if i==5:files.extend([art_key("M1-2"),file("grip","anchors","Захват ремня",ST+"Etude/animals/F03_v01.grip.json")])
        if i==28:
            files.extend([file("alt"+str(q),"reference","Вариант рисунка "+str(q),path(f"F01-V0{q}-B")) for q in range(1,5)])
        note={28:"Первый прототип бокового шага до увеличения для боевой сцены. Риг v02 и окраска v02.",
              5:"Перенос бокового шага с F01 и отдельный захват. Для боя в стенде масштаб увеличен в 1,38 раза.",
              20:"Бег и проход под плитой. Риг v02, материал v01. Сохранить ключи передних лап.",
              21:"Посадка на карниз, раскрытие и начало броска. Полёт целиком не проверен.",
              22:"Поворот, ожидание и шлепок. Проверено положение выводка на спине."}[i]
        links={28:[(4,"Боевая версия с засадой."),(5,"Переданы шаг и торможение.")],5:[(28,"Отсюда взяты фазы опор.")],21:[(63,"Карниз для проверки насеста.")]}
        card(i,name,family,[ver(stem,files,note,state="tested",cover="art" if i==5 else "view2")],code+(" M1-2 K02" if i==5 else ""),"шаг движение",links=links.get(i,[]))
    card(23,"Борзая · первый эскиз","Борзые",[ver("views01",old_views("F06"),"Строение по четырём ранним видам. У Гончей изменены морда, оплечья и силуэт.",state="concept",cover="view2")],"F06","прототип волк",links=[(1,"Уточнённая конструкция и движение.")])
    dr="Dragger08/"
    card(24,"Тягун","Тягуны",[ver("shape01",[model(dr+"Dragger08.glb"),master(dr+"Dragger08.blend"),poster(dr+"Portrait.png"),
        file("morph","image","Ключи формы",dr+"Morph.png"),report(dr+"Начать.md")],"Морфинг VII и XIV от формы VIII. Масштаб пробный, нет скелета и походки.","Dragger08 · VIII ярус")],"Dragger08","морфинг форма VIII")
    others(art,fs,entries,card,path)
    validate(entries)
    from registry import inventory,selected,motion_checks
    inventory(entries)
    for c,v in selected(entries,True):motion_checks(art,c,v)
    return entries,fs


def others(art,fs,entries,card,path):
    def archive(stem,desc="Статическая сборка стенда. Часть поз задаётся кодом сцены."):
        src=path("ARCH-"+stem)
        files=[model(src)]
        if stem in ("guard","mage","scout","post","landing","gate","comb","terraces","crown","buttress","talus"):
            sub=src.split("/Stand01/")[1]
            alt=sub.replace("people/","people/old_")
            files += [copy("Concept01/Этюд/"+sub,"Копия в Concept01","concept"),
                      copy("Models02/Этюд/"+alt,"Копия в Models02","fitting")]
            if sub.startswith("people/") or sub.startswith("props/"):
                files.append(master("Concept01/Blender/Miniatures.blend","Общая сцена миниатюр"))
        files.append(report(S+"90-review/RIGHTS.md","Происхождение архива"))
        return ver("stand01",files,desc,"ShiftI26 · архив сцены","archive")

    for i,stem,title in [(25,"hound","Гончая · архив Action01"),(26,"brute","Тяжёлая борзая · архив"),(27,"listener","Слушатель · архив")]:
        links={25:[(1,"Новая модель с отдельным скелетом.")],26:[(2,"Другая модель, проверка переноса.")],27:[(29,"Отдельный лист форм.")]}
        card(i,title,"Архив Action01",[archive(stem,"Части перемещает код показа Action01. В GLB нет готовой библиотеки клипов.")],"ARCH-"+stem,"подстановка",links=links[i])
    card(29,"Слушатели · лист форм","Слушатели",[ver("sheet",[illustration("Listeners01/Listeners.png"),poster("Listeners01/Scale.png","Лист масштаба"),report("Listeners01/README.md")],"Сравнение силуэтов из ранней художественной пробы.","Listeners01","concept",cover="art")],"Listeners01","формы рисунок",links=[(27,"Ранее использованный архивный экземпляр.")])
    for n,(stem,label) in enumerate([("radan","Радан"),("ruta","Рута"),("olesh","Олеш"),("tala","Тала"),("veya","Вея"),("sava","Сава")],30):
        card(n,label+" · Action01","Отряд Action01",[archive(stem)],"ARCH-"+stem,"искатель боец",kind="people")
    for n,(stem,title) in enumerate([("guard","Страж"),("scout","Разведчица"),("mage","Маг")],40):
        card(n,title+" · Две зарубки","Две зарубки",[archive(stem,"Первая миниатюра из Concept01."),ver("models02",
             [model("Models02/Этюд/people/"+stem+".glb"),master("Models02/Blender/Fitting.blend"),
              report("Models02/README.md")],"Фигура для примерки. В этюде проверяли силуэт на разных дистанциях.","Models02 · примерка")],
             "ARCH-"+stem+" "+stem,"миниатюра отряд",kind="people")
    for n,(race,title) in enumerate([("human","Человек"),("orc","Орк"),("saive","Сайвэ"),("tull","Тулл")]):
        for j,(sex,desc) in enumerate([("m","мужская"),("f","женская")]):
            base=race+"_"+sex
            root="Tripo03/"
            p2=base+"_p2"
            first="Models02/Этюд/people/"+race+("_f" if j else "")+".glb"
            drawing=viewset("Tripo01/PNG/"+base+"/")
            card(43+2*n+j,title+" · "+desc+" база","Фигуры для примерки",[
                ver("models02",[model(first),master("Models02/Blender/Fitting.blend"),
                    poster("Models02/Кадры Godot/"+("fit_f.png" if j else "fit.png"),"Группа мерок"),report("Models02/README.md")],
                    "Отдельная ранняя фигура. Нет общего скелета с последующими пробами.","Models02","archive"),
                ver("hd",[model("Tripo02/Models/"+base+"_hd.glb","Плотная модель"),
                    poster("Tripo02/Review/"+base+"_hd_front.png","Анфас HD"),report("Tripo02/README.md"),*drawing],
                    "Плотный геометрический ориентир в A-позе, без рига. "+TRIPO,"Tripo02 · HD","reference","external"),
                ver("p2",[model(root+"GLB/"+p2+".glb"),master(root+"Bodies_P2.blend","Общая сцена восьми тел"),
                    file("fbx","source","Исходник FBX",root+"Models/"+p2+".fbx"),
                    poster(root+"Frames/"+p2+"_portrait.png","Портрет в Godot"),file("front","image","В рост",root+"Frames/"+p2+"_front.png"),
                    file("side","image","В профиль",root+"Frames/"+p2+"_side.png"),report(root+"README.md"),*drawing],
                    "Самостоятельная база P2 по четырём видам. Нет скелета. Перед привязкой отдельно проверить стыки, кисти и ступни. "+TRIPO,
                    "Tripo03 · P2","study","external")],base+" "+p2,"мерка тело основа A-поза",kind="people")
    for i,name,code,parts in [(51,"Страж в стёганке","coat",["coat_hd","coat_hd_tex"]),
                             (52,"Стёганая куртка","jacket",["jacket_hd","jacket_hd_tex","jacket_full","jacket_full_baked","jacket_direct"]),
                             (53,"Походный ранец","pack",["pack_hd"])]:
        versions=[]
        for stem in parts:
            source="Tripo02/Models/"+stem+".glb"
            godot="Tripo02/Godot/"+stem+".glb"
            img="Tripo02/Frames/"+stem+"_front.png"
            files=[model(source)]
            if (art/godot).is_file():
                files=[model(godot,"Копия для Godot"),file("original","source","Первоначальный GLB",source)]
            if not (art/img).is_file():img="Tripo02/Review/"+stem+"_front.png"
            if (art/("Tripo02/Models/"+stem+".fbx")).is_file():files.append(file("fbx","source","FBX", "Tripo02/Models/"+stem+".fbx"))
            files.extend([poster(img),report("Tripo02/README.md"),*viewset("Tripo02/References/"+code+"/")])
            note={51:"Страж с одеждой, общая проверка палитры.",52:"Отдельная вещь. Перекраска и посадка требуют проверки на целевой фигуре.",53:"Изолированное снаряжение. Проверить посадку на спине."}[i]
            versions.append(ver(stem,files,note+" "+TRIPO,"Tripo02 · "+stem,"study","external"))
        card(i,name,"Походный комплект",versions,code+" "+" ".join(parts),"страж снаряжение ткань одежда","people" if i==51 else "gear")

    features=["Стык скалы с полом","Мокрая полоса берега","Осыпь со съёмным следом","Карниз под насест","Натёк","Обломанные сталагмиты","Низкий свес","Метровый куб"]
    for i,(tag,title) in enumerate(zip(["G01","G02","G03","G04","G05","G06","B01","M01"],features),60):
        ground=tag!="M01"
        p=path(tag) if ground else ST+"assets/stone01/M01.glb"
        folder=p.rsplit("/",1)[0]+"/"
        card(i,title,"Камень и проходы",[ver("stone01" if "stone01" in p else "stone02",
             [model(p),copy(STAND+"geology/"+tag+".glb"),master(folder+"Strata.blend","Исходная сцена камня"),report(S+"90-review/RESULT.md")],
             "Геометрия из этюда. В стенде камень окрашивается дополнительно." if ground else "Контроль осей и единицы длины. В сцене один метр.",state="study" if ground else "tested")],
             tag,"скала проход камень" if ground else "мерка масштаб","land" if ground else "prop",links=[(80,"Карта камня для стенда.")] if ground else [])
    for i,title in enumerate(["Ларь","Лежанка","Заграждение","Сигнализация"],1):
        tag=f"C{i:02d}"
        p=path(tag)
        folder=p.rsplit("/",1)[0]+"/"
        card(67+i,title,"Стоянка",[ver("v01",[model(p),master(p[:-3]+"blend"),
              poster(folder+"Overview.jpg","Обзор из мастерской"),copy(STAND+"camp/"+tag+".glb"),report(folder+"READY.md")],
             "Предмет проверялся в составе отдельной сцены стоянки.",state="study")],tag,"стоянка лагерь бивак","prop")
    for i,(stem,title) in enumerate([("landing","Настил"),("post","Столбик"),("buttress","Скальный выступ"),("comb","Гребень"),
            ("crown","Венец"),("gate","Каменные ворота"),("talus","Каменная осыпь"),("terraces","Террасы")],72):
        card(i,title+" · "+stem,"Две зарубки",[archive(stem,"Архив формы. В этом каталоге учтены также точные копии из прежних сцен.")],"ARCH-"+stem,stem,
             "prop" if i<74 else "land")
    for i,(slug,title) in enumerate([("rock_face_03","Скальная поверхность"),("gravelly_sand","Песок с гравием"),("rocky_trail","Каменистая тропа")],80):
        files=[file(k,"map",name,path("PH-"+slug+"_"+k+"_1k")) for k,name in [("diff","Цвет"),("nor_gl","Нормали OpenGL"),("rough","Шероховатость")]]
        if i==80:files.append(file("ao","map","Затенение",path("PH-rock_face_03_ao_1k")))
        files.append(report(S+"90-review/RIGHTS.md","Происхождение и условия"))
        card(i,title,"Камень и грунт",[ver("1k",files,"Условия относятся к исходным картам, отдельно от игры и снимков.","Poly Haven · "+slug,"reference","cc0",cover="diff")],slug,"текстура материал 1K","material")


def crosscheck(art,fs):
    evidence={}
    for folder in ("Dragger08","Tripo03"):
        for line in (art/folder/"SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines():
            sha,name=line.split("  ",1)
            evidence[folder+"/"+name.replace("\\","/")]=sha.lower()
    for r in readrows(art/(H+"90-review/manifest.csv")):
        evidence[H+r["file"]]=r["sha256"].lower()
    for r in readrows(art/(S+"90-review/ART-I-RIGHTS.csv"),";"):
        if r["SHA256"] and "#" not in r["Файл и версия"]:evidence[S+r["Файл и версия"]]=r["SHA256"].lower()
    checked=0
    for name,obj in fs.memo.items():
        if name in evidence:
            require(obj["sha256"]==evidence[name],"Расхождение с первоисточником "+name)
            checked+=1
    print("Сверены с ведомостями:",checked)


if __name__=="__main__":
    art,folder=(Path(x).resolve() for x in sys.argv[1:])
    require(not folder.exists(),"Нужна новая папка. Не пересоздавайте рабочий каталог.")
    cards,fs=seed(art)
    crosscheck(art,fs)
    for k,c in sorted(cards.items()):write_json(folder/(k+".json"),c,new=True)
    print("Карточки:",len(cards),"версии:",sum(len(c["versions"]) for c in cards.values()),"пути:",len(fs.memo))
