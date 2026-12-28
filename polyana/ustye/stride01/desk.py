"""Reopen the four final selections in an isolated install of Godot 4.8 (Dummy)."""
from plans import *
import subprocess
def install_stand(work,base,dst):
    root=dst/'Stand'
    root.mkdir(exist_ok=False)
    (dst/'godot').mkdir(exist_ok=False)
    for f in (work/'godot').iterdir():
        if f.suffix=='.exe' or f.name=='_sc_':shutil.copyfile(f,dst/'godot'/f.name)
    source=base/'qa/stage'
    for f in source.iterdir():
        if f.suffix in ('.glb','.import','.png','.godot','.gdshader') and f.is_file():
            if f.suffix=='.glb':assert digest(f)==digest(dst/f.stem/f.name)
            shutil.copyfile(f,root/f.name)
    shutil.copyfile(ROOT/'show.gd',root/'show.gd')
    info=read(source/'program.json')
    for data in info:
        anchors=read(dst/data['key']/'feet.json')
        data['feet']={k:f['local'] for k,f in anchors.items()}
    write(root/'program.json',info)
    cfg=root/'project.godot'
    cfg.write_text(cfg.read_text(encoding='utf-8-sig').replace('Dolya · Model QA','Косоходы · Боковой ход')
                   .replace('width=640','width=1440').replace('height=360','height=810'),encoding='utf8')

def invoke(work,dst,tag,args,marker=None):
    cmd=[str(exe(dst)),'--audio-driver','Dummy','--path',str(dst/'Stand'),*args]
    p=subprocess.run(cmd,capture_output=True,timeout=130,creationflags=subprocess.CREATE_NO_WINDOW)
    for k,data in [('out',p.stdout),('err',p.stderr),('exit',str(p.returncode).encode())]:
        (work/'log'/(tag+'.'+k)).write_bytes(data)
    text=p.stdout.decode('utf8',errors='replace')
    if p.returncode or p.stderr.strip() or 'ERROR:' in text or (marker and marker not in text):
        print(text[-240:],p.stderr.decode('utf8',errors='replace')[:750])
        raise SystemExit(1)
    print(tag,p.returncode,flush=True)

if __name__=='__main__':
    work,base,dst=map(Path,sys.argv[1:4])
    if not (dst/'Stand').exists():install_stand(work,base,dst)
    shutil.copyfile(ROOT/'desk.gd',dst/'Stand/desk.gd')
    if len(sys.argv)==4:invoke(work,dst,'desk-load',['--headless','--import'])
    test=work/('desk-check' if len(sys.argv)==4 else sys.argv[4])
    test.mkdir()
    invoke(work,dst,test.name,['--windowed','--single-window','--position','-4600,-3000','--resolution','1440x810',
            '--disable-vsync','--script','res://desk.gd','--',test.as_posix()],'DESK 98')
