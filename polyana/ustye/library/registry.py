"""Small, append-only asset records. Files remain in the art tree."""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sqlite3
import stat
import tempfile
import unicodedata
from models import fingerprint, inspect_glb, require
import struct

HERE = Path(__file__).resolve().parent
DEFAULT_ART = Path("C:/Polyana/Dolya/art")
DEFAULT_CATALOG = HERE/"catalog"
ID = re.compile(r"DI-[0-9]{4,8}\Z")
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,62}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
KINDS = {"creature":"Существа","people":"Персонажи","gear":"Снаряжение",
         "land":"Окружение","prop":"Предметы","material":"Материалы","illustration":"Иллюстрации"}
STATE = {"tested":"Проверено на стенде","transfer":"Проба переноса","study":"Этюд",
         "concept":"Только рисунок","archive":"Архив","reference":"Референс"}
RIGHTS = {"review":"Права требуют проверки","external":"Проверить условия сервиса",
          "cc0":"CC0 для данного материала","restricted":"Только для исследования"}
ROLES = {"model":"Модель","rig":"Управление","master":"Мастер","motion":"Путь и события",
         "source":"Исходник","reference":"Рисунок","map":"Карта","movie":"Видео",
         "image":"Кадр","anchors":"Опоры","report":"Проверка","package":"Комплект",
         "profile":"Профиль","material":"Материал","copy":"Сверенная копия"}
EXT = {".glb",".blend",".png",".jpg",".jpeg",".webp",".fbx",".json",".csv",".md",".mp4",".zip",".txt",".tres",".gdshader",".sculta"}
CARD_FIELDS = {"schema","id","title","family","kind","aliases","tags","links","current","versions"}
VERSION_FIELDS = {"rev","state","rights","origin","note","primary","poster","files","fingerprint"}
FILE_FIELDS = {"slot","role","label","path","sha256","bytes","model"}
class Issue(ValueError):
    pass


def norm(s):
    return unicodedata.normalize("NFC",s).casefold().replace("ё","е")


def check_text(s):
    require(isinstance(s,str) and 0<len(s.strip())<=1800 and not any(ord(c)<32 for c in s), "Пустая строка или управляющий символ")
    require(not re.search(r"(?i)codex://|chatgpt\.com/|[a-z]:[/\\]|[/\\]users[/\\]|https?://",s), "В карточке нужны проектные названия и относительные пути")
    return s


def rel(name):
    check_text(name)
    p=PurePosixPath(name)
    require(not PureWindowsPath(name).anchor and not p.is_absolute() and p.parts and name==p.as_posix()
            and not any(c in name for c in '\\:*?"<>|') and all(not x.startswith(".") and x==x.rstrip(". ")
            and not PureWindowsPath(x).is_reserved() for x in p.parts), "Недопустимый путь "+name)
    require(p.suffix.lower() in EXT, "Неизвестный тип файла "+name)
    return p


def local_file(art, name):
    path=art
    for part in rel(name).parts:
        path=path/part
        st=path.lstat()
        require(not stat.S_ISLNK(st.st_mode) and not getattr(st,"st_file_attributes",0)&1024,
                "Запрещён переход по ссылке "+name)
    require(stat.S_ISREG(st.st_mode) and st.st_size>0 and path.resolve(strict=True).is_relative_to(art), "Нет обычного файла "+name)
    return path


def pending(art):
    # The local queue is optional on another PC. Never put its paths in published records.
    root=Path.home()/"Documents/ChatGPT/Сенешаль/.cleaner-local/queue.sqlite"
    if not root.is_file() or not art.is_relative_to(Path("C:/Polyana/Dolya")):
        return set()
    db=sqlite3.connect(root.as_uri()+"?mode=ro",uri=True,timeout=10)
    try:
        targets=db.execute("select path from files where status in ('pending','deleting')")
        return {Path(p).relative_to(art).as_posix().casefold() for p, in targets if Path(p).is_relative_to(art)}
    finally:
        db.close()


