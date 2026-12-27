"""Stage the same issued models locally. All Godot processes run with Dummy audio."""
import json,shutil,subprocess
from roots import *
from sling import Sling
from field import panel
def write(path,d):
    path.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':')),'utf8')
def install(room,base):
    room.mkdir(exist_ok=True,parents=True)
    (room/'project.godot').write_text((SH/'project.godot').read_text('utf8').replace('Щиты Устья','Плетень · Мастерская 03'),'utf8')
    shutil.copyfile(D/'room.gd',room/'room.gd')
    cfg={}
    cast=read(OLD/'room/cast.json')
    for code,idx in [('orc_m',0),('human_f',2)]:
        for lod in (False,True):
            key=code+('/lod' if lod else '/detail')
            d=base/key
            def rel(p):return Path(os.path.relpath(p,room)).as_posix()
            cfg[key]=dict(actor=rel(d/'actor.glb'),old=rel(d/'old.glb'),panel=rel(d/'panel.glb'),
                          guard=cast['guard']['pleten'][idx],right=cast['right']['pleten'][idx])
            for mount in ['twin','grip']:
                cfg[key][mount]=rel(d/(mount+'.glb'))
                cfg[key][mount+'_pose']=rel(base/code/(mount+'.json'))
    write(room/'cast.json',cfg)
def preview(target):
    for code,fit in CARD['fittings'].items():
        for mount in ['twin','grip']:
            sl=Sling(code,mount=='grip')
            for lod in (False,True):
                d=target/code/('lod' if lod else 'detail')
                d.mkdir(exist_ok=True,parents=True)
                if mount=='twin':
                    panel(d/'panel.glb',item(code,lod),fit,CARD['shield'],lod)
                    for name,path in [('actor',actor(code,lod)),('old',item(code,lod))]:
                        if not (d/(name+'.glb')).exists():shutil.copyfile(path,d/(name+'.glb'))
                sl.make(d/(mount+'.glb'),lod)
            write(target/code/(mount+'.json'),sl.arm.export(sl.board))
    install(target/'room',target)
def run(room,dest,rows,size='1280x800',test=False):
    require((ENGINE.parent/'_sc_').is_file(),'portable Godot missing')
    dest.mkdir(parents=True,exist_ok=True)
    require(not any(dest.iterdir()),'expected fresh capture folder')
    write(dest/'requests.json',rows)
    cmd=[ENGINE,'--audio-driver','Dummy','--windowed','--resolution',size,'--position','-32000,-32000',
         '--disable-vsync','--path',room.resolve(),'--script','res://room.gd','--quit-after','30000','--',dest.resolve()]
    if test:cmd.append(test)
    with (dest/'run.out').open('xb') as out,(dest/'run.err').open('xb') as err:
        p=subprocess.run(cmd,stdout=out,stderr=err,timeout=900,creationflags=HIDDEN)
    log=(dest/'run.out').read_text('utf8',errors='replace')
    errors=(dest/'run.err').read_text('utf8',errors='replace')
    write(dest/'return.json',dict(exit=p.returncode))
    require(p.returncode==0 and ('ROOM_OK '+str(len(rows))) in log and 'ERROR' not in log and not errors.strip(),log[-300:]+errors[:870])
    stats=read(dest/'observations.json')
    require(len(stats)==len(rows) and all(r['id'] in stats and (dest/(r['id']+'.png')).stat().st_size>500 for r in rows),'missing capture')
    return stats
if __name__=='__main__':
    target=WORK/'first'
    if sys.argv[1]=='make':preview(target)
    else:install(target/'room',target)
    rows=[dict(id='front',hud=True),dict(id='back',view=6),dict(id='side',view=2),dict(id='elbow',view=1),
          dict(id='hand',view=4),dict(id='grip',view=9),dict(id='guard',time=2.4),dict(id='above',view=7,time=2.4),
          dict(id='old',mode=0,grade=0),dict(id='arm',mode=1,view=4),dict(id='other',body=1,time=2.4)]
    print(len(run(target/'room',WORK/sys.argv[2],rows)))
