"""Shoot matched game-distance pairs, in the same project as the motion audit."""
import sys
import shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from import04 import *
from present import javascript

CASES=[
    ("F03","F03_Snatch",.90,"Крюк · удержание"),
    ("F01","F01_Sweep",1.07,"Лопата · взмах"),
    ("K01","K01_Ambush",0.,"Засада · покой"),
    ("K01","K01_Ambush",.9,"Засада · замах"),
    ("K01","K01_Ambush",1.4,"Засада · удар"),
]
def run(base,final=False):
    out=base/("verified" if final else "engine")
    work=out/"stage"
    folder=base/"field"
    (folder/"frames").mkdir(parents=True,exist_ok=True)
    spec=read(work/"plan.json")
    jobs={}
    shots={}
    profiles={}
    for i,(k,name,seconds,title) in enumerate(CASES):
        entry=dict(title=title,time=seconds,files={})
        for method in ("original","capture"):
            id=method+"_"+k
            checked="final_"+k if final else id
            assert spec["models"][checked]["sha"]==digest(work/(checked+".glb"))
            n=spec["models"][checked]["clips"][name]["keys"]
            profiles[id]=dict(id=id,scale=SCALE[k],segments={name:dict(clip=name)})
            for field in (16,32):
                for angle in range(0,360,90):
                    for light in ("day","camp","ink"):
                        suffix=f"{method}-{field}-{angle}-{light}"
                        f=f"locked-v{i}-{suffix}.png"
                        entry["files"][suffix]=f
                        jobs.setdefault(id,[]).append(dict(label=name,phase=30*seconds/(n-1),
                                                            angle=angle,span=field,light=light,filename=f))
        shots[str(i)]=entry
    write(work/"models.json",list(profiles.values()))
    if final:
        jobs={k.replace("capture","final"):[dict(j,filename=j["filename"].replace("capture","final"))
              for j in v] for k,v in jobs.items() if k.startswith("capture")}
        profiles={k.replace("capture","final"):dict(v,id=k.replace("capture","final"))
                  for k,v in profiles.items() if k.startswith("capture")}
        for item in shots.values():
            item["files"].update({k.replace("capture","final"):f.replace("capture","final")
                   for k,f in item["files"].items() if k.startswith("capture")})
        write(work/"models.json",list(profiles.values()))
    plan_name="locked-after.json" if final else "locked-shots.json"
    write(folder/plan_name,jobs)
    # The workshop's studio extends its own probe. Keep the 04 audit script intact.
    shutil.copyfile(HERE.parent/"probe.gd",work/"fixture.gd")
    code=(HERE.parent/"studio.gd").read_text(encoding="utf-8").replace("res://probe.gd","res://fixture.gd")
    # Never recenter on the current bounding box. Moving the object must not move
    # the light, floor, or camera. Record a numerical check from each actual camera.
    old="var target: Vector3 = (bb[0] + bb[1]) * 0.5"
    assert code.count(old)==1 and not (work/"REF.glb").exists()
    code=code.replace(old,"var target: Vector3 = Vector3(0.,0.38,0.12)")
    (work/"studio.gd").write_text(code,encoding="utf-8")
    shutil.copyfile(HERE/"field.gd",work/"field.gd")
    count=sum(map(len,jobs.values()))
    engine(exe(base),out,"locked",["--windowed","--single-window","--position","-3800,-2400",
           "--resolution","640x360","--disable-vsync","--script","res://field.gd","--",folder.as_posix(),
           plan_name],
           "FIELD OK "+str(count))
    rows=[]
    for i,rec in shots.items():
        for key,f in rec["files"].items():
            if not key.startswith("original-"):
                continue
            g=rec["files"][key.replace("original","final" if final else "capture")]
            a,b=[cv2.imread(str(folder/"frames"/file)) for file in (f,g)]
            assert a.shape==b.shape==(360,640,3) and np.ptp(a)>20 and np.ptp(b)>20
            e=np.max(abs(a.astype(int)-b.astype(int)),axis=2)
            rows.append(dict(file=f,changed=int((e>8).sum()),peak=int(e.max())))
    write(folder/("locked-final.json" if final else "locked-compare.json"),rows)
    poses=read(folder/"locked-shots.json.cameras")
    if final:
        poses.update(read(folder/"locked-after.json.cameras"))
    for rec in shots.values():
        for key,f in rec["files"].items():
            ref=rec["files"]["original-"+key.split("-",1)[1]]
            assert poses[ref]==poses[f]
    if final:
        javascript(base/"view/field.js","FIELD",shots)
    print("FIELD_OK",count,"pairs",len(rows),"worst",max(rows,key=lambda x:x["changed"]))

if __name__=="__main__":
    run(Path(sys.argv[1]),"--final" in sys.argv)
