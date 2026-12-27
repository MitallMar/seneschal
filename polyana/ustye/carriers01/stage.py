"""Headless + real-window rendering using only the isolated, silent Godot copy."""
from pathlib import Path
import sys,shutil,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate import read,write,exe,engine,digest,HERE

def common(suffix):
    if suffix=="Idle":
        return ["Стойка","Стойка","Панцирь движется, восемь ног на месте",[]]
    if suffix.startswith(("Step","Brake")):
        right=suffix.endswith("R")
        way="вправо" if right else "влево"
        if suffix.startswith("Step"):
            return ["Шаг "+("→" if right else "←"),"Боковой шаг "+way,"Сторона указана для самого зверя",[]]
        return ["Стоп "+("→" if right else "←"),"Торможение после шага "+way,"Задняя четвёрка завершает перенос",[]]

def text_for(label):
    suffix=label.split("_")[1]
    result=common(suffix)
    if result:
        return result
    cast=[[4,"Левая клешня опускается в упор"],[15,"Подпорка поставлена. Уйти из круга"],[22,"Верхняя точка замаха"],[26,"Молот падает в отмеченную точку"]]
    if suffix=="Cleave":
        return ["Удар","Удар по камню","Взвод тяжёлой правой клешни",cast+
                [[33,"Контакт с камнем"],[34,"Отскок от твёрдой поверхности"],[45,"Снять упор и вернуть молот"]]]
    if suffix=="Bury":
        return ["Промах","Промах в рыхлый грунт","Взвод тяжёлой правой клешни",cast+
                [[33,"Промах. Ударник уходит в грунт"],[35,"Молот увяз. Открыто правое сочленение"],
                [40,"Первая попытка вытянуть молот"],[51,"Срыв. Ударник остаётся в грунте"],
                [61,"Второе усилие"],[72,"Освобождение и отдача"],[84,"Подпорка поднимается. Возврат в стойку"]]]
    from gates import description
    return description(suffix)

def cast(items):
    book={}
    for key,folder in items.items():
        spec=read(folder/"motion.json")
        clips=spec["clips"]
        for label,row in clips.items():
            row["title"],row["caption"],row["description"],row["cues"]=text_for(label)
        book[key]=dict(title=spec["profile"]["title"],camera=3.37 if key=="K03" else 4.12,
            start=key+("_Bury" if key=="K03" else "_Close"),clips=clips,order=list(clips),feet=spec["feet"],
            hammer=spec["profile"].get("hammer",[0,0,0]))
        if key=="K04":
            # Measured support widths, not a phase-dependent guessed curve.
            measurements=read(folder/"lanes.json")
            for label in clips:
                clips[label]["lanes"]=measurements[label]
            book[key]["wall"]=spec["profile"]["width_test"]*.5
            book[key]["gauge"]=spec["profile"]["gauge"]
    assert all(len(entry["clips"])<=10 for entry in book.values())
    return book

def configure(out,items):
    dst=out/"stage"
    for file in ("viewer.gd","floor.gdshader"):
        shutil.copyfile(HERE/file,dst/file)
    write(dst/"cast.json",cast(items))
    (dst/"hall.tscn").write_text("""[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://viewer.gd" id="1"]

[node name="ShellGallery" type="Node3D"]
script = ExtResource("1")
""",encoding="utf-8")
    (dst/"project.godot").write_text("""config_version=5
[application]
config/name="Косоходы · Кинематика"
config/features=PackedStringArray("4.8")
run/main_scene="res://hall.tscn"
[display]
window/size/viewport_width=1440
window/size/viewport_height=900
window/size/window_width_override=1280
window/size/window_height_override=800
[editor]
run/main_run_args="--audio-driver Dummy"
[rendering]
renderer/rendering_method="gl_compatibility"
anti_aliasing/quality/msaa_3d=2
environment/defaults/default_clear_color=Color(0.06,0.07,0.08,1)
""",encoding="utf-8")

def shoot(work,out,folder,key,jobs,size,tag):
    folder.mkdir(exist_ok=True,parents=True)
    write(folder/"show.json",dict(key=key,jobs=jobs))
    engine(exe(work),out,tag,["--windowed","--single-window","--position","-3800,-2400",
          "--resolution",size,"--disable-vsync","--","--batch",folder.as_posix()],"SHOTS OK "+str(len(jobs)))
    assert len(read(folder/"cameras.json"))==len(jobs)
    print("SHOTS_OK",key,tag,len(jobs),flush=True)

def job(key,clip,frame,filename,yaw=22,tilt=29,scale=1.,light=0,grid=False,ui=False,span=0):
    return dict(key=key,clip=key+"_"+clip,tick=round(frame*4),file=filename,yaw=yaw,elevation=tilt,
                scale=scale,light=light,ui=ui,grid=grid,span=span)

def review(work,key,folder,mode):
    out=folder/"engine"
    configure(out,{key:folder})
    if mode=="parse":
        engine(exe(work),out,"parse",["--headless","--quit-after","4"])
        print("PARSE_OK")
        return
    if mode=="ui":
        exercise(work,out,folder/"ui",{key:folder})
        return
    if mode=="test":
        action="Bury" if key=="K03" else "Close"
        if key=="K03":
            cases=[job(key,action,f,f"show{i}.png",y,t,1.,0,True,True)
                   for i,(f,y,t) in enumerate([(0,23,29),(25,33,27),(44,-54,19),(58,0,48)])]
        else:
            cases=[job(key,label,f,f"show{i}.png",y,t,1.,0,True,True)
                   for i,(label,f,y,t) in enumerate([("Close",0,16,30),("Close",32,26,26),("TurnR",123,0,64),("Open",28,-27,34)])]
        shoot(work,out,folder/"shots",key,cases,"1440x900","test")
        return
    if key=="K03":
        poses=[("Idle",0),("StepR",19),("Bury",25),("Cleave",33),("Bury",47),("Bury",79)]
    else:
        from gates import review_poses
        poses=review_poses()
    jobs=[]
    for label,time in poses:
        for yaw in range(0,360,90):
            for light in range(3):
                for span in (16,32):
                    filename=f"{label}-{time}-{yaw}-{light}-{span}.png"
                    jobs.append(job(key,label,time,filename,yaw,29,1.,light,False,False,span))
    shoot(work,out,folder/"field",key,jobs,"1920x1080","distance")
    import cv2, numpy as np
    cams=read(folder/"field/cameras.json")
    for j in jobs:
        path=folder/"field"/j["file"]
        image=cv2.imread(str(path))
        assert image.shape==(1080,1920,3) and np.ptp(image[360:720,720:1200])>25
        assert abs(cams[j["file"]][-1]-j["span"])<1.e-6
    print("FIELD_OK",key,len(jobs))

def exercise(work,out,folder,items):
    folder.mkdir(exist_ok=True,parents=True)
    write(folder/"show.json",dict(exercise=True))
    count=sum(len(v["clips"]) for v in cast(items).values())
    engine(exe(work),out,"ui",["--windowed","--single-window","--position","-3800,-2400",
          "--resolution","1440x900","--disable-vsync","--quit-after","1600","--","--batch",folder.as_posix()],
           "UI OK "+str(count))
    print("UI_OK",count)

if __name__=="__main__":
    work,key,rev,mode=sys.argv[1:5]
    review(Path(work),key,Path(work)/key/rev,mode)
