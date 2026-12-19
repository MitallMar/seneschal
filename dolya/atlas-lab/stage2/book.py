"""Handwritten floor records. Source keys are short. The public interchange uses atlas_*."""
from pathlib import Path
import csv
from collections import Counter
import re

ROOT = Path(__file__).resolve().parent
KIND = dict(plant='растение', fungus='гриб', mineral='минерал', ore='руда', crystal='кристалл',
            fluid='жидкость', part='часть', relic='вещь')
ROLE = dict(hunt='охотник', graze='собиратель', carrion='падальщик')
DANGER = dict(passage='путь', terrain='рельеф', body='живое', water='вода', air='среда', anomaly='аномалия')
SOURCE = {'dead':'остатки тварей','det':'отмершая органика'}

def legacy(name):
    with (ROOT.parent/(name+'.psv')).open(encoding='utf-8') as f:
        return {r.pop('id'):r for r in csv.DictReader(f,delimiter='|')}

def record(keys,values):
    if any((not v or v!=v.strip()) for v in values):
        raise ValueError(f'empty or padded value {values}')
    return dict(zip(keys.split(),values,strict=True))

def add(group,key,**row):
    if key in group: raise ValueError('key reused '+key)
    group[key]=row

def read(partial=False):
    lots0,haz0=legacy('lots'),legacy('hazards')
    fam,sites,zones,animals,lots,hazards = [{} for _ in range(6)]
    for line in (ROOT/'families.psv').read_text(encoding='utf8').splitlines():
        ident,name,shape,habit,levels=line.split('|')
        add(fam,ident,name=name,shape=shape,habit=habit,floors=levels.split())
    for path in sorted((ROOT/'floors').glob('*.field')):
        n=str(int(path.stem))
        for lineno,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
            if not line or line.startswith('#'): continue
            try:
                typ,rest=line.split(' ',1)
                a,*text=rest.split('|')
                k,*p=a.split()
                if typ=='@':
                    add(sites,n,**record('name lead water energy refuge quiet route advice',[a,*text]))
                    continue
                def z(letter):
                    if letter not in 'abc' or len(letter)!=1: raise ValueError('bad zone')
                    return 'z'+n+letter
                if typ=='Z':
                    assert not p
                    add(zones,z(k),floor=n,**record('name terrain test',text))
                    continue
                if typ=='C':
                    f,b,role,food=p
                    add(animals,k,floor=n,family=f,zone=z(b),role=role,diet=food.split(','),
                        **record('name home trace false reaction avoid weak idle cycle',text))
                    continue
                if typ in ('R','L'):
                    if typ=='R':
                        b,kind,c,g,v,t,r,*src=p
                        item=record('name origin sign false method grade spoil below process buyer',text)
                    else:
                        b,*src=p
                        l=lots0[k]
                        kind=next(key for key,val in KIND.items() if val==l['kind'])
                        c,g,v,t,r=(l[i] for i in 'count g ml work_s renew_days'.split())
                        item=record('origin method spoil below buyer',text)
                        item.update({i:l[i] for i in 'name sign false grade process'.split()})
                        item['method']=l['tool']+' · '+item['method']
                    if len(src)>1: raise ValueError('multiple sources')
                    add(lots,k,floor=n,zone=z(b),kind=kind,count=int(c),g=int(g),ml=int(v),
                        work_s=int(t),renew_days=int(r),source=src[0] if src else None,**item)
                    continue
                if typ in ('H','U'):
                    if typ=='H':
                        b,kind,delay,duration=p
                        item=record('name trigger warn boundary effect counter retreat',text)
                    else:
                        b,kind=p
                        h=haz0[k]
                        delay,duration=h['delay_s'],h['active_s']
                        item=record('boundary retreat',text)
                        item.update({i:h[i] for i in 'name trigger warn effect counter'.split()})
                    add(hazards,k,floor=n,zone=z(b),kind=kind,delay_s=int(delay),active_s=int(duration),**item)
                    continue
                raise ValueError('unknown row')
            except Exception as e:
                raise ValueError(f'{path.name}:{lineno} {line[:55]} {e}') from e
    groups=dict(sites=sites,zones=zones,families=fam,animals=animals,lots=lots,hazards=hazards)
    used=set(SOURCE)
    names=set()
    for title,g in groups.items():
        for key,r in g.items():
            assert re.fullmatch('[a-zA-Z0-9_]+',key) and key not in used,key
            used.add(key)
            assert r['name'].casefold().replace('ё','е') not in names, r['name']
            names.add(r['name'].casefold().replace('ё','е'))
            if 'zone' in r: assert zones[r['zone']]['floor']==r['floor']
    for k,l in lots.items():
        assert l['kind'] in KIND and min(l['count'],l['g'],l['ml'],l['work_s'])>0,k
        assert (l['renew_days']==0)==(l['kind'] in ('part','relic')) and l['renew_days']>=0,k
        assert (l['kind']=='part')==bool(l['source']),k
        if l['source']: assert animals[l['source']]['zone']==l['zone'],k
    for k,a in animals.items():
        assert a['role'] in ROLE and a['diet'] and a['floor'] in fam[a['family']]['floors'],k
        for food in a['diet']:
            if food in SOURCE: continue
            target=lots.get(food,animals.get(food))
            assert target and target['floor']==a['floor'] and k!=food,(k,food)
            if food in lots: assert target['kind'] in ('plant','fungus','fluid'),(k,food)
        if a['role']=='hunt': assert any(x in animals for x in a['diet']),k
        if a['role']=='carrion': assert 'dead' in a['diet'],k
    for k,h in hazards.items():
        assert h['kind'] in DANGER and min(h['delay_s'],h['active_s'])>0,k
    for n in sites:
        here=lambda g:[v for v in g.values() if v['floor']==n]
        assert Counter(x['family'] for x in here(animals))==Counter(k for k,f in fam.items() if n in f['floors']),n
        assert set(a['role'] for a in here(animals))==set(ROLE),n
        assert len(here(zones))==3 and len(here(lots))==8 and len(here(hazards))==3,n
        assert len({h['zone'] for h in here(hazards)})==3,n
    if not partial:
        assert len(sites)==15 and len(animals)==108 and len(fam)==36
        for name in ('sites','animals','lots','hazards'):
            assert legacy(name).keys()<=groups[name].keys()
    return groups
if __name__=='__main__':
    if not __debug__: raise RuntimeError('No -O')
    print({k:len(v) for k,v in read(partial=True).items()})
