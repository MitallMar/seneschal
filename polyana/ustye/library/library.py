"""Local asset registry for Доля искателя. All commands work offline."""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import registry as reg
from registry import (Files,check_files,choose,admit,resolve,summary,selected,version,slot,read_catalog,inventory,
                      urlkey,load_json,norm,terms,compare,require,write_json,local_file,STATE,RIGHTS,KINDS,ROLES)
from models import fingerprint

RIG={"no_model":"Нет двух GLB","no_pair":"Нет пары одиночных скелетов","ambiguous":"Имена суставов неоднозначны",
     "different":"Разные схемы","same_bind":"Совпали схема и привязка","remap":"Одинаковая схема, разная привязка"}
DEFAULT_SITE=Path("C:/Polyana/Dolya/Library")


def json_out(data):
    print(json.dumps(data,ensure_ascii=False,indent=2))


def line(c,v):
    m=slot(v).get("model")
    info=f"{m['triangles']} тр. · клипов {len(m['clips'])}" if m else ROLES[slot(v)['role']]
    return f"{urlkey(c,v)}   {c['title']}   /   {c['family']}   /   {reg.stage_label(c,v)}   /   {info}"


def brief(c,v):
    f=slot(v)
    m=f.get("model",{})
    return {"ref":urlkey(c,v),"title":c["title"],"family":c["family"],"kind":c["kind"],
        "state":v["state"],"rights":v["rights"],"file":f["path"],"sha256":f["sha256"],
        "triangles":m.get("triangles"),"clips":list(m.get("clips",{}))}


def find(cards,query,kind=None,state=None,rigged=False,only_glb=False,clip=None,history=False):
    for c,v in selected(cards,history):
        m=slot(v).get("model",{})
        if kind and c["kind"]!=kind or state and v["state"]!=state:continue
        if only_glb and not m or rigged and not m.get("rigs"):continue
        if clip and not any(norm(clip) in norm(x) for x in m.get("clips",{})):continue
        if all(x in terms(c,v) for x in norm(query).split()):
            yield c,v


def stored(cards):
    return {"schema":1,"digest":fingerprint(cards),"stats":summary(cards),
        "entries":{key:{"current":c["current"],"revisions":{v["rev"]:v["fingerprint"] for v in c["versions"]}} for key,c in cards.items()}}


def baseline(folder,cards,publish=False):
    path=folder.parent/"snapshot.json"
    if not path.exists():return []
    snap=load_json(path)
    errors=[]
    for key,entry in snap["entries"].items():
        if key not in cards:
            errors.append("Утрачена карточка "+key)
            continue
        actual={v["rev"]:v["fingerprint"] for v in cards[key]["versions"]}
        for k,old in entry["revisions"].items():
            if actual.get(k)!=old:errors.append(f"{key}@{k} • ранее зафиксированная версия исчезла или изменена")
    if not publish and snap!=stored(cards):
        errors.append("Индекс устарел. После проверки новых данных выполните build.")
    return errors


def changelog(folder,cards):
    stats=summary(cards)
    out=["# Доля искателя · Указатель ассетов","",
         "[Как пользоваться и пополнять](README.md) · [Протокол приёмки](REPORT.md)","",
         f"Выбрано {stats['cards']} карточки, включая {stats['primary_glb']} с основным GLB. Всего версий {stats['versions']}. "
         f"У {stats['animated']} выбранных моделей есть анимация, суммарно {stats['clips']} клипов. Статус проверки не означает разрешения на выпуск.",""]
    for k,title in KINDS.items():
        rows=[]
        for c,v in selected(cards):
            if c["kind"]!=k:continue
            f=slot(v)
            m=f.get("model",{})
            count=str(len(m["clips"])) if m else "—"
            cols=[f"[{urlkey(c,v)}](catalog/{c['id']}.json)",c["title"],c["family"]," · ".join(c["aliases"]) or "—",reg.stage_label(c,v),str(m.get("triangles","—")),count,"\u0060"+f["sha256"][:12]+"\u0060"]
            rows.append("| "+" | ".join(x.replace("|","\\|").replace("\n"," ") for x in cols)+" |")
        if rows:out.extend(["## "+title,"","| ID и версия | Объект | Семейство | Другие коды | Стадия | Треуг. | Клипы | Начало SHA-256 |","|---|---|---|---|---|---:|---:|---|",*rows,""])
    return "\n".join(out)


