"""Offline reproduction of the two frozen fits. No writes in the library.
Run after verifying the trusted code slot and unpacking the Bracer02 archive.
"""
import argparse,json,sys,subprocess,hashlib,time,shutil
from pathlib import Path
src=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def assemble(data,out,blender):
    lock=json.loads((data/'rebuild.json').read_text('utf8'))
    for f,ref in lock['inputs'].items():
        assert sha(data/f)==ref, f
    out.mkdir(exist_ok=False,parents=True)
    stats={}
    def invoke(tag,cmd,marker):
        t=time.perf_counter()
        log=out/(tag+'.txt');err=out/(tag+'.err')
        with log.open('wb') as stdout,err.open('wb') as stderr:
            p=subprocess.run(cmd,stdout=stdout,stderr=stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if p.returncode or marker not in log.read_text('utf8',errors='replace') or err.stat().st_size:
            raise RuntimeError(f'{tag} failed ({p.returncode}): {log} {err}')
        stats[tag]=round(time.perf_counter()-t,3)
    py=[sys.executable,'-B','-X','utf8']
    for key in ('seat','crest'):
        invoke(key,[*py,src/'forge02.py',data/'pattern.json',out/key,'--recess',str(int(key=='seat'))],'BR_E18')
    invoke('finish',[blender,'-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1',
           '--python',src/'surface.py','--',data,out/'seat',out/'crest'],'BR_COAT crest')
    invoke('drive',[*py,src/'drive.py',out/'seat'],'steel_lod.glb')
    for key in ('straps.json','plain.json'):shutil.copyfile(data/key,out/'seat'/key)
    bad=[];seen={}
    for rel,expected in lock['outputs'].items():
        target=out/rel
        value=sha(target)
        if value!=expected:bad.append(rel)
        seen[rel]=value
    for suit in ['seat','crest']:assert (out/suit/'coat/edit.blend').stat().st_size>10000
    (out/'repeat.json').write_text(json.dumps(dict(seconds=stats,sha256=seen,mismatch=bad),indent=1))
    print('BR_REPEAT',len(seen),'outputs',stats,'differences',bad)
    if bad:raise SystemExit(2)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('out',type=Path);a.add_argument('--data',type=Path,default=src.parent/'data')
    a.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    p=a.parse_args();assemble(p.data,p.out,p.blender)
