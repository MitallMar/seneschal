"""Isolated Blender worker. One worklist per cache miss or local batch."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base02 import *
import bpy

def fit(data,dest):
    from wear import mounted,audit
    report={}
    for row in data:
        file=Path(row['file'])
        require(sha(file)==row['sha'],'input changed before contact test')
        actor=ROOM/row['body']/(row['lod']+'.glb')
        require(sha(actor)==row['actor'],'outfit drift')
        shield=mounted(row['code'],file)
        entry=audit(row['body'],row['lod'],{'item':shield},row['step'],row['step']!=.5)
        report[row['body']+'/'+row['lod']]=entry
    save(dest/'hold.json',report)

def run(job,path):
    require(bpy.app.version==(5,2,1) and __debug__,'Blender 5.2.1 required')
    spec=read(path/'input.json')
    if job=='fit':
        fit(spec['poses'],path)
    elif job=='coat':
        from equipment.atlas import Finish,finish
        from pigment02 import painter
        from forms import MATERIALS
        finish(Path(spec['raw']),path/'coat',Finish(MATERIALS,painter(spec),large=2048,small=512))
        from equipment.backend import reopen
        reopen(path)
    elif job=='icons':
        from equipment.icons import weapons
        weapons(path/'coat',0)
    elif job=='reopen':
        from equipment.backend import reopen
        reopen(path)
    elif job=='audit':
        from atelier import audit
        audit(path)
    else: raise ValueError(job)
    print('W02_DONE',job,flush=True)

if __name__=='__main__':
    method,*paths=sys.argv[sys.argv.index('--')+1:]
    for p in paths:run(method,Path(p))
