"""Build the three shield families on the existing Equipment Workshop, with no global registration."""
import argparse, sys, subprocess, time, json
from pathlib import Path
from bridge import FAMILY, HERE, BLENDER, SCULTA, require, save, read, sha, fresh, Catalog
from equipment.pipeline import sculta, Pipeline, run_logged
from equipment.compare import compare
from forms import recipe, Shield

def make_raw(code, path, changes):
    r=recipe(code,changes)
    r['checks']={}
    r['parts']={}
    for s in ('','_lod'):
        model=Shield(r,bool(s))
        key='raw'+s
        scene=model.program()
        r['checks'][key]=sculta(scene,model.parts,path,key,SCULTA)
        for name in model.parts:
            material,assembly=name.split('_',1)
            part=r['parts'].setdefault(name,{'part':assembly.rstrip('0123456789'),
                                      'material':material,'lod':False})
            part['lod'] |= bool(s)
    save(path/'recipe.json',r)
    return r

def job(folder,op):
    log=folder/(op+'.log')
    cmd=[BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '--python',HERE/'atelier.py','--',op,folder]
    with log.open('xb') as f:
        p=run_logged(cmd,f)
    out=log.read_text('utf-8',errors='replace')
    require(p.returncode==0 and 'SHIELD_OK '+op in out, str(log)+'\n'+out[-1100:])

def build(ref,path,changes=None,finish=False,audit=False):
    require(subprocess.check_output([SCULTA,'--version']).decode().strip()=='sculta 0.5.1',
            'needs Sculta 0.5.1')
    code=ref
    source=None
    cat=None
    if ref not in FAMILY:
        cat=Catalog()
        source,_=cat.resolve(ref)
        prior=read(cat.file(source,'recipe'))
        code=prior['code']
        require(code in FAMILY and all(prior[k]==v for k,v in FAMILY[code]['base'].items()),
                'recipe is not the selected master')
    path=fresh(path)
    pipe=Pipeline(SCULTA)
    pipe.stage('raw',make_raw,code,path,changes)
    if audit or finish:
        pipe.stage('audit',job,path,'audit')
    if finish:
        pipe.stage('coat',job,path,'coat')
        pipe.stage('reopen',job,path,'reopen')
        pipe.stage('icons',job,path,'icons')
    compared={}
    if source and not changes:
        # Same slot contract as the hand tools. Use the existing checker for both LODs and finishes.
        from equipment.compare import pixels
        require(read(path/'recipe.json')==prior,'recipe drift')
        for s in ('','_lod'):
            for slot,f in [('sculta'+s,'raw'+s+'.sculta'),('raw'+s,'raw'+s+'.glb')]+(
                 [('lod' if s else 'glb','coat/steel'+s+'.glb'),
                  ('special'+s,'coat/special'+s+'.glb')] if finish else []):
                require(sha(cat.file(source,slot))==sha(path/f),'different '+slot)
                compared[slot]='sha256'
        if finish:
            for slot,label in [('icon','steel'),('icon_special','special')]:
                d=pixels(cat.file(source,slot),path/'coat'/(label+'.png'))
                require(max(d['max_rgba'])<=1,'icon drift')
                compared[slot]=d
    return pipe.report(path,cat,item=ref,family=code,variant=changes or {},finished=finish,
                       geometry_audit=audit or finish,comparison=compared,
                       builder={n:sha(HERE/n) for n in ('bridge.py','family.json','forms.py','forge.py','atelier.py','pigment.py') if (HERE/n).is_file()})

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('code',help='E35, E12, E36, all, DI-xxxx@version')
    a.add_argument('out',type=Path)
    a.add_argument('--set',dest='changes',action='append',default=[])
    a.add_argument('--audit',action='store_true')
    a.add_argument('--finish',action='store_true')
    args=a.parse_args()
    settings={}
    for x in args.changes:
        key,sep,val=x.partition('=')
        require(key not in settings and sep,'invalid or duplicate parameter')
        settings[key]=float(val)
    many=args.code=='all'
    if many:
        require(not settings,'use --set on a single item')
        fresh(args.out)
    for code in (FAMILY if many else [args.code]):
        path=args.out/code if many else args.out
        receipt=build(code,path,settings,args.finish,args.audit)
        print(code, path, receipt['seconds'],receipt['comparison'],flush=True)
