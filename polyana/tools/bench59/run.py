import os,subprocess as sp,sys,uuid,time
from pathlib import Path
d=Path(__file__).resolve().parent
engine=Path.home()/"Epic Games/UE_5.9/Engine/Binaries/Win64"
def launch(mode,verify=False):
    p={"pcg":d.parent/"Seneschal/lab/SeneschalLab.uproject","forest":Path("C:/Polyana/Unreal/Forest59_1212/Polyana.uproject"),"lab":d.parent/"Seneschal/lab/SeneschalLab.uproject"}.get(mode,d/mode/"Trial.uproject")
    if mode not in ("forest","lab","pcg","Base","KismetAI","PinWright") or not p.is_file(): raise ValueError(mode)
    if verify and mode in ("pcg","forest","lab"):raise ValueError(mode)
    if sp.run(["tasklist","/NH","/FO","CSV"],capture_output=True,check=True).stdout.lower().find(b'"unrealeditor')>=0:raise RuntimeError("Editor already running")
    token=mode+"-"+uuid.uuid4().hex[:8]
    r=d/"runs"/token
    r.mkdir(parents=True)
    env=dict(os.environ,BENCH_PROJECT=str(p),BENCH_ID=token)
    args=[engine/"UnrealEditor-Cmd.exe",p,"-unattended","-NoSound","-NoSplash","-NoP4","-EnablePlugins=PythonScriptPlugin","-abslog="+str(r/"ue.log"),"-trace=cpu,frame,log,bookmark,loadtime,file","-tracefile="+str(r/"run.utrace")]
    if verify or mode in ("forest","lab"): args+=["-NullRHI","-run=pythonscript","-script="+str(d/("verify.py" if verify else "probe.py"))]
    else: args+=["-RenderOffscreen","-NoThrottle","-ResX=640","-ResY=360"]
    if mode=="pcg":args+=["-EnablePlugins=PythonScriptPlugin,AllToolsets"]
    t=time.monotonic()
    proc=sp.Popen(args,env=env,creationflags=sp.CREATE_NO_WINDOW,stdout=sp.DEVNULL,stderr=sp.STDOUT)
    print(token,proc.pid,flush=True)
    (r/"pid").write_text(str(proc.pid))
    if verify or mode in ("forest","lab"):
        code=proc.wait(timeout=600)
        lines=(r/"ue.log").read_text(errors="replace").splitlines()
        print(code,round(time.monotonic()-t,2),[l for l in lines if "BENCH_OK "+token in l],flush=True)
        if code or not any("BENCH_OK "+token in l for l in lines): raise RuntimeError(token)
    return proc,r
if __name__=="__main__": launch(sys.argv[1],"--verify" in sys.argv)