def load_json(path):
    def pairs(xs):
        d=dict(xs)
        require(len(xs)==len(d),"Повтор ключа в JSON "+str(path))
        return d
    return json.loads(path.read_text(encoding="utf-8-sig"),object_pairs_hook=pairs)


def write_json(path, data, *, new=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    if new:
        with path.open("xb") as f:f.write(raw)
    else:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,suffix=".pending") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name,path)


def version_hash(key,v):
    return fingerprint([key,{k:x for k,x in v.items() if k!="fingerprint"}])


def version(c,key=None):
    k=key or c["current"]
    for v in c["versions"]:
        if v["rev"]==k:return v
    raise Issue(f"{c['id']} • нет версии {k}")


def slot(v,key=None):
    k=key or v["primary"]
    for f in v["files"]:
        if f["slot"]==k:return f
    raise Issue("Не найден файл "+k)


def classify(a,b):
    if not a or not b:return "no_model"
    if len(a.get("rigs",[]))!=1 or len(b.get("rigs",[]))!=1:return "no_pair"
    x,y=a["rigs"][0],b["rigs"][0]
    if not x["unique"] or not y["unique"]:return "ambiguous"
    if x["layout"]!=y["layout"]:return "different"
    return "same_bind" if x["bind"]==y["bind"] else "remap"


def validate(cards):
    known={}
    for c in cards.values():
        require(set(c)-{"preliminary"}==CARD_FIELDS and c["schema"]==1 and ID.fullmatch(c["id"]), "Неверная карточка "+str(c.get("id")))
        id=c["id"]
        require(c["kind"] in KINDS and isinstance(c["versions"],list) and c["versions"],id+" • категория или список версий")
        check_text(c["title"])
        check_text(c["family"])
        for col in ["aliases","tags","links"]:
            require(isinstance(c[col],list),id+" • ожидается список "+col)
        for t in c["tags"]:check_text(t)
        for a in [id,*c["aliases"]]:
            key=norm(check_text(a))
            require(key not in known and not any(c in a for c in "@#:/"),"Повтор или неоднозначность кода "+a)
            known[key]=id
        refs=set()
        for v in c["versions"]:
            require(set(v)==VERSION_FIELDS and KEY.fullmatch(v["rev"]) and norm(v["rev"]) not in refs,id+" • версия")
            refs.add(norm(v["rev"]))
            for prop in ("note","origin"):check_text(v[prop])
            require(v["state"] in STATE and v["rights"] in RIGHTS and v["files"],id+" • статус")
            ids=set()
            paths=set()
            for f in v["files"]:
                require(set(f)<=FILE_FIELDS and f["role"] in ROLES and KEY.fullmatch(f["slot"]),id+" • роль или код файла")
                require(norm(f["slot"]) not in ids and f["path"].casefold() not in paths,id+" • повтор файла или слота")
                ids.add(norm(f["slot"]))
                paths.add(f["path"].casefold())
                check_text(f["label"])
                ext=rel(f["path"]).suffix.lower()
                require(HEX.fullmatch(f["sha256"]) and type(f["bytes"]) is int and f["bytes"]>0,id+" • нет SHA-256 или размера")
                require((ext==".glb")==("model" in f) and (f["role"]!="model" or ext==".glb"),id+" • не описана модель")
                if "model" in f:
                    m=f["model"]
                    require(m["triangles"]>0 and isinstance(m["clips"],dict),id+" • данные модели")
                    for name,clip in m["clips"].items():
                        check_text(name)
                        require(HEX.fullmatch(clip["digest"]) and math.isfinite(clip["seconds"]),id+" • дорожки")
            main=slot(v)
            require(main["role"] in ("model","reference","map","image","material","source"),id+" • назначение основного файла")
            if v["state"]=="concept":require(not any("model" in f for f in v["files"]),id+" • рисунок и модель в одной версии")
            if v["poster"]:
                require(Path(slot(v,v["poster"])["path"]).suffix.lower() in {".jpg",".jpeg",".png",".webp"},id+" • превью")
            if v["state"] in ("tested","transfer"):
                require(any(f["role"] in ("report","profile") for f in v["files"]),id+" • нет основания проверки")
            require(v["fingerprint"]==version_hash(id,v),id+" • изменён состав "+v["rev"])
        version(c)
        if "preliminary" in c:
            require(any(v["rev"]==c["preliminary"] for v in c["versions"]),
                    id+" • нет указанной предварительно одобренной версии")
    for c in cards.values():
        for link in c["links"]:
            require(set(link)=={"to","note"} and link["to"] in cards and link["to"]!=c["id"],c["id"]+" • битая связь")
            check_text(link["note"])
    return cards


