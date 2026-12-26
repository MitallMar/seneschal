"""Make drafts without modifying the shared library. Inspect register output before admission."""
from pathlib import Path
import sys,json
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
def draft(key,title,items,frame,note,kind="land"):
    files=[dict(slot=k,role="model",label=label,path="Strata01/Etude/kits/"+k+".glb") for k,label in items]
    files.append(dict(slot="view",role="image",label="Кадр Godot",path="Strata01/frames/"+frame+".png"))
    data=dict(id="auto",title=title,kind=kind,family="Порода и жила",aliases=["Strata01-"+key],
              tags=["Старые озёра","Rootcause" if key.startswith("rock") else "Sculta"],
              links=[],version=dict(rev="v01",state="study",rights="review",origin="Порода и жила 01 · стенд",
              note=note,primary=files[0]['slot'],poster="view",files=files))
    (out/(key+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
for k,material in enumerate(["Известняк","Песчаник","Базальт"]):
    draft("rock"+str(k),material+" · девять профилей",[("r"+str(k)+str(n),"Камень "+str(n+1)) for n in range(9)],
          "stone0_"+str(k+1),"Девять сеток Rootcause в метрах. Расстановка и общий рисунок пластов в Godot, материал strata.gdshader.")
for k,(key,name) in enumerate([("vein","Друза"),("amber","Медовый шпат"),("needle","Иглы")]):
    draft(key,name+" · семь гнёзд",[(key,"Кристаллы и порода")],"ore"+str(k)+"_0","Sculta. В Godot три съёмные группы, четыре состояния, шейдер prism.gdshader. Условное название.")
draft("pit","Крепь старой выработки",[("shoring","Крепь с фонарём")],"view3","Sculta. Отдельные детали, оформление древесины и лампы в Godot.","prop")
