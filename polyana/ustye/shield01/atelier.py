"""Shield-specific colour fields and shared Workshop geometry and GLB checks for Blender."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from bridge import read,save,require
from forms import MATERIALS
import bpy
import numpy as np
from equipment.backend import geometry,reopen

def audit(path):
    geometry(path,read(path/'recipe.json')['code'])
    from equipment.audit import load
    report={}
    for s in ('','_lod'):
        parts=load(path/('raw'+s+'.glb'))
        pairs=[('Wrap_palm','Iron_hook_'+k) for k in ('cap','base')]
        pairs += [('Iron_hook_'+k,'Iron_seat_'+k) for k in ('cap','base')]
        for a,b in pairs:
            require(parts[a][0].overlap(parts[b][0]),'open mount '+a+' / '+b)
        surf=[v for k,(_,v,_) in parts.items() if not k.startswith(('Wrap_palm','Brass_stop','Iron_hook'))]
        from mathutils import Vector
        hits=[]
        for x in (-48,0,48):
            for z in (-48,0,48):
                first=min((p[0].ray_cast(Vector((x/1000,0,z/1000)),Vector((0,-1,0)),.4)[3],k)
                    for k,p in parts.items() if k!='Wrap_palm' and
                    p[0].ray_cast(Vector((x/1000,0,z/1000)),Vector((0,-1,0)),.4)[0] is not None)
                hits.append(round(1000*first[0],3))
        require(min(hits)>80,'insufficient room behind board')
        report[s or 'detail']={'contact':pairs,'depth_9_mm':hits}
    save(path/'joint.json',report)

def run(op,path):
    require(bpy.app.version==(5,2,1) and __debug__,'Blender 5.2.1, checks enabled')
    if op=='audit':
        audit(path)
    elif op=='coat':
        from equipment.atlas import Finish,finish
        from pigment import paint
        finish(path,path/'coat',Finish(MATERIALS,paint,large=2048,small=512))
    elif op=='reopen':
        reopen(path)
    elif op=='icons':
        from equipment.icons import weapons
        weapons(path/'coat',0)
    else:
        raise ValueError(op)
    print('SHIELD_OK',op,flush=True)

if __name__=='__main__':
    op,*args=sys.argv[sys.argv.index('--')+1:]
    for path in args:
        run(op,Path(path))