def read_catalog(folder=DEFAULT_CATALOG):
    items={}
    require(folder.is_dir(),"Не найден каталог карточек")
    for p in sorted(folder.glob("*.json")):
        c=load_json(p)
        require(p.stem==c["id"] and c["id"] not in items,"ID и имя файла различаются "+p.name)
        items[c["id"]]=c
    validate(items)
    inventory(items)
    return items


def resolve(cards,ref):
    alias,sep,rev=ref.partition("@")
    require(not sep or bool(rev),"Пустая версия")
    for c in cards.values():
        if norm(alias) in {norm(x) for x in [c["id"],*c["aliases"]]}:
            if rev:rev=next((v["rev"] for v in c["versions"] if norm(v["rev"])==norm(rev)),rev)
            return c,version(c,rev)
    raise Issue("Нет кода "+alias)


def selected(cards,history=False):
    for c in cards.values():
        for v in (c["versions"] if history else [version(c)]):
            yield c,v


def stage_label(c,v):
    # Author review belongs to one revision and is independent of the current pointer.
    return STATE[v["state"]]+(" · Предварительно одобрено" if c.get("preliminary")==v["rev"] else "")


def terms(c,v):
    m=slot(v).get("model",{})
    return norm(" ".join([c["id"],c["title"],c["family"],KINDS[c["kind"]],c["kind"],*c["tags"],*c["aliases"],
             v["rev"],v["origin"],v["note"],stage_label(c,v),RIGHTS[v["rights"]],*m.get("clips",{}),
             urlkey(c,v),*(urlkey(c,v)+"#"+k+" "+x["digest"] for k,x in m.get("clips",{}).items()),
             *(f["slot"]+" "+f["label"]+" "+urlkey(c,v)+"/"+f["slot"]+" "+f["path"]+" "+f["sha256"] for f in v["files"])]))


def identity(p):
    s=p.stat()
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns


class Files:
    def __init__(self,art):
        self.art=Path(art).resolve(strict=True)
        self.blocked=pending(self.art)
        self.memo={}

    def describe(self,name):
        require(name.casefold() not in self.blocked, "В очереди Уборщика "+name)
        if name in self.memo:return self.memo[name]
        p=local_file(self.art,name)
        stamp=identity(p)
        with p.open("rb") as f:
            data={"bytes":stamp[2],"sha256":hashlib.file_digest(f,"sha256").hexdigest()}
        if p.suffix.lower()==".glb":data["model"]=inspect_glb(p)
        require(identity(p)==stamp,"Файл изменился во время проверки "+name)
        self.memo[name]=data
        return data

    def freeze(self,id,draft):
        require(set(draft)==VERSION_FIELDS-{"fingerprint"},id+" • поля новой версии")
        files=[]
        for item in draft["files"]:
            require(set(item)=={"slot","label","path","role"}, "В описании файла нужны slot, label, path, role")
            files.append({**item,**self.describe(item["path"])})
        v={**draft,"files":files}
        return {**v,"fingerprint":version_hash(id,v)}

    def audit(self,subset):
        errors=[]
        for c,v in subset:
            label=f"{c['id']}@{v['rev']}"
            for f in v["files"]:
                try:
                    actual=self.describe(f["path"])
                    require(actual["sha256"]==f["sha256"] and actual["bytes"]==f["bytes"],"SHA-256 или размер изменились")
                    require(f.get("model")==actual.get("model"),"Метаданные GLB разошлись")
                except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,struct.error) as e:
                    errors.append(f"{label}/{f['slot']} {f['path']} • {e}")
        return errors


def next_id(cards):
    return "DI-%04d"%(max((int(x[3:]) for x in cards),default=0)+1)


