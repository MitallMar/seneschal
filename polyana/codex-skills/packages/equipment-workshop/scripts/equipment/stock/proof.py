"""Demonstrate the same part ID across different donor types, keeping originals intact."""
from .compose import *
SAMPLES={
    'hammer':('E31/brus',(-46,414,.46,.7),(-75,414)),
    'shield':('E35',(0,-124,.82,1.3),(52,-114)),
    'greave':('EQ14',(-19,180,.40,.85),(-24,135)),
    'axe':('E05/ples',None,(24,335)),
    'sword':('E02',None,(41,88)),
    'band':('EQ17',None,(75,1040))
}
def prove(path,out):
    db=payload(path/'stock.js','equipmentStock')
    require(db['cards']['DT-0003']['ref']=='pass-mark@1' and db['cards']['DT-0004']['ref']=='pin@1','wrong ledger')
    fresh(out)
    info={}
    for name,(host,mark,pin) in SAMPLES.items():
        data=dict(schema='equipment.mix/1',revision=db['revision'],base=host,add=[])
        if mark:data['add'].append(dict(part='DT-0003',ray=mark[:2],scale=mark[2],penetration=mark[3]))
        data['add'].append(dict(part='DT-0004',ray=pin,penetration=1.1))
        info[name]=emit(path,out/name,data,LEVELS)
    blender('validate_blend.py',[out],out/'run.log')
    results=read(out/'measure.json')
    require(len(results)==12 and sum(map(len,results.values()))==18,'missed contact')
    return dict(contacts=18,controls=18,strict=sum(r['sculta'] for proof in info.values() for r in proof.values()))
