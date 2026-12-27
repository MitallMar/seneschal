"""Review release. The runtime references only its own meshes, not the staging store."""
from forge import work,finish,sources
from roots import *
from edition import masters
from shoulder import shoulders
from plates import plates
from film import render,inspect
from stage import run
from traces import native
from carry import apply
from scipy.spatial import ConvexHull
import uuid,zipfile,shutil,json,argparse
import numpy as np

def verify(root):
    root=root.resolve(strict=True)
    data=read(root/'release.json')
    require(data['digest']==digest(data['files']),'changed manifest')
    for f,h in data['files'].items():
        p=(root/f).resolve(strict=True)
        require(p.is_relative_to(root) and sha(p)==h,'changed release '+f)
    for k,item_cfg in read(root/'room/cast.json').items():
        for field in ('actor','old','panel','twin','grip','twin_pose','grip_pose'):
            path=(root/'room'/item_cfg[field]).resolve(strict=True)
            require(path.relative_to(root).as_posix() in data['files'],'outside release')
    with zipfile.ZipFile(root/'sources.zip') as archive:require(not archive.testzip(),'bad archive')
    return dict(ok=True,files=len(data['files']),digest=data['digest'],samples=read(root/'report.json')['proof']['samples'])

def screens(stages):
    shots=read(stages['plates'].at('observations.json'))
    results={}
    for b,c in enumerate(CARD['fittings']):
        root=stages['stand'].path/'assets'/c/'detail'
        g=Glb(root/'actor.glb')
        for mode in [0,2]:
            name='old' if mode==0 else 'grip'
            v,_=Glb(root/('old.glb' if mode==0 else 'panel.glb')).mesh()
            for pose in ['idle','cover']:
                record=shots[f'{b}_{mode}_{pose}_face']
                p=g.pose('Watch',[0 if pose=='idle' or mode==0 else 9/60])[0]
                mark=lambda bone:p[g.names[bone],:3,3]
                q=np.array([mark('Neck'),(mark('Thigh.L')+mark('Shin.L'))/2])
                seat=native(record['board'])[0]
                bones={k:native(d)[0][:3,3] for k,d in record['bones'].items()}
                u=bones['Hand.L']-bones['Forearm.L']
                angle=np.rad2deg(np.arcsin(abs(u@seat[:3,1])/np.linalg.norm(u)))
                field=apply(seat,v)
                hull=ConvexHull(field[:,[0,2]])
                signed=-np.max(hull.equations[:,:2]@q[:,[0,2]].T+hull.equations[:,2:3],0)
                results[c+'/'+name+'/'+pose]=dict(arm_to_panel_deg=round(float(angle),2),
                    convex_hull_neck_thigh_mm=signed.round(2).tolist(),z_mm=[round(float(t),2) for t in (field[:,2].min(),field[:,2].max())])
    return results

def pack(dest):
    paths={PREV/'base02.py',PREV/'ledger.py',SH/'bridge.py',SH/'stand.py',SH/'family.json',SH/'project.godot',
           OUTFIT/'base.py',OUTFIT/'reading.py',OUTFIT/'design.json'}
    for d in [D,E]:
        paths.update(p for p in d.iterdir() if p.suffix in ('.py','.gd','.json','.html','.cjs','.md'))
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(paths):z.write(f,f.relative_to(ROOT))

def deliver(store,stages,dest):
    require(CARD==read(D/'card.json'),'external recipes are for fitting only')
    dest=dest.absolute()
    require(not dest.exists() and dest.parent.exists(),'specify a new release folder')
    stage=stages['stand']
    shutil.copytree(stage.path,dest)
    frames=stages['plates']
    (dest/'views').mkdir()
    for path in frames.hashes:
        if path.endswith('.png') and not path.endswith('repeat.png'):
            shutil.copyfile(frames.at(path),dest/'views'/path)
    for side in ['before','after']:
        comp=stages['shoulder']
        for k in comp.hashes:
            if k.startswith(side+'/') and k.endswith('.png'):
                shutil.copyfile(comp.at(k),dest/'views'/('shell_'+side+'_'+Path(k).name))
    shutil.copyfile(stages['film'].at('Плетень.mp4'),dest/'Плетень.mp4')
    (dest/'masters').mkdir()
    for code in CARD['fittings']:
        file=code+'.blend'
        shutil.copyfile(stages['masters'].at(file),dest/'masters'/file)
    shutil.copyfile(D/'index.html',dest/'index.html')
    report=dict(shoulder=stages['shoulder'].result,project='Доля искателя',version='Workshop03',status='этюд для просмотра',run=store.id,
                source=CARD['source'],keys={k:p.key for k,p in stages.items()},proof=stages['proof'].result,
                contacts=[read(stages['proof'].at(key)) for key in stages['proof'].hashes if key.endswith('.json')],
                frame_measurement=screens(stages),light_and_scale=read(frames.at('light.json')),
                units='millimetres, degrees, seconds, pixels. Light arrays are mean luma, P95 luma and mean RGB range on a fixed colour mask.',
                limits='Standalone carry only. No impact, donning, force, cloth or gameplay test.')
    save(dest/'report.json',report)
    pack(dest/'sources.zip')
    files=inventory(dest)
    save(dest/'release.json',dict(files=files,digest=digest(files),job=store.id))
    require(sources(),'source drift')
    return review(dest)

def review(dest):
    target=WORK/('review-'+uuid.uuid4().hex[:10])
    stats=run(dest/'room',target,[dict(id='live',mode=2,time=2.4),dict(id='human',mode=1,lod=True,body=1),
                    dict(id='base',mode=0),dict(id='again',mode=2,time=2.4)],'1440x900',test='keys')
    require('KEYS_OK' in (target/'run.out').read_text('utf8'),'missing keyboard report')
    require(stats['live']['bones']==stats['again']['bones'] and stats['live']['board']==stats['again']['board'],'pose roundtrip failed')
    inspect(dest/'Плетень.mp4')
    return dict(verify(dest),window=target.name)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    args=cli.add_mutually_exclusive_group(required=True)
    args.add_argument('--check',type=Path)
    args.add_argument('--review',type=Path)
    args.add_argument('--deliver',type=Path)
    arg=cli.parse_args()
    if arg.check:print(verify(arg.check))
    elif arg.review:print(review(arg.review))
    else:
        store=Store(WORK/'store')
        stages=work(store)
        shoulders(store,stages)
        plates(store,stages)
        render(store,stages)
        masters(store,stages)
        finish(store,stages)
        print(deliver(store,stages,arg.deliver))
