"""Self-contained approved products with an explicit reference to the shared Outfit01 rigs."""
import os,subprocess,shutil,sys,json,zipfile,uuid
from base02 import *
from ledger import inventory,digest
from process02 import copy
from room02 import install,run

def verify_release(root):
    root=root.resolve()
    data=read(root/'release.json')
    require(data['digest']==digest(data['files']),'changed manifest')
    for f,h in data['files'].items():
        p=(root/f).resolve(strict=True)
        require(p.is_relative_to(root) and sha(p)==h,'changed release '+f)
    for k,h in data['rigs'].items():require(sha(ROOM/k)==h,'changed actor '+k)
    return dict(ok=True,files=len(data['files']),rigs=len(data['rigs']),digest=data['digest'])

def deliver(b,items,guard,display,dest,film):
    from film02 import montage,reels
    import copy as cp
    fresh(dest)
    series=cp.deepcopy(items)
    movies=reels(b,items) if film else {}
    for key,obj in series.items():
        folder=fresh(dest/key)
        save(folder/'binding.json',dict(item=b.items[key],grades=b.bindings[key],angles=obj['angles'],right=obj['right'],
                                      coverage=b.coverage[key],dye=b.appearances[key]))
        copy(guard[key].at('guard.json'),folder/'guard.json')
        photos=display[key]
        for file in photos.hashes:
            if file.startswith('photos/') and file.endswith(('.png','.json')):copy(photos.at(file),folder/file)
        save(folder/'verification.json',photos.result)
        for size in 'ABC':
            raw,audit,layers,model,icons=b.stages[key,size]
            base=fresh(folder/size)
            for name in raw.hashes:copy(raw.at(name),base/name)
            for name in ('geometry.json','joint.json'):copy(audit.at(name),base/name)
            copy(layers.at('coat/edit.blend'),base/'edit.blend')
            for n in ('steel','special','steel_lod','special_lod'):
                copy(model.at('coat/'+n+'.glb'),base/(n+'.glb'))
                if size in obj['sizes']:obj['sizes'][size]['models'][n]=base/(n+'.glb')
            if icons:
                for n in ('steel','special'):copy(icons.at('coat/'+n+'.png'),folder/(n+'.png'))
            if (key,size) in b.proofs:
                proof=b.proofs[key,size]
                copy(proof.at('hold.json'),base/'hold.json')
                save(base/'evidence.json',dict(surfaces=model.result,proof=proof.key,checks=proof.result))
        if film:copy(movies[key].at('view.mp4'),folder/'view.mp4')
    if film:montage(movies,items,dest/'Щиты.mp4')
    install(dest/'room',series)
    run(dest/'room',WORK/('keys-'+uuid.uuid4().hex[:8]),[],keys=True)
    save(dest/'measurements.json',b.table)
    save(dest/'cards.json',b.book)
    copy(HERE/'index.html',dest/'index.html')
    meta={k:dict(title=b.items[k]['title'],note=b.items[k]['note'],bind=item['bind'],color=b.appearances[k],
                 sizes=b.items[k]['sizes'],labels=b.items[k]['labels'],film=film) for k,item in series.items()}
    (dest/'data.js').write_text('window.series='+json.dumps(meta,ensure_ascii=False)+';','utf8')
    runner='@echo off\ncd /d "%~dp0room"\n"'+str(ENGINE.with_name(ENGINE.name.replace('_console','')))+'" --audio-driver Dummy --windowed --resolution 1440x900 --path . --script res://shield.gd\n'
    (dest/'Stand.cmd').write_text(runner,encoding='ascii')
    with zipfile.ZipFile(dest/'tools.zip','x',zipfile.ZIP_DEFLATED) as z:
        for folder in (HERE,SH,OUTFIT,E.parent):
            for p in sorted(folder.rglob('*')):
                if p.is_file() and p.suffix in ('.py','.gd','.pyw','.json','.html','.godot') and '__pycache__' not in p.parts:
                    z.write(p,p.relative_to(ROOT))
    files=inventory(dest)
    rigs={k+'/'+tag+'.glb':b.actors[k][tag]['sha256'] for k in CODES for tag in ('detail','lod')}
    save(dest/'release.json',dict(files=files,digest=digest(files),rigs=rigs,source=b.store.id))
    verify_release(dest)
