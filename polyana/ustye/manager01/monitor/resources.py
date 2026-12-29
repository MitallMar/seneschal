"""Read aggregates. No cleaner or billing commands are executed here."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3

MSK = timezone(timedelta(hours=3))


def read_only(path):
    if not path.is_file():
        raise FileNotFoundError()
    conn=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=1)
    conn.execute("PRAGMA query_only=ON")
    conn.execute("PRAGMA temp_store=MEMORY")
    return conn


def gigabytes(n):
    if n == 0:
        return "0 ГБ"
    if n < 10000000:
        return "<0,01 ГБ"
    return ("%.2f"%(n/1e9)).replace(".",",")+" ГБ"


def cleanup(path, now):
    t = now.timestamp()
    args = [t+i*86400 for i in range(4)]
    # Match the cleaner's stamp[2] field. Files being deleted are uncertain.
    with closing(read_only(path)) as db:
        records = db.execute("""
            SELECT CASE WHEN status='deleting' THEN 5 WHEN due<=? THEN 0
                 WHEN due<=? THEN 1 WHEN due<=? THEN 2 WHEN due<=? THEN 3 ELSE 4 END slot,
                 count(*),sum(json_extract(stamp,'$[2]')),
                 min(due),sum(CASE WHEN json_type(stamp,'$[2]')='integer'
                    AND json_extract(stamp,'$[2]')>=0
                    AND typeof(due) IN ('integer','real') THEN 1 ELSE 0 END)
            FROM files WHERE status IN ('pending','deleting') AND upper(substr(path,1,2))='C:'
            GROUP BY 1""",args).fetchall()
    slots=[0]*6
    count=0
    due=[]
    for slot, n, size, earliest, valid in records:
        if valid!=n:
            raise ValueError("Очередь содержит неполные данные")
        slots[slot]=size
        if slot<5:
            count+=n
            due.append(earliest)
    return dict(total=sum(slots[:5]),count=count,byTime=slots,
                labels=[gigabytes(i) for i in slots],totalLabel=gigabytes(sum(slots[:5])),
                first=datetime.fromtimestamp(min(due),MSK).strftime("%d.%m, %H:%M") if due else "")


def amount_text(value):
    return format(value, "f").rstrip("0").rstrip(".").replace(".",",") if value%1 else str(int(value))


def spending(meter, extras, people, now):
    # The local meter stores nano-USD per turn. Its thread tag is sha256(uuid)[:8].
    allowed={hashlib.sha256(uid.encode()).hexdigest()[:8] for uid,r in people.items()
             if r["role"] in ("review","reports","in_progress")}
    start=now.astimezone(MSK).replace(hour=0,minute=0,second=0,microsecond=0)
    left,right=int(start.timestamp()*1000),int((start+timedelta(days=1)).timestamp()*1000)
    costs=defaultdict(Decimal)
    partial=False
    unknown=False
    report=None
    rows=[]
    try:
        with closing(read_only(meter)) as db:
            rows=db.execute("""SELECT thread,json_extract(v.value,'$.nano'),
                json_extract(v.value,'$.partial'),json_extract(v.value,'$.route')
                FROM sessions s,json_each(s.data) v
                WHERE json_extract(v.value,'$.start')>=? AND json_extract(v.value,'$.start')<?""",
                (left,right)).fetchall()
        index=meter.with_name("index.html")
        if index.is_file():
            report=datetime.fromtimestamp(index.stat().st_mtime,MSK)
    except (OSError,sqlite3.Error):
        unknown=True
    unattributed=0
    for tag,nano,incomplete,route in rows:
        if tag not in allowed:
            unattributed+=1
            continue
        if not isinstance(nano,int) or nano<0 or (incomplete and not nano):
            partial=True
            continue
        costs[("DeepSeek","USD","оценка")]+=Decimal(nano)/1000000000
        partial|=bool(incomplete)
    # Optional project-only entries for other providers. One stable id per charge.
    extra_error=False
    if extras.is_file():
        try:
            external=json.loads(extras.read_text(encoding="utf-8-sig"),parse_float=Decimal)
            final={}
            if not isinstance(external,list):
                raise ValueError()
            for e in external:
                if not isinstance(e,dict) or not isinstance(e["id"],str) or not e["id"]:
                    raise ValueError()
                service,unit,kind=e["service"],e["unit"],e["kind"]
                if not all(isinstance(s,str) and s.strip() and s.isprintable() and len(s)<=48 for s in (service,unit)):
                    raise ValueError()
                if kind not in ("expense","estimate","credit") or service.strip().casefold() in ("deepseek","sail","modelrun"):
                    raise ValueError()
                at=datetime.fromisoformat(e["at"])
                if at.tzinfo is None:
                    raise ValueError()
                v=Decimal(str(e["amount"]))
                if not v.is_finite() or v<0 or v>10**12 or v.as_tuple().exponent < -12:
                    raise ValueError()
                key=(service,e["id"])
                if key in final and final[key][0]!="estimate" and kind=="estimate":
                    continue
                final[key]=(kind,unit,v,at)
            for (srv,_),(kind,unit,v,at) in final.items():
                if start<=at<start+timedelta(days=1):
                    costs[(srv,unit,{"expense":"списано","estimate":"оценка","credit":"кредиты"}[kind])]+=v
        except (ValueError,TypeError,KeyError,OSError,ArithmeticError):
            extra_error=True
    lines=[f"{srv} · {amount_text(n)} {unit} ({kind})" for (srv,unit,kind),n in sorted(costs.items())]
    flags=[]
    if unknown:
        flags.append("DeepSeek недоступен")
    elif report is None:
        flags.append("время сверки DeepSeek неизвестно")
    else:
        flags.append("DeepSeek на "+report.strftime("%d.%m, %H:%M"))
    if partial:
        flags.append("неполная оценка")
    if unattributed:
        flags.append("есть вызовы вне подтверждённой выборки")
    if extra_error:
        flags.append("ошибка в записях других сервисов")
    elif not extras.is_file():
        flags.append("другие сервисы не подключены")
    else:
        flags.append("другие сервисы по внесённым записям")
    empty="Нет данных" if unknown or partial or extra_error or not report or report<start else "Нет записей"
    label=empty
    if costs:
        (_,unit,kind),n=sorted(costs.items())[0]
        label=("≈ " if kind=="оценка" else "")+amount_text(n)+" "+unit
        if len(costs)>1:
            label+=" + ещё "+str(len(costs)-1)
    return dict(label=label,lines=lines,note=" · ".join(flags))


def collect(root, source, now, people):
    disk=queue=paid=None
    try:
        data=shutil.disk_usage("C:/")
        disk=dict(free=data.free,total=data.total,label=gigabytes(data.free),size=gigabytes(data.total))
    except OSError:
        pass
    try:
        queue=cleanup(root/".cleaner-local/queue.sqlite",now)
    except (OSError,sqlite3.Error,ValueError,TypeError,OverflowError):
        pass
    try:
        paid=spending(Path("C:/Polyana/Tools/Seneschal/DeepSeek/stats/meter.sqlite"),
                      source/"Расходы.json",people,now)
    except (OSError,sqlite3.Error,ValueError,TypeError,OverflowError):
        pass
    return dict(disk=disk,queue=queue,paid=paid)


def describe(stats):
    disk,q,p=stats["disk"],stats["queue"],stats["paid"]
    lines=["Свободно на C: "+(disk["label"] if disk else "нет данных")+"."]
    if q is None:
        lines.append("Очередь на C: нет данных.")
    else:
        due,a,b,c,after,processing=q["labels"]
        lines.append(f"В очереди на C: {q['totalLabel']}. Срок уже наступил — {due}.")
        lines.append(f"Следующие 24 ч — {a}, 24–48 ч — {b}, 48–72 ч — {c}.")
        if q["byTime"][4]:
            lines.append("Позже 72 ч — "+after+".")
        if q["byTime"][5]:
            lines.append("В обработке отдельно — "+processing+".")
    if p is None:
        lines.append("Расходы за сегодня — нет данных.")
    else:
        values=", ".join(p["lines"]) or p["label"].lower()
        lines.append("Расходы за сегодня — "+values+". "+p["note"]+".")
    return lines