def admit(folder,art,draft,apply=False):
    """Append one version. A lock serializes IDs/current changes between local writers."""
    require(isinstance(draft,dict) and (draft['id']=='auto' or ID.fullmatch(draft['id'])), 'Неверный ID')
    folder.mkdir(parents=True,exist_ok=True)
    lock=folder/".write.lock"
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        cards=read_catalog(folder)
        if draft["id"]=="auto":
            draft={**draft,"id":next_id(cards)}
        key=draft["id"]
        target=folder/(key+".json")
        old=cards.get(key)
        new_v=Files(art).freeze(key,draft["version"])
        if old:
            require(set(draft)=={"id","version"},"Для существующего ID нужны id и version")
            c={**old,"versions":[*old["versions"],new_v]}
            previous={f["path"].casefold():f["sha256"] for v in old["versions"] for f in v["files"]}
            for item in new_v["files"]:
                require(previous.get(item["path"].casefold(),item["sha256"])==item["sha256"],"Не перезаписывайте старый путь "+item["path"])
        else:
            require(set(draft)==(CARD_FIELDS-{"schema","current","versions"})|{"version"},"Поля новой карточки не соответствуют образцу")
            c={k:v for k,v in draft.items() if k!="version"}
            c.update(schema=1,current=new_v["rev"],versions=[new_v])
        cards[key]=c
        validate(cards)
        inventory(cards)
        motion_checks(Path(art).resolve(),c,new_v)
        if apply:write_json(target,c)
        return c,new_v
    finally:
        lock.unlink()


def urlkey(c,v):
    return c["id"]+"@"+v["rev"]


def compare(pair1,pair2):
    a,b=(slot(v).get("model",{}) for c,v in (pair1,pair2))
    x,y=a.get("clips",{}),b.get("clips",{})
    same=set(x)&set(y)
    return dict(first=urlkey(*pair1),second=urlkey(*pair2),rig=classify(a,b),
                identical=sorted(k for k in same if x[k]["digest"]==y[k]["digest"]),
                same_name_only=sorted(k for k in same if x[k]["digest"]!=y[k]["digest"]),
                only_first=sorted(set(x)-same),only_second=sorted(set(y)-same))


def inventory(cards):
    paths={}
    owners={}
    for c,v in selected(cards,True):
        for f in v["files"]:
            k=f["path"].casefold()
            if k in paths:
                require((paths[k]["path"],paths[k]["sha256"],paths[k]["bytes"])==(f["path"],f["sha256"],f["bytes"]),
                        "Разные данные у общего пути "+f["path"])
            else:
                paths[k]=f
            owners.setdefault(k,[]).append(urlkey(c,v)+"/"+f["slot"])
    hashes={}
    for k,item in paths.items():
        hashes.setdefault(item["sha256"],[]).append({"path":item["path"],"bytes":item["bytes"],"used":owners[k]})
    return hashes


def summary(cards):
    idx=inventory(cards)
    models=[slot(v)["model"] for c,v in selected(cards) if "model" in slot(v)]
    return dict(cards=len(cards),versions=sum(len(c["versions"]) for c in cards.values()),
        primary_glb=len(models),animated=sum(bool(m["clips"]) for m in models),
        clips=sum(len(m["clips"]) for m in models),
        paths=sum(len(v) for v in idx.values()),unique_files=len(idx),same_bytes=sum(len(v)>1 for v in idx.values()),
        glb_hashes=sum(p[0]["path"].lower().endswith(".glb") for p in idx.values()),
        unique_bytes=sum(v[0]["bytes"] for v in idx.values()))


