"""Private Godot 4.8 stage, exact comparisons and 60 Hz performance."""
import os,sys,json,time,shutil
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
cap=HERE.parents[2]/'tools/capture01'
sys.path[:0]=[str(OLD),str(cap)]
from port import engine
import camera,frame
from PIL import Image
def setup(base,exe):
    folder=base/'Stand'
    stage=folder/'stage'
    stage.mkdir(parents=True,exist_ok=False)
    (folder/'tmp').mkdir()
    shutil.copyfile(OLD/'project.godot',stage/'project.godot')
    (stage/'project.godot').write_text((stage/'project.godot').read_text('utf8').replace('Плевун · Венечники','Плевун · Материалы').replace('run/main_scene="res://stage.tscn"',''),encoding='utf8')
    with (stage/'project.godot').open('a',encoding='utf8') as f:f.write('\ntextures/default_filters/anisotropic_filtering_level=4\n')
    shutil.copyfile(base/'B/Wrinkle.png',stage/'Wrinkle.png')
    for key in 'OAB':
        (stage/key).mkdir()
        shutil.copyfile(base/key/'Spitter.glb',stage/key/'Spitter.glb')
    print(engine(exe,folder,'initial',['--headless','--import']),flush=True)
    for key in 'OAB':
        cfg=stage/key/'Spitter.glb.import'
        common=(base/key/'lab/stage/Spitter.glb.import').read_text('utf8').split('[params]')[1]
        cfg.write_text(cfg.read_text('utf8').split('[params]')[0]+'[params]'+common,encoding='utf8')
        stamp=int(time.time())-55
        os.utime(stage/key/'Spitter.glb',(stamp,stamp))
        os.utime(cfg,(stamp,stamp))
    cfg=stage/'Wrinkle.png.import'
    cfg.write_text(cfg.read_text('utf8').replace('mipmaps/generate=false','mipmaps/generate=true').replace('process/fix_alpha_border=true','process/fix_alpha_border=false').replace('detect_3d/compress_to=1','detect_3d/compress_to=0'),encoding='utf8')
    os.utime(stage/'Wrinkle.png',(stamp,stamp));os.utime(cfg,(stamp,stamp))
    print(engine(exe,folder,'precise',['--headless','--import']),flush=True)
def shoot(base,exe,mode,tag):
    folder=base/'Stand'
    stage=folder/'stage'
    for f in [cap/'godot_capture.gd',HERE/'tension.gdshader',HERE/'tension.gd',HERE/'takes.gd']:
        shutil.copyfile(f,stage/f.name)
    where=base/tag
    where.mkdir()
    jobs=[]
    def add(name,ticks,az=34,el=49,span=1.84,target=[0,.70,.03],light='silver',keys='OABC',height=0,clip='Spit'):
        jobs.append(dict(id=name,ticks=list(ticks),az=az,el=el,span=span,target=target,light=light,keys_list=list(keys),clip=clip))
        if height:jobs[-1]['height']=height
    if mode=='sweep':
        res='624x840'
        add('light',range(240),30,16,1.76,[0,.72,.083],'sweep','OAB')
    elif mode=='details':
        res='864x864'
        for light in ['silver','cool']:
            add(light,[0,80,110],32,18,1.76,[0,.72,.10],light)
            add('sac'+light,[0,80,110],36,12,.83,[.34,.687,-.023],light,'BC')
        add('side',[82],98,21,1.76,[0,.71,.13],'cool','OAB')
        add('flinch',[12],0,18,1.85,[0,.69,.11],'cool','BC',clip='Flinch')
    elif mode=='film':
        res='640x736'
        add('action',range(216),31,17,1.83,[0,.705,.116],'cool','OAB')
    elif mode=='fold':
        res='768x656'
        add('live',range(216),42,11,.86,[.338,.693,-.006],'cool','BC')
    else:
        res='512x448'
        samples=range(216) if mode=='motion' else [0,80,110]
        for h in ([200] if mode=='motion' else [150,200,250,300]):
            params=dict(span=2.85,height=h)
            add(str(h),samples,**params)
            if mode!='motion':add('cold'+str(h),[0,80,110],light='cool',**params)
    (where/'jobs.json').write_text(json.dumps(jobs))
    count=sum(len(j['keys_list'])*len(j['ticks']) for j in jobs)
    print(engine(exe,folder,tag,['--windowed','--single-window','--position','-3800,-2400','--resolution',res,
        '--disable-vsync','--quit-after','30000','--script','res://takes.gd','--',where.as_posix()],'CAPTURE OK '+str(count)),flush=True)
    verify(where)
def verify(where):
    result=json.loads((where/'report.json').read_text())
    compare={}
    stats=[]
    for name,box,live in result['data']:
        job,k,t=name.split('-')
        key=job+'-'+t
        p=where/(name+'.png')
        d=frame.read(p)
        w,h=d['size']
        x,y,a,b=box
        if not job.startswith(('sac','live')):
            assert x>0 and y>0 and x+a<w and y+b<h and b>110,(name,box)
        if job.isdecimal() and int(t)==0:assert b==int(job),(name,b)
        if k=='C':assert len(live)==2
        if key in compare:
            ref,refbox=compare[key]
            assert camera.compare(ref,d)['same_pixel_map'] and ref['conditions']==d['conditions'] and ref['seconds']==d['seconds']
            assert refbox==box,(key,box,refbox)
            stats.append(name)
        else:compare[key]=(d,box)
    report=dict(captures=len(result['data']),pairs=len(stats),sizes=result['sizes'])
    (where/'verified.json').write_text(json.dumps(report,indent=2))
    print(report,flush=True)
if __name__=='__main__':
    base,exe,mode,*args=sys.argv[1:]
    if mode=='setup':setup(Path(base),Path(exe))
    elif mode=='verify':verify(Path(base)/args[0])
    else:shoot(Path(base),Path(exe),mode,args[0])