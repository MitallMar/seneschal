"""Build only from the isolated runner after tests. Never publish or replace the release."""
from pathlib import Path
import subprocess,sys,hashlib
def build(root):
    root=Path(root).resolve()
    exe=Path("C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe")
    dest=root/"build"
    dest.mkdir()
    game=dest/"Cavern05-Smooth.exe"
    for name,args in [("export",[exe,"--headless","--path",root/"runner/dolya-3d","--export-release","Windows Desktop",game]),("smoke",[game,"--headless","--quit-after","130","--log-file",dest/"engine.log"])]:
        log=dest/(name+".log")
        with log.open("wb") as stream:
            subprocess.run(args,cwd=dest,stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=180)
        for f in [log,dest/"engine.log"]:
            if f.exists() and b"ERROR:" in f.read_bytes():raise RuntimeError(f)
    print(game,hashlib.sha256(game.read_bytes()).hexdigest())
if __name__=="__main__": build(sys.argv[1])
