"""Install the private viewer. Source GLBs are byte-checked and the cache is regenerated."""
from exhibit import *

def assemble(work,release):
    src=work/'review/stage'
    dst=release/'Stand'
    dst.mkdir(exist_ok=False)
    for f in src.iterdir():
        if not f.is_file() or f.name.startswith(('director.','capture.','check_ui.')):continue
        if f.suffix not in ('.glb','.png','.import','.json','.jpg','.gd','.uid','.tscn','.godot','.gdshader'):continue
        if f.suffix=='.glb':
            key=f.stem[:3]
            original=source(work,'G03') if key=='G03' else (
                source(work,key) if f.stem.endswith('O') else release/'models'/key/f.name)
            assert digest(f)==digest(original)
        if f.suffix=='.gd':assert digest(f)==digest(HERE/'stage'/f.name)
        shutil.copyfile(f,dst/f.name)
    shutil.copyfile(HERE/'check_ui.gd',dst/'check_ui.gd')
    for f in dst.glob('*.glb.import'):
        text=f.read_text(encoding='utf-8-sig')
        assert 'animation/fps=30' in text and '"optimizer/enabled": false' in text
        assert 'meshes/generate_lods=false' in text
    assert len(list(dst.glob('*.glb')))==9

def launch(work,release,tag,args,marker=None):
    target=work/'stand-check'
    target.mkdir(exist_ok=True)
    (target/'tmp').mkdir(exist_ok=True)
    env=dict(os.environ,TEMP=str(target/'tmp'),TMP=str(target/'tmp'))
    cmd=[str(exe(release)),'--audio-driver','Dummy','--path',str(release/'Stand'),*args]
    p=subprocess.run(cmd,capture_output=True,timeout=240,env=env,cwd=target,creationflags=subprocess.CREATE_NO_WINDOW)
    (target/(tag+'.out')).write_bytes(p.stdout)
    (target/(tag+'.err')).write_bytes(p.stderr)
    (target/(tag+'.exit')).write_text(str(p.returncode))
    text=p.stdout.decode('utf8',errors='replace')
    if p.returncode or p.stderr.strip() or 'ERROR:' in text or not text.startswith("Godot Engine v4.8.") or marker and marker not in text.splitlines():
        print(text[-520:],p.stderr.decode('utf8',errors='replace')[-1000:])
        raise RuntimeError(tag)
    print(tag,p.returncode,text.strip().splitlines()[-1],flush=True)

if __name__=='__main__':
    work,release=map(Path,sys.argv[1:3])
    if len(sys.argv)==3:
        assemble(work,release)
        launch(work,release,'clean-import',['--headless','--import'])
        launch(work,release,'clean-start',['--headless','--quit-after','4'],'VIEW OK')
    else:
        for size in sys.argv[3:]:
            path=work/'stand-check'/size
            path.mkdir(exist_ok=False)
            launch(work,release,'smoke-'+size,['--windowed','--single-window','--position','-4600,-3000',
                '--resolution',size,'--disable-vsync','--script','res://check_ui.gd','--',path.as_posix()],'INPUT OK')
