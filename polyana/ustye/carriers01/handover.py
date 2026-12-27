"""Only after a successful evaluation. No registry writes here."""
from pathlib import Path
import sys,shutil,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate import *

def publish(work,key,rev,dest):
    folder=work/key/rev
    spec=read(folder/"motion.json")
    tests=read(folder/"proof.json")
    assert digest(folder/(key+".glb"))==tests["sha"]
    assert spec["profile"]["key"]==key
    assert (folder/"engine/ui.exit").read_text().strip()=="0" and not (folder/"engine/ui.err").read_bytes()
    assert "UI OK "+str(len(spec["clips"])) in (folder/"engine/ui.out").read_text()
    assert len(read(folder/"field/cameras.json"))>=144
    path=dest/key/"v01"
    path.mkdir(parents=True,exist_ok=False)
    keyed={"K03":"Bury25_22_23.png","K04":"Close32_24_28.png"}
    for f in (key+".glb",key+".blend",key+".mp4","BaseColor.png","ORM.png","Normal.png","anchors.json",
              "route.json","proof.json","chapters.json","distance.png"):
        shutil.copyfile(folder/f,path/f)
        assert digest(folder/f)==digest(path/f)
    shutil.copyfile(folder/keyed[key],path/"cover.png")
    shutil.copyfile(folder/"shots/show1.png",path/"stage.png")
    # Keep one full detail at each field angle and both light conditions separately from the contact sheet.
    for j in ("first","exact","read","ui","distance"):
        assert not (folder/"engine"/(j+".err")).read_bytes()
    note=dict(K03="Опыт кинематики. Правый ударник, левая подпорка, шаг и остановка в обе стороны. Твёрдый удар и промах в рыхлый грунт с попыткой высвободиться.",
              K04="Опыт кинематики. Створки, замыкание прохода и поворот. Проверка обеих сторон и опор.")
    items=[("glb","model","Модель с движениями",key+".glb"),("master","master","Модель и риг в Blender",key+".blend"),
           ("feet","anchors","Опорные точки","anchors.json"),("motion","motion","Путь, контакты и события","route.json"),
           ("cover","image","Крупный план","cover.png"),("stage","image","В движке","stage.png"),
           ("video","movie","Движение",key+".mp4"),("proof","report","Проверка передачи","proof.json"),
           ("field","image","Камеры 16 и 32 м","distance.png"),
           ("basecolor","map","Цвет","BaseColor.png"),("normal","map","Нормали","Normal.png"),("orm","map","ORM","ORM.png")]
    rows=[dict(slot=s,role=r,label=l,path=(path/f).relative_to(dest.parent).as_posix()) for s,r,l,f in items]
    ref=read(work/"source"/key/"selection.json")
    art,=[r for r in ref["files"] if r["slot"]=="art"]
    rows.append(dict(slot="art",role="reference",label="Исходный рисунок",path=art["path"]))
    version=dict(rev="motion01",state="tested",rights="review",origin="Кинематика Косоходов · Carriers01 · "+key,
                 note=note[key]+" Риг 34 кости, 30 Гц. Внешний путь из route.json применить один раз. Художественный выбор открыт.",
                 primary="glb",poster="cover",files=rows)
    write(folder/"card.json",dict(id=ref["ref"].split("@")[0],version=version))
    proof={f.name:digest(f) for f in path.iterdir() if f.is_file()}
    write(folder/"checksums.json",proof)
    print("HANDOVER",key,len(proof),tests["sha"])

if __name__=="__main__":
    publish(Path(sys.argv[1]),sys.argv[2],sys.argv[3],Path(sys.argv[4]))
