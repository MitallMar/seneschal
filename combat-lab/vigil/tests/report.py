"""Read complete journeys. All means include retreats, casualties and failed trips."""
import csv
import json
from pathlib import Path
from statistics import mean, median, quantiles
import argparse

SITES=("Ниша","Развилка","Кладка")
PLANS=("6","5+1","4+2","3+2+1")
MODES={
    "live":"Обычные условия","transit":"Маршрут без реакций","equal":"Шум шести",
    "fixed":"Без бродячих","none":"Без угроз","bad":"Посты у жилы","reverse":"Спиной к подходам",
    "vision":"Обычная дальность обзора","off_duty":"На рубеже без дежурства",
    "fixed_guard":"Без автоматической смены","rookie":"Все новички","flag":"Флажок",
    "sensitive":"Пауза и на шорох","low":"Нижняя дорога","dark":"Без фонаря",
    "recon":"Выслать Миру","switch":"После доклада сменить цель",
    "auto":"Приказ укрываться","attack":"Приказ вступать в бой",
    "stand_ground":"Дозорный остаётся на месте","old_posts":"Посты до переноса",
    "withdraw":"При потерях отходить",
}

def read(folder):
    data=[json.loads(line) for line in (folder/"all.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len({(i["seed"],i["site"],i["mode"],i["plan"]) for i in data})==len(data)
    assert all(not i["stalled"] and not i["expiry"] for i in data)
    return data

def pick(rows,mode="live",site=None,plan=None,seed=None):
    return [i for i in rows if i["mode"]==mode and (site is None or i["site"]==site)
            and (plan is None or i["plan"]==plan) and (seed is None or i["seed"] in seed)]

def avg(g,key,f=1.):
    return mean(i[key] for i in g)*f

def percent(n,total):
    return 100.*n/total if total else None

def num(x,prec=1):
    if x is None:return "—"
    if isinstance(x,str):return x
    return (("%."+str(prec)+"f")%x).replace(".",",")

def spread(xs):
    if not xs:return "—"
    return " / ".join(num(v) for v in (min(xs),median(xs),max(xs)))

def label(s,p):
    return SITES[s]+" · "+PLANS[p]

def pool(g,key):
    return [v for i in g for v in i[key]]

def part(g,key):
    return percent(sum(i[key]>0 for i in g),len(g))

def speed(row):
    return row["delivered"]*3.6/row["seconds"]

def rollup(g):
    assert g
    leads=pool(g,"leads")
    buffers=pool(g,"buffers")
    a={k:round(avg(g,k),4) for k in ("encounters","skirmishes","meet","battles","ambush","wounds",
        "downs","lost","harm","aid","alerts","reports","false","auto","field_pauses","commands",
        "dug","dropped","delivered","seconds","work_time","hand_time","post_time","delay","breaks",
        "slept","signals_lost","scout_first","guards_first","marks","rotations","automatic_dodges",
        "automatic_restarts","rallies","flanks","night_attacks","road_attacks","recon_reports","recon_marks")}
    out={"n":len(g),"returned":sum(i["returned"] for i in g),
         "kg_h":round(mean(map(speed,g)),4),"min_g":min(i["delivered"] for i in g),
         "median_g":median(i["delivered"] for i in g),"max_g":max(i["delivered"] for i in g),
         "lead_mean":mean(leads) if leads else None,"lead_median":median(leads) if leads else None,
         "lead_n":len(leads),"buffer_mean":mean(buffers) if buffers else None,
         "buffer_median":median(buffers) if buffers else None,"buffer_n":len(buffers),
         "unfought_pct":percent(sum(i["avoided"] for i in g),sum(i["meet"] for i in g)),
         "timely_pct":percent(sum(v>=8 for v in leads),len(leads)),
         "quiet":sum(i["encounters"]==0 for i in g),
         "changed_site":sum(i["site"]!=i["final_site"] for i in g)}
    return {**out,**a}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--main",default="field-final")
    parser.add_argument("--archive", type=Path, help="Root of the four historical all.jsonl files, if different from out.")
    parser.add_argument("--factors",help="Optional additional same-build matrix. Otherwise use the two completed positioning experiments.")
    parser.add_argument("--dest",default="RESULTS.md")
    args=parser.parse_args()
    base=read(args.out/args.main)
    more=read(args.out/args.factors) if args.factors else []
    archive=args.archive or args.out
    study_b=read(archive/"field-b")
    study_c=read(archive/"field-c")
    stand=read(archive/"campaign")
    other=read(archive/"factors")
    seeds=sorted({i["seed"] for i in base})
    subset=sorted({i["seed"] for i in more})
    assert set(subset)<=set(seeds)
    assert len(base)==len(seeds)*60 and len(stand)==1728 and len(other)==960 and len(study_b)==288 and len(study_c)==96
    detail=[]
    for src in (base,more):
        for m,s,p in sorted({(x["mode"],x["site"],x["plan"]) for x in src}):
            group=pick(src,m,s,p)
            assert all(i["meet"]==i["battles"]+i["avoided"] for i in group)
            detail.append({"mode":m,"site":s,"plan":p,**rollup(group)})
    with (args.out/"field-summary.csv").open("w",encoding="utf-8-sig",newline="") as file:
        w=csv.DictWriter(file,fieldnames=detail[0].keys())
        w.writeheader()
        w.writerows(detail)
    for site in range(3):
        for seed in seeds:
            g=pick(base,"transit",site,seed=[seed])
            assert len(g)==4 and len(set(i["paths"] for i in g))==1 and g[0]["paths"]!=0
    doc=[]
    add=doc.append
    def line(*cols):
        add("| "+" | ".join(str(c) if isinstance(c,(int,str)) else num(c) for c in cols)+" |")
    def table(*cols):
        add("")
        line(*cols)
        line("---",*(["---:"]*(len(cols)-1)))
    def units():
        for s in range(3):
            for p in range(4):
                yield s,p,pick(base,"live",s,p)
    add("# Караул у Развилки · результаты серий")
    add("")
    add(f"В основной серии {len(base)} походов. Для выбора позиций использованы две более ранние серии из {len(study_b)} и {len(study_c)} проходов. В плоской лаборатории {len(stand)} и {len(other)}. "
        f"Зёрна движения от {seeds[0]} до {seeds[-1]} с шагом 113. Рельеф Cavern14 постоянный, зерно 3417. "
        f"В каждой строке основной таблицы число походов равно {len(seeds)}. В ранних проверках постов использованы первые 12 зёрен. "
        "Состав указан числом работников, часовых и дозорных при начале смены. Ранения, потери, вызовы на помощь и смена караула могут его изменить.")
    add("")
    add("## Возврат и цена поручений")
    add("")
    add("В среднем за попытку, включая гибель и возврат без груза. Время в пути, бой, перерывы, ожидание и сон вошли в знаменатель кг/ч. Простой здесь означает минуты укрытия, боя и работы без активной кирки. Часы труда и караула даны в человеко-часах. Отдельно указано число походов без единого сближения в 32 м.")
    table("Место и состав","Без контакта","Вернулись","Добыто, кг","Доставлено, кг","Мин. / медиана / макс., кг","кг/ч","Часы труда","Часы поста","Простой, мин","Приказы","Автопаузы")
    for s,p,g in units():
        r=rollup(g)
        line(label(s,p),r["quiet"],r["returned"],r["dug"]/1000,r["delivered"]/1000,
             spread([j["delivered"]/1000 for j in g]),num(r["kg_h"],2),r["hand_time"]/3600,
             r["post_time"]/3600,r["delay"]/60,r["commands"],r["auto"])
    add("")
    add("## Контакты и последствия")
    add("")
    add("Встречи и схватки групп считаются отдельно. В пределах одной стаи новые сближения или вступления в бой с промежутком до 120 с объединяются. Единица для внезапности и избегания меньше — эпизод отдельного существа. Сближение входит в счёт с 32 м, также при открытии огня. Без боя означает долю таких эпизодов без обмена ударами. Внезапность — до первого боевого действия с уже агрессивным существом прошло менее 8 с после предупреждения или его не было. Фора дана по всем вступлениям в бой, включая нули. Значения по людям — среднее за поход.")
    table("Место и состав","Встреч","Схваток","Внезапных","Походы с внезапностью, %","Без боя, %","Фора сред. / мед., с","Ранены","Падения","Подняты","Потери","Ночью / в пути¹")
    for s,p,g in units():
        r=rollup(g)
        line(label(s,p),r["encounters"],r["skirmishes"],r["ambush"],part(g,"ambush"),r["unfought_pct"],
             num(r["lead_mean"])+" / "+num(r["lead_median"]),r["wounds"],r["downs"],r["aid"],num(r["lost"],2),
             num(r["night_attacks"])+" / "+num(r["road_attacks"]))
    add("")
    add("¹ Число вступлений в бой отдельных существ на ночлеге и на переходах в обе стороны. Один поход может содержать несколько. Ранение человека учитывается один раз, падение и спасение могут повторяться.")
    add("")
    add("## Одинаковое движение, шум и постоянные угрозы")
    add("")
    add("В проходном контроле существа не реагируют на артель. Капитан не вмешивается. "
        f"Совпали все {len(seeds)*3} набора отпечатков путей, состояний, следов и причин на 28 800 с для четырёх вариантов. "
        "Приведена фора до пересечения рабочей зоны в 18 м во время работы или стоянки. Ноль включает проход без предупреждения. Число пересечений может различаться на границах фаз и эпизодов. Другие столбцы — самостоятельные включения реакций, сравнения шума, бродячих групп и полного отсутствия угроз.")
    table("Место и состав","Проходы","Фора сред. / мед., с","≥ 8 с, %","Шум 6 / свой, схватки","Шум 6 / свой, кг","Стационарные, схватки","Стационарные / пусто, кг")
    for s,p,g in units():
        b=pool(pick(base,"transit",s,p),"buffers")
        eq=pick(base,"equal",s,p)
        fixed=pick(base,"fixed",s,p)
        none=pick(base,"none",s,p)
        def pair(k,a,b,f=1.):
            return num(avg(a,k,f))+" / "+num(avg(b,k,f))
        line(label(s,p),len(b),num(mean(b) if b else None)+" / "+num(median(b) if b else None),
            percent(sum(i>=8 for i in b),len(b)),pair("skirmishes",eq,g),pair("delivered",eq,g,.001),
            avg(fixed,"skirmishes"),pair("delivered",fixed,none,.001))
    add("")
    add("## Выбор постов и действия разведчика")
    add("")
    add("Контроли ранних сборок. В каждой паре менялся один фактор в пределах одной версии. Серия Б дала повод заменить посты у кладки. Серия В проверила замену. Вариант «На месте» оставляет дозорного на маршруте вместо отхода к товарищам при опасности. Вариант «Обычный обзор» убирает прибавку дежурного к наблюдению и слуху, но сохраняет его место и занятые руки. Позднее исправлены движение с грузом и совпадение сигналов, поэтому сравнивать строки этих опытов напрямую с чистовой серией не следует.")
    table("Место и состав","Изменение","Доставлено до / после, кг","Ранены до / после","Потери до / после","Схватки до / после","Паузы до / после")
    def compare(ref,test,keys):
        assert len(ref)==len(test) and {i["seed"] for i in ref}=={i["seed"] for i in test}
        return [num(avg(ref,k,scale),2)+" / "+num(avg(test,k,scale),2) for k,scale in keys]
    for s,src,variant,base_mode,plan,title in [
            (1,study_b,"reverse","live",2,"Б · Повернуть посты спиной"),
            (1,study_b,"bad","live",2,"Б · Перенести к шахтёрам"),
            (1,study_b,"vision","live",2,"Б · Обычный обзор"),
            (1,study_b,"stand_ground","live",3,"Б · На месте"),
            (2,study_b,"reverse","live",2,"Б · Развернуть старые посты"),
            (2,study_c,"live","old_posts",2,"В · Перенести к проходам"),
            (2,study_c,"reverse","live",2,"В · Развернуть новые посты"),
            (2,study_c,"bad","live",2,"В · Перенести к шахтёрам"),
            (2,study_c,"recon","live",2,"В · Отправить Миру до выхода")]:
        line(label(s,plan),title,*compare(pick(src,base_mode,s,plan),pick(src,variant,s,plan),
             (("delivered",.001),("wounds",1),("lost",1),("skirmishes",1),("auto",1))))
    add("")
    add("## Остальные одиночные факторы на плоском стенде")
    add("")
    add("Для каждого фактора указаны 16 одинаковых зёрен на Развилке, состав 4+2. У каждого контроля свой парный базовый проход из основной серии стенда. Измеряется влияние решения на схеме. Количественный перенос в трёхмерную игру требует самостоятельной проверки.")
    table("Условие","Доставлено, кг","Ранены","Потери","Бои","Распоряжения","Автопаузы","Ложные тревоги")
    for mode,title in (("live","Базовый"),("poor","Неудачные позиции"),("reverse","Отвернуться"),("vision","Обычный обзор"),
                       ("no_swap","Караул без смены"),("recon","Предварительная разведка"),("low","Нижняя дорога"),
                       ("rookie","Без ветеранов"),("flag","Флажок"),("dark","Без светильника"),("sensitive","Реагировать на шорох"),
                       ("quiet_order","Приказ укрываться"),("attack_order","Приказ дать бой")):
        subset2=sorted({i["seed"] for i in other})
        g=pick(stand if mode=="live" else other,mode,1,2,subset2)
        assert len(g)==16
        line(title,*[num(avg(g,k,scale),2) for k,scale in (("delivered",.001),("wounds",1),("lost",1),("battles",1),("commands",1),("auto",1),("false",1))])
    if more:
        add("")
        add("## Дополнительные факторы в чистовой версии")
        add("")
        table("Изменение","Место","Доставлено, кг","Ранены","Потери","Схватки","Паузы")
        for mode in sorted({i["mode"] for i in more}):
            plan=3 if mode=="stand_ground" else 2
            for site in [0,1,2]:
                test=pick(more,mode,site,plan)
                ref=pick(more,"recon",site,plan) if mode=="switch" else pick(base,"live",site,plan,subset)
                if test:line(MODES.get(mode,mode),label(site,plan),*compare(ref,test,(("delivered",.001),("wounds",1),("lost",1),("skirmishes",1),("auto",1))))
    add("")

    add("## Сопоставление с плоской пробой")
    add("")
    add("Маршруты и поведение в двух проектах различаются. Сравнение по зёрнам и составам описательное. На плоском стенде стая была одним субъектом. В 3D три борзые действуют по отдельности. Числа боёв не вычитаются друг из друга.")
    table("Место и состав","Груз стенд / 3D, кг","Ранены стенд / 3D","Потери стенд / 3D","Паузы стенд / 3D")
    for s,p,g in units():
        f=pick(stand,"live",s,p,seeds)
        assert len(f)==len(g)
        line(label(s,p),*[num(avg(f,k,scale),2)+" / "+num(avg(g,k,scale),2) for k,scale in
                           (("delivered",.001),("wounds",1),("lost",1),("auto",1))])
    add("")
    add("## Разброс и повторная проверка")
    add("")
    add("Число походов, в которых состав дал наибольший вес на выходе. При равном максимуме засчитан каждый такой вариант. Первые 12 зёрен использовались при поиске расположения постов. Последние 8 добавлены после этого выбора. Эта проверка на другой выборке относится к данному участку.")
    table("Место и состав","Первые 12","Последние 8","Вся серия","Автопаузы мин. / мед. / макс.","Выход за последние 8, кг")
    for s,p,g in units():
        best={z:max(j["delivered"] for j in pick(base,"live",s,seed=[z])) for z in seeds}
        wins=[j["seed"] for j in g if j["delivered"]==best[j["seed"]]]
        line(label(s,p),len(set(wins)&set(seeds[:12])),len(set(wins)&set(seeds[-8:])),len(wins),
             spread([i["auto"] for i in g]),avg([i for i in g if i["seed"] in seeds[-8:]],"delivered",.001))
    add("")
    add("## Нагрузка")
    add("")
    add("Время расчёта похода по показаниям Godot при трёх одновременно запущенных процессах. Время импорта, построения общей местности, записи JSON и отрисовки исключено. Процентили рассчитаны методом включения крайних значений.")
    table("Серия","Походов","Медиана, мс","95-й процентиль, мс","Максимум, мс")
    for title,g in (("3D · основные",base),("3D · проба Б",study_b),("3D · проба В",study_c),("Стенд · основные",stand),("Стенд · факторы",other)):
        v=[i["ms"] for i in g]
        line(title,len(g),round(median(v)),round(quantiles(v,n=20,method="inclusive")[18]),max(v))
    (args.out/args.dest).write_text("\n".join(doc)+"\n",encoding="utf-8")
    print("summary",len(detail),"groups",len(base)+len(more),"3D trips",len(stand)+len(other),"lab trips")

if __name__=="__main__":
    main()
