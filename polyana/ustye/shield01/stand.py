"""Set up a portable Godot 4.8 fitting room. Bind only local, versioned assets."""
import sys, subprocess, shutil, os
from pathlib import Path
from bridge import HERE, ROOM, FAMILY, BASE, KIT, ENGINE, BODIES, Catalog, save, read, require, fresh, sha
from equipment.delivery import verify

CAST=('orc_m','human_m','human_f','orc_f','saive_m','saive_f')
ORDER=('E35','E11','E12','E36')

def stage(src,root):
    root=fresh(root)
    def rel(p):
        return Path(os.path.relpath(p,root)).as_posix()
    for f in ('project.godot','shield.gd'):
        shutil.copyfile(HERE/f,root/f)
    cat=Catalog()
    kit=read(cat.file(KIT,'summary'))['figures']
    figures=[]
    for body in CAST:
        row={'name':body}
        for key in ('detail','lod'):
            path=ROOM/body/(key+'.glb')
            require(kit[body][key]['sha256']==sha(path),'figure changed '+body)
            row[key]=rel(path)
        figures.append(row)
    pieces={'E11':{'steel':rel(cat.file(BASE,'glb')),'steel_lod':rel(cat.file(BASE,'lod'))}}
    for code in FAMILY:
        folder=src/code
        verify(folder)
        pieces[code]={k:rel(folder/'coat'/(k+'.glb')) for k in ('steel','special','steel_lod','special_lod')}
    tilt={code:read(src/code/'recipe.json').get('cant',0) for code in FAMILY}
    save(root/'cast.json',dict(actors=figures,pieces=pieces,inputs=cat.inputs,tilt={'E11':0,**tilt},
                               labels={k:r['labels'] for k,r in FAMILY.items()}))
    return root

def run(room,dest,rows,size='1440x900',keys=False):
    require((ENGINE.parent/'_sc_').is_file(),'need portable profile')
    command=[ENGINE,'--audio-driver','Dummy','--windowed','--resolution',size,'--position','-32000,-32000',
             '--disable-vsync','--path',room.resolve(),'--script','res://shield.gd',
             '--quit-after','30000','--']
    fresh(dest)
    if keys:
        command.append('keys')
    else:
        require(len(set(row['id'] for row in rows))==len(rows),'duplicate snapshot id')
        save(dest/'requests.json',rows)
        command.append(dest.resolve())
    log=dest/'godot.log'
    with log.open('xb') as f:
        p=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,timeout=1400,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    s=log.read_text('utf8',errors='replace')
    phrase='SHIELD_KEYS_OK' if keys else 'SHIELD_FRAMES_OK '+str(len(rows))
    require(p.returncode==0 and phrase in s and 'ERROR:' not in s and 'SCRIPT ERROR' not in s,s[-1200:])
    print(phrase,flush=True)
    if not keys:
        data=read(dest/'observations.json')
        require(data.keys()=={q['id'] for q in rows},'observation count')
        for q in rows:
            d=data[q['id']]
            require((dest/(q['id']+'.png')).stat().st_size>10000 and d['triangles']>0 and
                    not any(k.startswith(('E11','EQ18')) for k in d['layers']),'unexpected frame '+q['id'])
        return data

def matte(room,dest):
    rows=[dict(id=k+'_orc_m_matte',mode=2,item=k,az=0,el=0,gray=True,matte=True,size=1.22) for k in ORDER]
    return run(room,dest,rows,'1920x1080')

def pilot():
    rows=[]
    for code in ORDER:
        for i in [0,1,3]:
            rows.append(dict(id=code+'_'+str(i),item=code,mode=i))
    rows += [dict(id='second',item='E12',person=2,frame=89,az=30,bake=True),
             dict(id='help',item='E36',hud=True),dict(id='far',item='E12',lod=True,mode=4)]
    return rows

if __name__=='__main__':
    folder,out=map(Path,sys.argv[1:3])
    room=stage(folder,out/'room')
    run(room,out/'pilot',pilot())
    run(room,out/'keys',[],keys=True)