def motion_checks(art,c,v):
    model=slot(v).get("model")
    for item in v["files"]:
        if item["role"]=="copy":
            require(item["sha256"]==slot(v)["sha256"],"Копия не совпадает с основным файлом")
        if item["role"]=="profile":
            spec=load_json(local_file(art,item["path"]))
            spec_model=next(row for row in spec["models"] if row["sha256"]==slot(v)["sha256"])
            parent=PurePosixPath(item["path"]).parent
            require(any(f["path"]==(parent/rel(spec_model["file"])).as_posix() and f["sha256"]==spec_model["sha256"] for f in v["files"]),"В карточке нет модели по адресу из профиля")
            if "anchors" in spec_model:
                require(any(f["path"]==(parent/rel(spec_model["anchors"])).as_posix() for f in v["files"]),"В карточке нет файла опор из профиля")
                require(any(f["role"]=="anchors" and f["sha256"]==spec_model["anchors_sha256"] for f in v["files"]),"Опоры не совпали с профилем")
        if item["role"]!="motion":continue
        sidecar=load_json(local_file(art,item["path"]))
        require(model is not None and set(sidecar["clips"])==set(model["clips"]),"Клипы в таблице и GLB различаются")
        for key,row in sidecar["clips"].items():
            seconds=model["clips"][key]["seconds"]
            require(abs(row["duration"]-seconds)<.00001,"Неверная длительность "+key)
            curve=row["root"]
            require(curve and abs(curve[-1][0]-seconds)<.00001 and abs(curve[0][0])<.00001 and
                    all(len(x)==4 and all(math.isfinite(z) for z in x) for x in curve) and
                    all(x[0]<y[0] for x,y in zip(curve,curve[1:])),"Путь корня "+key)
            for event in row.get("events",[]):
                require(0<=event["t"]<=seconds+.00001,"Событие за границей клипа "+key)
            for spans in row.get("contacts",{}).values():
                require(all(0<=t<=u<=seconds+.00001 for t,u in spans),"Неверная опора "+key)
        for f in v["files"]:
            if f["role"]=="model":
                require(f["model"]["clips"]==model["clips"] and f["model"]["rigs"]==model["rigs"],"Сетки не делят клипы и скелет")


def check_files(art,items):
    source=Files(art)
    chosen=list(items)
    errors=source.audit(chosen)
    if not errors:
        for c,v in chosen:
            try:motion_checks(source.art,c,v)
            except (ValueError,OSError,KeyError,StopIteration,TypeError,AttributeError,IndexError) as err:
                errors.append(urlkey(c,v)+" • "+(str(err) or "проверка профиля"))
    return {"ok":not errors,"checked_paths":len(source.memo),"versions":len(chosen),"issues":errors}


def choose(folder,art,ref,apply=False):
    require("@" in ref,"Версию нужно указать явно")
    lock=folder/".write.lock"
    with lock.open("x") as stream:stream.write(str(os.getpid()))
    try:
        cards=read_catalog(folder)
        c,v=resolve(cards,ref)
        verify=check_files(art,[(c,v)])
        require(verify["ok"],str(verify["issues"][:4]))
        old=c["current"]
        c["current"]=v["rev"]
        validate(cards)
        if apply and old!=v["rev"]:write_json(folder/(c["id"]+".json"),c)
        return {"old":old,"current":urlkey(c,v),"applied":apply}
    finally:lock.unlink()


def trajectory(art,v):
    """Derive measures from the recorded path only, never from a model's visual size."""
    items=[x for x in v["files"] if x["role"]=="motion"]
    if not items:return {}
    require(len(items)==1,"Более одной таблицы движения в версии")
    f=items[0]
    art=art.resolve()
    require(f["path"].casefold() not in pending(art),"Таблица в очереди Уборщика")
    raw=local_file(art,f["path"]).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==f["sha256"],"Таблица движения изменилась")
    clips=json.loads(raw.decode("utf-8-sig"))["clips"]
    result={}
    for name,row in clips.items():
        path=row["root"]
        distance=sum(math.hypot(b[1]-a[1],b[2]-a[2]) for a,b in zip(path,path[1:]))
        require(row["duration"]>0,"Неизвестная длительность движения")
        result[name]={"metres":round(distance,5),"mean_mps":round(distance/row["duration"],5),
            "turn_deg":round(math.degrees(path[-1][3]-path[0][3]),2),
            "loop":bool(row.get("loop")),"states":row.get("states",[]),
            "events":[[e["name"],round(e["t"],5)] for e in row.get("events",[])]}
    return result
