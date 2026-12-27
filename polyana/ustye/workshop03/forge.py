"""Verified products. Source paths and versions are independent of items.json."""
import argparse,subprocess,shutil,json
import numpy as np
from roots import *
from sling import Sling
from field import panel
from stage import write,install,run
from equipment.common import fresh
INPUT=read(D/'inputs.json')
COMMON=[D/'roots.py',D/'forge.py',PREV/'base02.py',SH/'bridge.py',E/'common.py',E/'glb.py']
RIG=COMMON+[D/'carry.py',OUTFIT/'reading.py',OUTFIT/'base.py',E/'rig.py']
BUILD=RIG+[D/k for k in ('field.py','sling.py','leather.py')]
SCENE=COMMON+[D/'stage.py',D/'room.gd',SH/'project.godot']
TEST=RIG+[D/'traces.py',D/'touch.py',E/'screen.py']
def sources():
    for path,sig in INPUT.items():
        require(sha(SOURCE/path)==sig,'input changed '+path)
    require(CARD['support']==['twin','grip'] and CARD['baseline']=='watch-left@1' and
            CARD['rig']=='DI-0045@pass01' and CARD['recipe']=='EQ48/arm03','unknown variant')
    require(list(CARD['fittings'])==['orc_m','human_f'],'unsupported bodies')
    require(CARD['animation']['duration']==4.8 and CARD['animation']['fps']==60,'unknown timing')
    for c,fit in CARD['fittings'].items():
        require(fit['size']==('B' if c=='orc_m' else 'A'),'review preset required')
        r=read(item(c,False).parent/'recipe.json')
        require(r['code']=='EQ48' and r['cant']==30 and r['width']==fit['width'] and
                r['height']==fit['height'] and r['drop']==.052,'panel or mount changed')
        require(fit['hammer']==('C' if c=='orc_m' else 'A'),'hammer baked in Outfit01')
        require(0.35<=fit['bands'][0]<=.56 and .80<=fit['bands'][1]<=.92,'bands outside supported range')
    require(.03<=CARD['shield']['curve']<=.075,'unsupported curvature')
    require(CARD['shield']['clearance']>=1. and CARD['shield']['clearance']<=3.,'unsafe clearance')
    return digest(INPUT)
def equip(c,d):
    result={}
    for name in ('twin','grip'):
        sl=Sling(c,name=='grip')
        write(d/(name+'.json'),sl.arm.export(sl.board))
        for lod in (False,True):
            tag='lod' if lod else 'detail'
            out=d/tag
            out.mkdir(exist_ok=True)
            result[name+'_'+tag]=sl.make(out/(name+'.glb'),lod)
    return result
def room_product(d,parts,panels):
    for c in CARD['fittings']:
        dest=d/'assets'/c
        shutil.copytree(parts[c].path,dest)
        for lod in [False,True]:
            tag='lod' if lod else 'detail'
            for src,name in [(actor(c,lod),'actor'),(item(c,lod),'old'),(panels[c,tag].at('panel.glb'),'panel')]:
                shutil.copyfile(src,dest/tag/(name+'.glb'))
    install(d/'room',d/'assets')
    (d/'Stand.cmd').write_text('@echo off\ncd /d "%~dp0room"\n"'+str(ENGINE).replace('_console.exe','.exe')+
        '" --audio-driver Dummy --windowed --resolution 1440x900 --path . --script res://room.gd\n','ascii')
    save(d/'card.json',CARD)
    save(d/'inputs.json',INPUT)
    return dict(models=20)
def trace(d,room):
    run(room,d,[],test='trace')
    meta=read(d/'motion.json')
    require(len(meta)==8 and all(x['count']==577 for x in meta.values()),'capture truncated')
    return dict(samples=8*577)
def check_motion(d,src,records):
    cmd=[BLENDER,'-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '--python',D/'touch.py','--',src,records,d,'1']
    with (d/'check.log').open('xb') as f:
        p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=1800,creationflags=HIDDEN)
    log=(d/'check.log').read_text('utf8',errors='replace')
    require(not p.returncode and log.count('PROOF ')==4,log[-600:])
    reports=[read(d/(c+'_'+tag+'.json')) for c in CARD['fittings'] for tag in ('detail','lod')]
    for r in reports:
        require(not r['hits'] and r['frames']==577 and len(r['controls'])==3 and len(r['links'])==8,
                str((r['code'],r['tag'],r['hits']))[:480])
    return dict(samples=sum(r['frames']*r['mounts'] for r in reports),hits=0,controls=sum(len(r['controls']) for r in reports))
def work(store,through='proof'):
    start=sources()
    panels={};parts={}
    for c,fit in CARD['fittings'].items():
        for lod in [False,True]:
            tag='lod' if lod else 'detail'
            f=item(c,lod)
            panels[c,tag]=store.run('bow',c+' '+tag,dict(src=sha(f),width=fit['width'],height=fit['height'],
                    curve=CARD['shield']['curve'],lod=lod,numpy=np.__version__),COMMON+[D/'field.py'],
                    lambda d:panel(d/'panel.glb',f,fit,CARD['shield'],lod))
        parts[c]=store.run('sling',c,dict(fit=fit,c=c,shield=CARD['shield'],motion=CARD['animation'],
                    sources=[sha(path) for lod in (False,True) for path in (item(c,lod),actor(c,lod))],
                    numpy=np.__version__),BUILD,lambda d:equip(c,d))
    room=store.run('stand','03',dict(inputs=start,card=CARD,
        parts=[p.hashes for p in [*panels.values(),*parts.values()]]),SCENE,
        lambda d:room_product(d,parts,panels))
    stages={'stand':room}
    if through!='stand':
        records=store.run('trace','03',room.hashes,SCENE,lambda d:trace(d,room.path/'room'),[ENGINE])
        stages['trace']=records
        if through!='trace':
            sig={k:v for k,v in records.hashes.items() if k.endswith(('.f32','motion.json'))}
            stages['proof']=store.run('proof','03',dict(poses=sig,card=CARD,meshes={k:v for k,v in room.hashes.items() if k.endswith('.glb')}),
                TEST,lambda d:check_motion(d,room.path/'assets',records.path),[BLENDER])
    require(start==sources(),'input drift')
    return stages
def finish(store,stages):
    summary=store.close(dict(status='ok',samples=stages['proof'].result['samples'] if 'proof' in stages else 0,
                            products={k:v.path.name for k,v in stages.items()}))
    print(json.dumps({k:v for k,v in summary.items() if k!='products'}),flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--through',choices=['stand','trace','proof'],default='proof')
    args=cli.parse_args()
    store=Store(WORK/'store')
    finish(store,work(store,args.through))
