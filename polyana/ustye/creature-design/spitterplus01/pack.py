"""Prepare the selected B+ with a reusable Godot scene and independent viewer."""
import sys,json,hashlib,zipfile,shutil,os,time
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
LOOK=HERE.parent/'spitterlook01'
CAP=HERE.parents[2]/'tools/capture01'
sys.path[:0]=[str(OLD),str(CAP)]
from port import engine
import frame,camera
def load(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def start(exe,root):
    lab=root/'Player'
    stage=lab/'stage'
    bag=stage/'Spitter'
    bag.mkdir(parents=True,exist_ok=False)
    (lab/'tmp').mkdir()
    comp=root.parent/'SpitterLook01/Compact'
    source=comp/'B'
    assert h(source/'Spitter.glb')==load(LOOK/'compact.json')['B']['glb']
    assert h(source/'Wrinkle.png')==load(LOOK/'checks.json')['wrinkle']
    for name in ['Spitter.glb','Wrinkle.png']:shutil.copyfile(source/name,bag/name)
    shutil.copyfile(LOOK/'tension.gdshader',bag/'tension.gdshader')
    pr=(OLD/'project.godot').read_text('utf8').replace('Плевун · Венечники','Плевун · Б+ · 1К').replace('run/main_scene="res://stage.tscn"','')
    (stage/'project.godot').write_text(pr+'\ntextures/default_filters/anisotropic_filtering_level=4\n','utf8')
    engine(exe,lab,'first',['--headless','--import'])
    for target,ref in [('Spitter.glb',source/'lab/stage/Spitter.glb.import'),('Wrinkle.png',comp/'Stand/stage/Wrinkle.png.import')]:
        cfg=bag/(target+'.import')
        cfg.write_text(cfg.read_text('utf8').split('[params]')[0]+'[params]'+ref.read_text('utf8').split('[params]')[1],encoding='utf8')
        stamp=int(time.time())-55
        os.utime(bag/target,(stamp,stamp));os.utime(cfg,(stamp,stamp))
    engine(exe,lab,'precise',['--headless','--import'])
def prepare(lab):
    stage=lab/'stage'
    for name in ['SpitterPlus.gd','SpitterPlus.tscn']:shutil.copyfile(HERE/name,stage/'Spitter'/name)
    for name in ['stage.tscn','spores.gd','ground.gdshader','mist.gdshader']:
        shutil.copyfile(OLD/name,stage/name)
    show=(OLD/'show.gd').read_text('utf8').replace('res://Spitter.glb','res://Spitter/SpitterPlus.tscn')
    show=show.replace('3.62299323,2.70596433,2.16369271,1.80248916','3.86358643,2.89287448,2.31200194,1.92539656')
    show=show.replace('-.25*span/vp.y if large==2','.25*span/vp.y if large in [1,2]').replace('),1.35,12.)','),.65,12.)')
    show=show.replace('    select(2)\nfunc camera_place','    select(0)\nfunc camera_place')
    show=show.replace('Плевун   /   Венечники','Плевун    ·    Б+    /    1К')
    show=show.replace('    button(top,"Крупно",closeup)','''    button(top,"Пасть",focus_mouth)
    button(top,"Крупно",closeup)''')
    show=show.replace('func closeup():','''func focus_mouth():
    large=-1;az=16.;el=12.;span=1.27
    target=Vector3(0.,1.16,.465)
    camera_place()
    sync()
func closeup():''').replace('            KEY_R:closeup()','            KEY_U:focus_mouth()\n            KEY_R:closeup()')
    (stage/'show.gd').write_text(show,encoding='utf8')
    proj=stage/'project.godot'
    text=proj.read_text('utf8')
    if 'run/main_scene' not in text:proj.write_text(text.replace('[application]','[application]\nrun/main_scene="res://stage.tscn"'),encoding='utf8')
    shutil.copyfile(CAP/'godot_capture.gd',stage/'godot_capture.gd')
    shutil.copyfile(OLD/'test_ui.gd',stage/'test_ui.gd')
def proof(exe,lab,tag):
    stage=lab/'stage'
    shutil.copyfile(HERE/'proof.gd',stage/'proof.gd')
    dest=lab/(tag+'.json')
    engine(exe,lab,tag,['--headless','--quit-after','300','--script','res://proof.gd','--',dest.as_posix()],'MATERIAL OK')
    ref=lab.parent.parent/'SpitterLook01/Compact/B/lab'
    data=load(ref/'imported.json')
    order=[(m['name'],k)for m in data['meshes']for k in m['keys']]
    poses={c:np.fromfile(ref/(c+'.bin'),'<f').reshape(-1,130)[:,120:]for c in data['clips']}
    rows=load(dest)
    err=0
    assert len({(n,t)for n,t,_ in rows})==1628
    for name,t,states in rows:
        assert set(states)=={'Bellows_L','Bellows_R'}
        for side,value in states.items():
            f,g,e,r=[poses[name][t,order.index((side,key))]for key in ('Inflate','Gather','Empty','Unfold')]
            err=max(err,float(np.max(abs(np.array(value)-[f,.54*g+e+.32*r]))))
    assert err<1e-6
    print(tag,len(rows),err,flush=True)
    save(lab/(tag+'-summary.json'),dict(poses=len(rows),max_error=err,isolated=True))
    engine(exe,lab,tag+'ui',['--windowed','--single-window','--position','-3800,-2400','--resolution','1280x800',
           '--quit-after','600','--script','res://test_ui.gd'],'CONTROLS OK')
    print('UI OK',flush=True)
def write_launcher(exe,lab):
    gui=exe.with_name(exe.name.replace('_console.exe','.exe'))
    assert gui.is_file()
    (lab/'Start.cmd').write_text('@echo off\nstart "" "'+str(gui)+'" --audio-driver Dummy --path "%~dp0stage"\n',encoding='ascii')
def capture(root,exe,tag):
    lab=root/'Player'
    stage=lab/'stage'
    script=(LOOK/'takes.gd').read_text('utf8').replace('var live=preload("res://tension.gd").new()','var live=null')
    script=script.replace('    if name_tag=="C":live.update()','').replace('var readings=live.last.duplicate(true) if key=="C" else []','var readings=[]')
    start_i=script.index('    for key in ["O","A","B","C"]:')
    end_i=script.index('    for job in jobs:',start_i)
    script=script[:start_i]+'''    var animal=load("res://Spitter/SpitterPlus.tscn").instantiate()
    root.add_child(animal)
    actors["O"]=animal
'''+script[end_i:]
    (stage/'record.gd').write_text(script,'utf8')
    path=root/tag
    path.mkdir()
    for lens,res,az,el,span,target in [('Game','512x448',34,49,2.85,[0,.70,.03]),('Body','768x808',31,17,1.81,[0,.71,.097]),('Face','672x512',7,12,.73,[0,1.16,.47])]:
        folder=path/lens
        folder.mkdir()
        entries=[]
        for clip,n in [('Idle',270),('Watch',300),('Spit',216)]:
            times=list(range(0,n,2)) if clip!='Spit' else [0,80,110]
            job=dict(id=clip,clip=clip,ticks=times,az=az,el=el,span=span,target=target,light='silver',keys_list=['O'])
            if lens=='Game':job['height']=200
            entries.append(job)
        save(folder/'jobs.json',entries)
        engine(exe,lab,tag+lens,['--windowed','--single-window','--position','-3800,-2400','--resolution',res,
             '--disable-vsync','--quit-after','6000','--script','res://record.gd','--',folder.as_posix()],'CAPTURE OK 288')
        ref=None
        for p in folder.glob('*.png'):
            d=frame.read(p)
            if ref:assert camera.compare(ref,d)['same_pixel_map']
            ref=d
        print(lens,len(list(folder.glob('*.png'))),flush=True)

def archive(root,exe,tag):
    stage=root/'Player/stage'
    files=['project.godot','stage.tscn','spores.gd','show.gd','ground.gdshader','mist.gdshader','test_ui.gd','godot_capture.gd']
    files+=['Spitter/'+k for k in ('Spitter.glb','Spitter.glb.import','Wrinkle.png','Wrinkle.png.import','SpitterPlus.gd','SpitterPlus.tscn','tension.gdshader')]
    target=root/(tag+'.zip')
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(stage/f,f)
        z.write(HERE/'INSTALL.md','README.md')
        z.write(root/'Markers.json','Markers.json')
    unpack(target,exe,root/(tag+'Test'))
def unpack(source,exe,trial):
    stage=trial/'stage'
    stage.mkdir(exist_ok=False,parents=True)
    (trial/'tmp').mkdir()
    with zipfile.ZipFile(source) as z:
        assert not z.testzip() and all((stage/name).resolve().is_relative_to(stage.resolve()) for name in z.namelist())
        z.extractall(stage)
    engine(exe,trial,'import',['--headless','--import'])
    proof(exe,trial,'fresh')
    assert h(stage/'Spitter/Spitter.glb')==load(LOOK/'compact.json')['B']['glb']
    write_launcher(exe,trial)

def main(root,exe,mode,tag):
    lab=root/'Player'
    if mode=='init':start(exe,root)
    if mode in ('init','probe'):
        prepare(lab)
        proof(exe,lab,tag)
        write_launcher(exe,lab)
    else:globals()[mode](root,exe,tag)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