def files_by_digest(cards,prefix):
    q=prefix.lower()
    require(len(q)>=8 and all(c in '0123456789abcdef' for c in q),"Нужно минимум 8 знаков SHA-256")
    return {sha:found for sha,found in inventory(cards).items() if sha.startswith(q)}


def safe_copy(art,target,c,v,slots):
    """Export a new work copy, preserving relative paths. No originals are overwritten."""
    require(not target.exists(),"Целевая папка уже существует")
    require(not target.resolve().is_relative_to(art),"Копию держите вне дерева исходных ассетов")
    errors=check_files(art,[(c,v)])["issues"]
    require(not errors,str(errors[:4]))
    requested={v["primary"],*slots}
    requested.update(f["slot"] for f in v["files"] if f["role"] in ("motion","anchors","profile"))
    for f in v["files"]:
        if f["role"]=="profile":
            profile=load_json(local_file(art,f["path"]))
            parent=Path(f["path"]).parent
            for sample in profile["models"]:
                if sample["sha256"]==slot(v)["sha256"]:
                    matching=(parent/sample["file"]).as_posix()
                    requested.update(g["slot"] for g in v["files"] if g["path"]==matching)
    files=[slot(v,k) for k in sorted(requested)]
    target.mkdir(parents=True,exist_ok=False)
    for f in files:
        p=local_file(art,f["path"])
        out=target/f["path"]
        out.parent.mkdir(exist_ok=True,parents=True)
        with out.open("xb") as dst,p.open("rb") as src:shutil.copyfileobj(src,dst)
        with out.open("rb") as src:require(hashlib.file_digest(src,"sha256").hexdigest()==f["sha256"],"Ошибка копии "+str(out))
    data=dict(ref=urlkey(c,v),rights=v["rights"],note=v["note"],files=[{k:f[k] for k in ["slot","path","sha256"]} for f in files])
    write_json(target/"selection.json",data,new=True)
    return data


def write_text(path,s):
    import tempfile
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,suffix=".pending") as f:
        f.write(s.encode("utf-8"))
        f.flush()
    os.replace(f.name,path)


