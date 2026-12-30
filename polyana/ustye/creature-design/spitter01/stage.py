"""Private native viewer and repeatable Godot motion capture."""
from pathlib import Path
import sys,json,shutil,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from port import engine

def setup(root,exe,asset):
    stage=root/'stage'
    if not stage.exists():
        stage.mkdir(parents=True)
        (root/'tmp').mkdir()
        for name in ['Spitter.glb','Spitter.glb.import']:
            shutil.copyfile(asset/'lab'/'stage'/name,stage/name)
        assert hashlib.sha256((stage/'Spitter.glb').read_bytes()).digest()==hashlib.sha256((asset/'Spitter.glb').read_bytes()).digest()
    for name in ['show.gd','spores.gd','stage.tscn','project.godot','mist.gdshader','ground.gdshader']:
        shutil.copyfile(HERE/name,stage/name)
    shutil.copyfile(HERE.parents[2]/'tools/capture01/godot_capture.gd',stage/'godot_capture.gd')
    return engine(exe,root,'import',['--headless','--import'])
def job(name,clip,frames,*,px=-1,az=38,el=23,span=2.27,x=0.,y=.70,z=.11,fx=True):
    return dict(name=name,clip=clip,frames=list(frames),px=px,az=az,el=el,span=span,x=x,y=y,z=z,fx=fx)
def sequence(name):
    if name=='smoke':
        return [job('intro',2,[0,88,93,98,105,116,124,145,161],az=51),job('game',3,[0,92,104,121],px=1),
                job('side',4,[90,100,111,118],az=86,el=22,span=3.,z=.68)]
    if name=='native':return [job('size'+str(i),2,range(0,216,2),px=i)for i in range(4)]
    if name=='story':
        return [job('wait',0,range(0,270,2),az=44,el=28,span=2.12),
                job('throw',2,range(0,216,2),az=65,el=21,span=2.40,z=.56),
                job('look',1,range(0,300,2),az=20,el=40,span=2.50),
                job('left',3,range(0,216,2),az=-31,el=27,span=2.53,x=.27,z=.39),
                job('right',4,range(0,216,2),az=36,el=49,span=2.74,x=-.27,z=.35),
                job('abort',5,range(0,168,2),az=-32,el=23,span=2.08),
                job('hit',6,range(0,66,2),az=-32,el=23,span=2.08),
                job('wilt',7,range(0,169,2),az=-32,el=23,span=2.08)]
    raise KeyError(name)
def capture(root,exe,tag,name):
    jobs=sequence(name)
    out=root/tag;out.mkdir(exist_ok=False)
    (out/'jobs.json').write_text(json.dumps(jobs))
    res={'smoke':'1280x800','native':'800x520','story':'1600x1000'}[name]
    count=sum(len(j['frames']) for j in jobs)
    if name!='story':
        return engine(exe,root,tag,['--windowed','--single-window','--position','-3800,-2400',
            '--resolution',res,'--disable-vsync','--',out.as_posix(),name],'THEATRE OK '+str(count))
    samples=[]
    for i,job in enumerate(jobs):
        clipdir=out/job['name'];clipdir.mkdir()
        (clipdir/'jobs.json').write_text(json.dumps([job]))
        ver=engine(exe,root,tag+str(i),['--windowed','--single-window','--position','-3800,-2400',
            '--resolution',res,'--disable-vsync','--',clipdir.as_posix(),name],'THEATRE OK '+str(len(job['frames'])))
        samples+=json.loads((clipdir/'samples.json').read_text())
        print('shot',job['name'],len(samples),flush=True)
    (out/'samples.json').write_text(json.dumps(samples))
    assert len(samples)==count
    return ver
if __name__=='__main__':
    base,exe,folder,asset,tag,kind=sys.argv[1:7]
    root=Path(base)/folder
    if kind=='smoke':print(setup(root,Path(exe),Path(base)/asset))
    print(capture(root,Path(exe),tag,kind))
