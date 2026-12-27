"""Produce a silent 30 fps screening from the actual Godot player, without screen recording."""
from pathlib import Path
import sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *

def sequence(key):
    if key=="K03":
        return [("Idle",1,25,38,31),("StepR",1,38,27,31),("BrakeR",1,27,23,31),
                ("Cleave",1,32,12,25),("Bury",2,-41,-68,23),
                ("StepL",1,-31,-14,49),("BrakeL",1,-14,-9,49),("Bury",1,5,21,40)]
    from gates import shots
    return shots()

def render(work,folder,key):
    out=folder/"engine"
    configure(out,{key:folder})
    rows=read(folder/"motion.json")["clips"]
    dst=folder/"film"
    dst.mkdir(exist_ok=True)
    jobs=[]
    table=[]
    for label,rate,a,b,elev in sequence(key):
        frames=(rows[key+"_"+label]["keys"]-1)*rate
        table.append(dict(clip=label,t=len(jobs)/30,duration=frames/30,rate=1/rate))
        for i in range(frames):
            u=i/frames
            pose=job(key,label,i/rate,f"{len(jobs):04}.png",a+(b-a)*u,elev,.95,0,True,True)
            pose["rate"]="½×" if rate==2 else "1×"
            jobs.append(pose)
    write(folder/"chapters.json",table)
    # Keep batches short even on a laptop. Frames are sampled by index, not clock time.
    for j in range(0,len(jobs),155):
        part=jobs[j:j+155]
        write(dst/"show.json",dict(key=key,jobs=part,film=True))
        engine(exe(work),out,"film"+str(j),["--windowed","--single-window","--position","-3800,-2400",
            "--resolution","1280x720","--disable-vsync","--","--batch",dst.as_posix()],"SHOTS OK "+str(len(part)))
        print("FRAMES",j+len(part),flush=True)
    assert len(list(dst.glob("*.png")))==len(jobs)
    movie=folder/(key+".mp4")
    subprocess.run(["ffmpeg","-v","error","-n","-framerate","30","-i",str(dst/"%04d.png"),"-an",
                    "-c:v","libx264","-preset","medium","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)],
                    check=True)
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(movie),"-f","null","-"],check=True)
    track,=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(movie)]))["streams"]
    assert track["width"]==1280 and track["height"]==720 and int(track["nb_frames"])==len(jobs)
    print("MOVIE_OK",key,len(jobs),track["duration"],digest(movie))
if __name__=="__main__":
    work,key,rev=sys.argv[1:]
    render(Path(work),Path(work)/key/rev,key)