def build(folder,art,cards,out,images=None):
    """Verify all revisions before publishing a self-contained, file:// friendly index."""
    folder=folder.resolve()
    require(folder.name=="catalog","Для сборки нужна папка catalog")
    require(cards,"Пустой каталог")
    errors=baseline(folder,cards,True)
    require(not errors,str(errors[:5]))
    review=check_files(art,selected(cards,True))
    require(review["ok"],str(review["issues"][:6]))
    out=out.resolve()
    require(not out.is_relative_to(art) and not out.is_relative_to(folder),"Папка страницы должна быть отдельной")
    root=folder.parent
    out.mkdir(parents=True,exist_ok=True)
    destination=out/"index.html"
    if destination.exists():
        require('name="dolya-library"' in destination.read_text(encoding="utf-8")[:520],"Занят другой страницей")
    meta=stored(cards)
    key=meta["digest"]
    visual={}
    store=out/"previews"
    store.mkdir(exist_ok=True)
    if images:
        report=load_json(images/"report.json")
        require(not report["errors"],"В съёмке были ошибки")
        for r in report["counts"]:
            c,v=resolve(cards,r["id"])
            main=slot(v)
            require(r["sha256"]==main["sha256"]==r["name"] and r["triangles"]==main["model"]["triangles"],"Снимок относится к другой версии")
            photo=images/(r["name"]+".png")
            raw=photo.read_bytes()
            require(raw[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">2I",raw[16:24])==(640,480),"Формат снимка")
            name=r["name"]+"-"+hashlib.sha256(raw).hexdigest()+".png"
            p=store/name
            if p.exists():require(p.read_bytes()==raw,"Файл превью изменён")
            else:
                with p.open("xb") as f:f.write(raw)
            visual[r["name"]]=name
    lookup=out/"previews.json"
    if lookup.exists():
        for sha,name in load_json(lookup).items():
            require(reg.HEX.fullmatch(sha) and isinstance(name,str) and name.startswith(sha+"-") and reg.HEX.fullmatch(name[65:-4]) and name.endswith(".png"),"Некорректный ключ превью")
            p=store/name
            if sha not in visual and p.is_file():
                require(hashlib.sha256(p.read_bytes()).hexdigest()==name[65:-4],"Изменено превью "+sha)
                visual[sha]=name
    pages=reg.HERE/"web"
    movement={urlkey(c,v):reg.trajectory(art,v) for c,v in selected(cards,True) if any(f["role"]=="motion" for f in v["files"])}
    meta_out=dict(cards=list(cards.values()),stats=meta["stats"],digest=key,movement=movement,
        art=Path(os.path.relpath(art,out)).as_posix().rstrip("/")+"/",previews=visual,
        created=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        kinds=KINDS,states=STATE,roles=ROLES,rights=RIGHTS)
    markup=(pages/"index.html").read_text(encoding="utf-8-sig")
    if (out/"gear/index.html").is_file() and (out/"gear/manifest.json").is_file():
        require("</nav>" in markup,"Нужна навигация библиотеки")
        markup=markup.replace("</nav>",'<a href="gear/index.html">Детали</a></nav>',1)
    for marker,source in [("/* THEME */","style.css"),("/* BROWSER */","app.js")]:
        require(marker in markup,marker)
        markup=markup.replace(marker,(pages/source).read_text(encoding="utf-8-sig"))
    require("/* RECORDS */" in markup,"Нужен блок данных")
    text=json.dumps(meta_out,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    markup=markup.replace("/* RECORDS */",text.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026"))
    write_json(lookup,visual)
    write_text(destination,markup)
    write_text(root/"INDEX.md",changelog(folder,cards))
    write_json(root/"snapshot.json",meta)
    return {"page":str(destination),**meta["stats"],"digest":key}


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--art",type=Path,default=reg.DEFAULT_ART)
    p.add_argument("--catalog",type=Path,default=reg.DEFAULT_CATALOG)
    p.add_argument("--json",action="store_true")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("stats")
    sub.add_parser("next-id")
    sub.add_parser("lookup").add_argument("address")
    sub.add_parser("travel").add_argument("ref")
    search=sub.add_parser("find")
    search.add_argument("query",nargs="*")
    search.add_argument("--kind",choices=KINDS)
    search.add_argument("--state",choices=STATE)
    search.add_argument("--clip")
    for flag in ["rigged","glb","history"]:search.add_argument("--"+flag,action="store_true")
    for op in ("show","clips","path","take","use"):
        b=sub.add_parser(op); b.add_argument("ref")
        if op=="travel":
            measures=reg.trajectory(art,v)
            if opts.json:json_out(measures)
            elif not measures:print("Для этой версии не зарегистрирован путь корня")
            else:
                for k,row in measures.items():
                    print(f"{k:14} {row['metres']:.3f} м  {row['mean_mps']:.3f} м/с  {row['turn_deg']:+.1f}°")
        elif op=="path":b.add_argument("slot",nargs="?")
        if op=="take":b.add_argument("out",type=Path);b.add_argument("--slot",action="append",default=[])
        if op=="use":b.add_argument("--apply",action="store_true")
    pair=sub.add_parser("compare");pair.add_argument("first");pair.add_argument("second")
    sub.add_parser("by-hash").add_argument("hash")
    sub.add_parser("duplicates")
    check=sub.add_parser("verify");check.add_argument("ref",nargs="?")
    register=sub.add_parser("register");register.add_argument("draft",type=Path);register.add_argument("--apply",action="store_true")
    site=sub.add_parser("build");site.add_argument("--out",type=Path,default=DEFAULT_SITE);site.add_argument("--images",type=Path)
    return p


def main(args):
    opts=parser().parse_args(args)
    op=opts.command
    art=opts.art.resolve()
    folder=opts.catalog.resolve()
    if op=="register":
        existing=read_catalog(folder) if folder.is_dir() else {}
        require(not baseline(folder,existing,True),"Сначала восстановите изменённые или утраченные версии")
        c,v=admit(folder,art,load_json(opts.draft),opts.apply)
        matches=inventory(existing).get(slot(v)["sha256"],[])
        json_out({"proposed":brief(c,v),"applied":opts.apply,"current":c["current"],"same_content":matches})
        return 0
    if op=="use":
        require(not baseline(folder,read_catalog(folder),True),"Сначала восстановите предыдущие версии")
        json_out(choose(folder,art,opts.ref,opts.apply))
        return 0
    cards=read_catalog(folder)
    if op=="stats":json_out(summary(cards))
    elif op=="next-id":print(reg.next_id(cards))
    elif op=="lookup":
        address=opts.address
        if "#" in address:
            owner,name=address.split("#",1)
            c,v=resolve(cards,owner)
            m=slot(v).get("model",{})
            require(name in m.get("clips",{}),"Клип не найден")
            json_out(dict(clip=urlkey(c,v)+"#"+name,file=slot(v)["path"],**m["clips"][name]))
        else:
            owner,sep,k=address.partition("/")
            c,v=resolve(cards,owner)
            f=slot(v,k)
            json_out(dict(ref=urlkey(c,v)+"/"+f["slot"],path=f["path"],bytes=f["bytes"],sha256=f["sha256"]))
    elif op=="find":
        q=" ".join(opts.query)
        hits=list(find(cards,q,opts.kind,opts.state,opts.rigged,opts.glb,opts.clip,opts.history))
        if opts.json:json_out([brief(*pair) for pair in hits])
        else:print("\n".join(line(*pair) for pair in hits) or "Совпадений нет")
    elif op=="compare":
        info=compare(resolve(cards,opts.first),resolve(cards,opts.second))
        if opts.json:json_out(info)
        else:
            print(info["first"],"↔",info["second"],"•",RIG[info["rig"]])
            for group,title in [("identical","Совпали имена и ключи"),("same_name_only","Одно имя, разные ключи"),("only_first","Только слева"),("only_second","Только справа")]:
                if info[group]:print(title,"·",", ".join(info[group]))
    elif op in ("duplicates","by-hash"):
        groups=files_by_digest(cards,opts.hash) if op=="by-hash" else {k:v for k,v in inventory(cards).items() if len(v)>1}
        json_out(groups)
    elif op=="verify":
        items=[resolve(cards,opts.ref)] if opts.ref else list(selected(cards,True))
        info=check_files(art,items)
        info["issues"].extend(baseline(folder,cards))
        info["ok"]=not info["issues"]
        json_out(info)
        if not info["ok"]:return 1
    elif op=="build":json_out(build(folder,art,cards,opts.out,opts.images))
    else:
        c,v=resolve(cards,opts.ref)
        if op=="travel":
            measures=reg.trajectory(art,v)
            if opts.json:json_out(measures)
            elif not measures:print("Для этой версии не зарегистрирован путь корня")
            else:
                for k,row in measures.items():
                    print(f"{k:14} {row['metres']:.3f} м  {row['mean_mps']:.3f} м/с  {row['turn_deg']:+.1f}°")
        elif op=="path":
            item=slot(v,opts.slot)
            d=Files(art).describe(item["path"])
            require(d["sha256"]==item["sha256"],"Файл изменён")
            print(art/item["path"])
        elif op=="clips":
            clips=slot(v).get("model",{}).get("clips",{})
            if opts.json:json_out(clips)
            elif not clips:print("Нет клипов в основном файле")
            else:
                for k,stats in clips.items():print(urlkey(c,v)+"#"+k,stats["seconds"],"с ·",stats["keys"],"ключей")
        elif op=="take":json_out(safe_copy(art,opts.out,c,v,opts.slot))
        elif opts.json:json_out({"asset":{k:x for k,x in c.items() if k!="versions"},"version":v})
        else:
            prefix="На момент регистрации · " if c.get("preliminary")==v["rev"] else ""
            print(line(c,v),prefix+v["note"],"Основание · "+v["origin"],RIGHTS[v["rights"]],sep="\n")
            print("Версии ·",", ".join(x["rev"] for x in c["versions"]))
            for x in c["links"]:print(x["to"],"·",x["note"])
            for f in v["files"]:
                print(f["slot"],"·",f["label"],"·",f["path"],"\n ",f["sha256"])
    return 0


if __name__=="__main__":
    try:sys.exit(main(sys.argv[1:]))
    except (ValueError,TypeError,AttributeError,OSError,KeyError,IndexError,struct.error,OverflowError,sqlite3.Error,StopIteration) as exc:
        print("Ошибка:",str(exc) or type(exc).__name__,file=sys.stderr)
        sys.exit(2)
