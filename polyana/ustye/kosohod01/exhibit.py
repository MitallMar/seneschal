"""Private stage builder and deterministic frame capture. Uses no project cache from the game."""
import sys,shutil,subprocess,re,os
from bench import *

def sync(dst):
    for f in (HERE/'stage').iterdir():
        if f.suffix in ('.gd','.tscn','.godot','.gdshader','.json'):
            shutil.copyfile(f,dst/'stage'/f.name)

def stage(work,dst,files,chip,outline=None):
    target=dst/'stage'
    target.mkdir(parents=True,exist_ok=False)
    (dst/'tmp').mkdir()
    sync(dst)
    for k in ('K01','F03'):
        shutil.copyfile(source(work,k),target/(k+'O.glb'))
        shutil.copyfile(source(work,k,'feet'),target/(k+'.json'))
    shutil.copyfile(source(work,'F03','grip'),target/'grip.json')
    shutil.copyfile(source(work,'G03'),target/'G03.glb')
    for role in ('diff','nor_gl','ao','rough'):shutil.copyfile(source(work,'rock',role),target/(role+'.jpg'))
    for tag,f in files.items():
        assert tag[:3] in SCALE and f.suffix=='.glb'
        shutil.copyfile(f,target/(tag+'.glb'))
    shutil.copyfile(chip,target/'chip.png')
    if outline:shutil.copyfile(outline,target/'outline.json')
    import_models(exe(work),dst)

def take(work,dst,shots,out,width=1280,height=960):
    out.mkdir(parents=True,exist_ok=False)
    scene=out/'shots.json'
    write(scene,shots)
    assert len({d['file'] for d in shots})==len(shots)
    cmd=['--windowed','--single-window','--position','-4600,-3000','--resolution',f'{width}x{height}',
         '--disable-vsync','--script','res://capture.gd','--',scene.as_posix(),out.as_posix()]
    engine(exe(work),dst,out.name,cmd,f'SHOTS {len(shots)} ({width}, {height})')
    print((dst/(out.name+'.out')).read_text(encoding='utf8').strip().splitlines()[-1],flush=True)

def pose_job(tag,file,act=None,t=0.,az=-20.,el=31.,span=2.36,at=None,**kw):
    if not act:act='Sweep' if tag.startswith('K01') else 'Snatch'
    if at is None:at=[0,.385,.24]
    return dict(tag=tag,file=file,act=act,t=t,az=az,el=el,span=span,at=at,**kw)

if __name__=='__main__':
    work,dst=map(Path,sys.argv[1:3])
    if len(sys.argv)>3:
        meshes=Path(sys.argv[3])
        stage(work,dst,{f.stem:f for f in meshes.glob('*.glb')},Path(sys.argv[4]))
    else:sync(dst)
    engine(exe(work),dst,'startup',['--headless','--quit-after','3'],'VIEW OK')
