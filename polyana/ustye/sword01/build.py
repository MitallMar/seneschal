"""Standalone E28 recipe, shared workshop backend, fresh output per invocation."""
import argparse
from pathlib import Path
import subprocess
import sys
import zipfile

HOME = Path(__file__).resolve().parent
SCRIPTS = HOME.parent.parent/'codex-skills/packages/equipment-workshop/scripts'
sys.path[:0] = [str(HOME), str(HOME if (HOME/'equipment').is_dir() else SCRIPTS)]
from equipment.common import fresh, read, require, save, sha, SUFFIXES, FROZEN_SCULTA
from equipment.delivery import sources, verify
from equipment.pipeline import Pipeline, sculta, run_logged
from skopa import BASE, Sword, DONOR, GROUPS


def check_sources():
    from equipment.catalog import Catalog
    cat = Catalog()
    # Read-only verification against the original DI. No archived code is run.
    cat.file('DI-0083@E02_model01', 'glb')
    cat.file('DI-0097@v02', 'actor_lod')
    for s in SUFFIXES:
        key = 'sculta'+s
        body = cat.file(DONOR,key).read_text('utf8').splitlines()
        axe = cat.file('DI-0104@v01',key).read_text('utf8').splitlines()
        sword = Sword(BASE, bool(s))
        sword.scene()
        for k, bodypart in sword.parts.items():
            if k in ('Hide_grip','Wrap_seam','Bronze_ferruleup','Bronze_ferruledown','Iron_gripstop'):
                require(k+' = '+bodypart in body, 'changed donor '+k)
        require(any('Iron_stamp' in l for l in axe), 'axe maker mark')
    return cat


def process(p, out, script):
    cmd = [p.blender,'-b','--factory-startup','--disable-autoexec','-t','4','--python-exit-code','1',
           '--python', HOME/(script+'.py'), '--', out, sys.path[1]]
    log = out/(script+'.log')
    with log.open('xb') as f:
        run = p.stage(script, run_logged, cmd, f)
    msg = log.read_text('utf8', errors='replace')
    require(run.returncode == 0 and 'SKOPA_OK' in msg, msg[-1250:])


def archive(root):
    files = dict(sources())
    for name in ('build.py','skopa.py','finish.py','studio.py','viewer.js','index.html','publish.cjs','test.cjs','card.py'):
        files[name] = HOME/name
    for name in ('recipe.json','parts.json','report.json','tool.json'):
        files['run/'+name] = root/name
    out = root/'skopa-source.zip'
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for name,path in sorted(files.items()):
            z.write(path,name)
    with zipfile.ZipFile(out) as z:
        require(not z.testzip() and all(z.read(k)==f.read_bytes() for k,f in files.items()),'bad archive')


def build(args):
    p = Pipeline(FROZEN_SCULTA)
    require(subprocess.check_output([p.cli,'--version']).strip()==b'sculta 0.5.1','Sculta version')
    cat = None if args.portable else check_sources()
    out = fresh(args.out).resolve()
    r = dict(BASE, half=args.half, tip=args.tip, hook=args.hook, tool='Sculta 0.5.1',
             axes='mm, Z toward point, face -Y, GLB m Y up', donor=DONOR, checks={})
    book = {}
    for suffix in SUFFIXES:
        k = 'raw'+suffix
        model = Sword(r, bool(suffix))
        scene = p.stage('assembly',model.scene)
        r['checks'][k] = p.stage('sculta',sculta,scene,model.parts,out,k,p.cli)
        book[k] = model.groups
        r['anchors_mm'] = model.anchors
        print(k,r['checks'][k],flush=True)
    save(out/'parts.json',book)
    save(out/'recipe.json',r)
    p.blender_job('audit',out,'E28')
    if not args.raw:
        process(p,out,'finish')
        p.blender_job('reopen',out,'E28')
        process(p,out,'studio')
    p.report(out,cat,groups=GROUPS,finished=not args.raw, builder={f.name:sha(f) for f in HOME.glob('*.py')})
    verify(out)
    if args.pack:
        archive(out)
    print('OK',out, p.seconds)


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('out')
    for k in ('half','tip','hook'):
        a.add_argument('--'+k,type=int,default=BASE[k])
    for k in ('raw','portable','pack'):
        a.add_argument('--'+k,action='store_true')
    build(a.parse_args())
