"""Offline acceptance of registry isolation, inheritance, invalidation and recovery."""
import sys
import uuid
from base02 import *
from ledger import Store
from grading import expand,weapon
from equipment.delivery import revision,sources
from library02 import GROUPS,stock_selection
from builder import settings
from equipment.pipeline import sculta

def check():
    root=fresh(WORK/'tests'/uuid.uuid4().hex[:8])
    catalog=Catalog()
    flags=[]
    def expect_flag(fn):
        try:fn()
        except ValueError:flags.append(1)
        else:raise ValueError('missing refusal')
    names=list(sources())
    new=root/'items.json'
    previous=read(E/'items.json')
    previous['records']['fixture']={'code':'dummy'}
    save(new,previous)
    def replace(name):
        return [(n,new if n==name else v) for n,v in names]
    assert revision()==revision(replace('equipment/items.json'))
    assert revision()!=revision(replace('equipment/primitives.py'))
    b=read(HERE/'family.json')
    inherit=expand(b,'nevod')
    assert inherit['stock']['field']=='willow@1' and inherit['stock']['heart']=='keel@1'
    b['items']['pleten']['lift']=4.1
    assert expand(b,'nevod')['lift']==4.1
    b['items']['pleten']['parent']='nevod'
    expect_flag(lambda:expand(b,'pleten'))
    r=read(HERE/'family.json')
    r['items']['pleten']['sizes']['A']['width']=689
    expect_flag(lambda:expand(r,'pleten'))
    assert weapon(b['profiles']['dagger'],dict(grip=150,blade=250),'C')==dict(grip=190.,blade=310.)
    count=0
    for name in GROUPS:
        case=stock_selection(catalog,name)
        for label,program in case['programs'].items():
            sculta(program,case['parts'],root,name.replace('@','_')+label,SCULTA)
            count+=1
    def trial(value):
        s=Store(root/'store')
        def work(p):
            save(p/'result.json',dict(value=value))
            return {}
        prod=s.run('probe','case',dict(key=value),[HERE/'test02.py'],work)
        s.close({})
        return prod,s.events[0]['reason']
    a,state=trial(1)
    assert state=='new' and trial(1)[1]=='verified'
    a.at('result.json').write_text('{}','utf8')
    fixed,state=trial(1)
    assert state=='invalid' and fixed.path!=a.path and trial(2)[1]=='new'
    return dict(ok=True,recovery=True,isolated=True,rejections=len(flags),stock_meshes=count)
