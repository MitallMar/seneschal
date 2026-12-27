"""Optional blind comparison at 1:1 resolution, generated from the frozen review stage."""
import os
import shutil
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cv2
import numpy as np
from PIL import Image
from forge import engine, media
from forge.io_core import SRC, require, read, write, sha
from verify import verify


def picture(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


def main(source, temp, dest):
    stamp=verify(source)
    require({"taran","scoop"}.issubset(stamp["variants"]), "both forms required")
    temp.mkdir(parents=True)
    (temp/"tmp").mkdir()
    dest.mkdir(parents=True)
    shutil.copytree(source/"stage",temp/"stage")
    script=temp/"stage/field.gd"
    shutil.copyfile(SRC/"godot/field.gd",script)
    require(sha(script)==sha(SRC/"godot/field.gd"),"view script")
    takes=[]
    for mode in ("field","far"):
        takes.append(media.view("taran","Idle",0,mode,mode+"_empty.png",bare=True))
        for k,action in (("taran","Strike"),("scoop","Lift")):
            for name,clip,t in (("stand","Idle",0),("ready","Brace",1.1),("move",action,.8 if k=="taran" else 1.33)):
                takes.append(media.view(k,clip,t,mode,f"{mode}_{k}_{name}.png"))
    write(temp/"shots.json",takes)
    exe=engine.runtime(temp,source/"runtime")
    engine.invoke(exe,temp,"field",["--position","15000,15000","--disable-vsync","--resolution","320x180",
              "--script","res://field.gd","--",(temp/"shots.json").as_posix()],"CREATURE_CAPTURE_OK "+str(len(takes)))
    evidence={}
    for take in takes:
        file=take["file"]
        exposure=media.exposure(temp/file)
        mode=take["view"]
        pic=picture(temp/file)
        require(pic[-16:].std(axis=1).mean()>.5,"floor still clipped")
        if take.get("bare"):
            continue
        backdrop=picture(temp/(mode+"_empty.png"))
        mask=np.max(abs(pic-backdrop),axis=-1)>18.
        y,x=np.where(mask)
        require(mask.sum()>420 and x.min()>400 and x.max()<880 and y.min()>180 and y.max()<540,"field coverage")
        row={"envelope_px_with_shadow":[int(np.ptp(x)+1),int(np.ptp(y)+1)],"exposure":exposure}
        if take["clip"]=="Idle":
            old=picture(source/take["id"]/(mode+".png"))
            old_crop=old[200:520,410:870]
            crop=pic[200:520,410:870]
            row["center_mae"]=float(abs(old_crop-crop).mean())
            require(row["center_mae"]<1,"camera scale changed")
        evidence[file]=row
        shutil.copyfile(temp/file,dest/file)
    write(dest/"proof.json",dict(source=stamp["receipt"],camera_m=22,shots=evidence))
    shutil.copyfile(SRC/"field.html",dest/"index.html")
    print("FIELD_OK",len(evidence),max(x.get("center_mae",0.) for x in evidence.values()))


if __name__=="__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
