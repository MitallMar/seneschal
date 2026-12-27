"""Package tested files only, preserve frozen source scripts and evidence."""
from pathlib import Path
import sys, shutil, zipfile
from bridge import HERE, BODIES, FAMILY, BASE, KIT, ART, save, read, require, fresh, sha, Catalog
from equipment.delivery import sources,verify,revision
from PIL import Image

def copy(file,dest):
    require(not dest.exists() and file.is_file(),str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(file,dest)
    require(sha(file)==sha(dest),'copy mismatch '+dest.name)

def pack(root):
    bundle=fresh(root/'source')
    for name in ['bridge.py','forge.py','atelier.py','forms.py','family.json','pigment.py','panel.pyw','bounds.py']:
        copy(HERE/name,bundle/name)
    for name,path in sources():
        copy(path,bundle/'scripts'/name)
    members=[p for p in bundle.rglob('*') if p.is_file()]
    archive=root/'Shield01.zip'
    with zipfile.ZipFile(archive,'x') as out:
        for path in sorted(members):
            out.writestr(zipfile.ZipInfo(path.relative_to(bundle).as_posix()),path.read_bytes(),
                         compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as kit:
        require(not kit.testzip() and len(kit.namelist())==len(members),'damaged sources')
        for path in members:
            require(kit.read(path.relative_to(bundle).as_posix())==path.read_bytes(),str(path))
    print('Package',len(members),sha(archive))

def checks(root,tests):
    frames=tests/'gallery02'
    regress=read(tests/'range02/bounds.json')
    hold=read(tests/'cooked03.json')
    proof=read(frames/'proof.json')
    cat=Catalog()
    kit=read(cat.file(KIT,'summary'))['figures']
    require(sha(frames/'observations.json')==proof['observations_sha256'],'camera data')
    for n,h in regress['source'].items():require(sha(HERE/n)==h,'changed boundary '+n)
    for n in ('shield.gd','project.godot'):require(sha(HERE/n)==sha(root/'room'/n),'scene drift')
    cells=fresh(root/'checks')
    paths={'bounds.json':tests/'range02/bounds.json','hold.json':tests/'cooked03.json',
           'observations.json':frames/'observations.json','requests.json':frames/'requests.json','proof.json':frames/'proof.json'}
    for dest,path in paths.items():copy(path,cells/dest)
    for f in read(frames/'requests.json'):
        if 'mask' not in f:
            name=f['id']+'.png'
            copy(frames/name,root/'frames'/name)
    report={'base':BASE,'outfit':KIT,'sha256':{k:sha(p) for k,p in paths.items()},'items':{},'sources':{}}
    for code in FAMILY:
        folder=root/'items'/code
        data=verify(folder)
        require(data['source_sha256']==revision(),'different workshop sources')
        for n,h in data['builder'].items():require(sha(HERE/n)==h,'changed '+n)
        r=read(folder/'recipe.json')
        require(regress['cases'][code+'-0']['raw']==r['checks'],'wrong reference')
        for img in ('steel.png','special.png'):
            with Image.open(folder/'coat'/img) as im:
                require(im.size==(768,768) and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),'icon')
                box=im.getbbox()
                require(min(box[:2])>=2 and max(box[2:])<766,'cropped')
        masks=[]
        for w in (16,32):
            masks.append(proof['visibility'][code+'_orc_m_lod_field'+str(w)])
        n=pairs=0
        distances=[]
        controls=[]
        for body in BODIES:
            for tag in ('detail','lod'):
                src=hold[body+'/'+tag]
                require(src['actor_sha']==kit[body][tag]['sha256'],'different actor')
                h=data['files']['coat/steel'+('_lod' if tag=='lod' else '')+'.glb']
                for clip,k in [('Watch',321),('Grasp',241)]:
                    a=src['motions'][clip]
                    b=a['shields'][code]
                    require(a['samples']==k and b['sha']==h and not b['crossings'] and b['control']>0,'failed fit')
                    distances.extend([b['closest_grip_mm'],b['worst_grip_mm']])
                    controls.append(b['control'])
                    n+=k
                    pairs+=k*len(src['meshes'])
        report['items'][code]=dict(tested=n,compared=pairs,control_min=min(controls),
                 nearest_glove_samples_mm=[min(distances),max(distances)],fields=masks,
                 parts=[t['parts'] for t in r['checks'].values()],tris=proof['mesh'][code],
                 cant=r['cant'],sha256=sha(folder/'report.json'))
    for key in ('glb','lod','view'):cat.file(BASE,key)
    report['sources']=cat.inputs
    save(cells/'series.json',report)
    print('Accepted',report['items'])

if __name__=='__main__':
    root,tests=map(Path,sys.argv[1:3])
    checks(root,tests)
    pack(root)
