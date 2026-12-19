"""Compile both editions and the integration contract. Does not read the user's game."""
from pathlib import Path
import csv
import json
import runpy
import sys
import hashlib
from collections import Counter
import math
from copy import deepcopy
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parent
def module(name):
    return SimpleNamespace(**runpy.run_path(str(ROOT/(name+'.py'))))
B,C,P,I=map(module,['book','cycle','places','incidents'])
def load():
    b=B.read()
    b['web']=C.read_web(b)
    b['rules']=P.rules(b)
    b['examples']=P.fixtures(b)
    b['events']={k:P.fixture(b,k,'hazards')['proof'] for k in b['hazards']}
    b['scenes']={'scene'+str(i):row for i,row in enumerate(I.routes(b),1)}
    b['modes']=C.MODES
    b['results']=C.experiments(b)
    b['categories']=dict(lots=B.KIND,hazards=B.DANGER,animals=B.ROLE)
    b['inputs']=B.SOURCE
    b['routes']=B.legacy('routes')
    for r in b['routes'].values():
        for key in ('out_m','back_m','detour_m'):
            r[key]=[int(x) for x in r[key].split()]
        r['base_s']=sum(r['out_m'])+sum(r['back_m'])+I.duration(I.job(b['lots'][r['lot']]))
        r['loop_s']=sum(r['out_m'])+sum(r['detour_m'])+I.duration(I.job(b['lots'][r['lot']]))
    b['jobs']={k:[I.job(l,i) for i in range(3)] for k,l in b['lots'].items()}
    b['units']={'g':'г нетто на партию','ml':'мл укладки партии без общей тары','s':'игровые секунды',
                'm':'метры','day':'игровые сутки','count':'единицы в партии','renew_days':'минимум до возможности возврата, 0 для разовых'}
    return b

# Explicit field projection, including the text index. No link to director's edition.
PUBLIC={
  'sites':'name lead quiet route advice',
  'zones':'name floor terrain test',
  'families':'name shape floors',
  'animals':'name floor zone family home trace false reaction avoid weak',
  'lots':'name floor zone kind count g ml work_s sign false method grade spoil below process buyer source',
  'hazards':'name floor zone warn boundary effect counter retreat',
  'web':'question judgement'}
def field(b):
    out={g:{k:{f:v[f] for f in keys.split()} for k,v in b[g].items()} for g,keys in PUBLIC.items()}
    out['categories']={'lots':b['categories']['lots']}
    return out

SINGLE=set('floor zone family source quarry root grazer hunter scavenger competitor hazard to lot target from substrate'.split())
MANY=set('floors diet links habitats local_lots local_animals risks'.split())
DIRECT=set('sites zones families animals lots hazards inputs scenes events web rules examples jobs routes'.split())
def tag(s): return 'atlas_'+s if s is not None and s not in ('quiet','route') else s
def export(data):
    def row(obj,key=None):
        if isinstance(obj,dict): return {k:row(v,k) for k,v in obj.items()}
        if isinstance(obj,list): return [tag(v) if key in MANY else row(v) for v in obj]
        if key in SINGLE and (isinstance(obj,str) or obj is None): return tag(obj)
        if key=='token': return tag(obj)
        return obj
    result={}
    for group,tab in data.items():
        if group=='results':
            result[group]={tag(k):{tag(i):row(r) for i,r in v.items()} for k,v in tab.items()}
        elif group in DIRECT or group=='modes':
            result[group]={tag(k):row(v) for k,v in tab.items()}
        else: result[group]=row(tab)
    result['schema']='atlas_2.0'
    return result

def require(expr,reason):
    if not expr: raise AssertionError(reason)
def tests(b):
    stats=Counter()
    for n,rule in b['rules'].items():
        live=rule['local_animals']
        stocks={k:1 for k in rule['local_lots']}
        legal=P.allowed_sources(b,n,stocks,{'dead':1,'det':1},live)
        assert set(live)<=legal
        assert not P.allowed_sources(b,n,{},dict(dead=0,det=0),live)
        sample=b['examples'][n]
        w=b['web'][n]
        core=P.allowed_sources(b,n,{w['root']:1},{},[w['grazer'],w['hunter']])
        assert P.validate_group(b,sample,core)=='ok'
        assert P.validate_group(b,sample[1:],core)=='missing_quiet'
        assert P.validate_group(b,sample,set())=='food'
        stats['local_food_checks']+=1
        stats['negative_placements']+=2
        for g in ('animals','lots','hazards'):
            for k in rule[{'animals':'local_animals','lots':'local_lots','hazards':'risks'}[g]]:
                p=P.fixture(b,k,g)
                assert P.eval_slot(b,p,legal)=='ok'
                stats['valid_placements']+=1
                def reject(code,**changes):
                    got=P.eval_slot(b,dict(p,**changes),legal)
                    require(got==code,(k,code,got))
                    stats['negative_placements']+=1
                reject('habitat',floor=w['to'])
                reject('rest',zone='quiet')
                if g=='lots':
                    reject('stock',count=-1)
                    reject('stock',count=1.5)
                    l=b[g][k]
                    if not l['renew_days']:
                        reject('stock',count=2)
                        reject('carcass' if l['source'] else 'history',proof={})
                        assert P.validate_group(b,[sample[0],p,p],legal)=='duplicate'
                        stats['negative_placements']+=1
                        if l['source']:
                            reject('carcass',proof=dict(p['proof'],state='alive'))
                            reject('carcass',proof=dict(p['proof'],**{'from':'unknown'}))
                            dead=C.Remains(l['source'],1)
                            assert not dead.claim('unknown',0)
                            assert dead.claim(l['source'],0) and not dead.claim(l['source'],0)
                            assert not C.Remains(l['source'],1).claim(l['source'],1)
                            stats['part_checks']+=1
                        try: C.Stock(1,0)
                        except ValueError: pass
                        else: raise AssertionError('free regeneration')
                    else:
                        reject('substrate',proof={})
                        s=C.Stock(1,l['renew_days'])
                        assert len(s.pull(2,'crew',0))==1 and not s.pull(1,'other',0)
                        assert not s.grow(l['renew_days']-1)
                        assert s.grow(l['renew_days']) and not s.grow(10**6)
                        stats['cooldowns']+=1
                    jobs=b['jobs'][k]
                    assert jobs[1]['g']==l['g'] and jobs[1]['ml']==l['ml'] and jobs[1]['count']==l['count']
                    assert jobs[0]['work_s']>jobs[1]['work_s']>jobs[2]['work_s']
                    assert all(min(j.values())>0 for j in jobs) and I.job(l,tool=False) is None
                if g=='animals':
                    reject('range',proof=dict(corridor=True))
                    reject('range',proof=dict(shelter=True))
                    assert P.eval_slot(b,p,set())=='food'
                    stats['negative_placements']+=1
                if g=='hazards':
                    proof=deepcopy(p['proof'])
                    reject('trigger',proof={})
                    reject('link',proof=dict(proof,anchors=[]))
                    proof['anchors'][-1]['quiet']=True
                    reject('rest',proof=proof)
                    if len(proof['anchors'])>1:
                        proof['anchors'][-1]['xy_m']=proof['anchors'][0]['xy_m']
                        reject('coincident',proof=proof)
        a=b['results']
        for mode,results in a.items():
            series=results[n]['series']
            assert len(series)==len(C.DAYS) and [r['day'] for r in series]==list(C.DAYS)
            for r in series:
                assert r['quarry']+r['crew']+r['other']==5+r['recovered']
                assert r['root']+r['crew_root']+r['other_root']==6+r['root_recovered']
                stats['snapshots']+=1
        assert a['quiet'][n]['series'][-1]['quarry']==5
        assert a['quiet'][n]['series'][-1]['quality']=='выдержанная'
        assert a['strip'][n]['series'][1]['quarry']==0 and a['strip'][n]['series'][1]['affected']
        assert a['rivals'][n]['series'][1]['other']>0 and a['rivals'][n]['series'][1]['observed_rival']
        assert a['dry'][n]['series'][-1]['recovered']==0 and a['dry'][n]['series'][-1]['root_recovered']==0
        assert a['loss'][n]['series'][-1]['hunter']==0
        assert a['loss'][n]['series'][-1]['prey']>a['regular'][n]['series'][-1]['prey']
        assert a['strip'][n]['totals']['moved']>0
        adjacent=C.run(b,'strip',only=n)
        assert adjacent[w['to']]['totals']['shared']>0
        stats['cross_floor_trials']+=1
    assert b['results']==C.experiments(b)
    for k,j in b['scenes'].items():
        for ref in j['links']:
            assert (b['animals']|b['lots']|b['hazards']).get(ref),ref
    for g,keys in [('animals','trace avoid weak idle cycle'),('lots','sign method buyer below'),('hazards','warn retreat boundary')]:
        for key in keys.split():
            counts=Counter(r[key].lower().replace('ё','е') for r in b[g].values())
            require(max(counts.values())==1,(g,key,counts.most_common(2)))
            stats['unique_columns']+=1
    assert [I.rail(b,x)['home_s'] for x in ('carry','drop','skip','detour')]==[2070,2060,1820,1900]
    assert I.rail(b,'carry',stock=False)['ore_g']==0 and not I.rail(b,'detour',cart=1105)['visible']
    assert I.rail(b,'carry',lesson=True)['home_s']==2150
    assert len({I.bridge('pair',True,False),I.bridge('step',True,False),I.bridge('step',False,True),I.bridge('step',True,True)})==4
    assert [I.dam(b,3,t) for t in (15,16,112,130,185)]==['проседание гребня','волна в рукаве','целые корни на воде','заваливает подход','нужен верхний обход']
    assert I.dam(b,2,130)=='проход свободен'
    for side,opposite in [('ближняя','дальняя'),('дальняя','ближняя')]:
        for t in range(480,491):
            for observer in (side,opposite,'ил'):
                for joined in (False,True):
                    for clear in (False,True):
                        obs,danger=I.shore(b,t,480,side,observer,joined,clear)
                        assert danger==(joined and observer==opposite and 485<=t<489)
                        if not clear: assert obs=='нет обзора'
                        stats['shore_trials']+=1
    assert I.duration(I.job(b['lots']['arc'],2))==288
    assert I.duration(I.job(b['lots']['saltmilk']))+43==199
    assert I.duration(I.job(b['lots']['edgewater']))+20+140+192==510
    assert [r['base_s'] for r in b['routes'].values()]==[2020,515,845,1240]
    # Injection test for every non-whitelisted attribute, including the full search corpus.
    probe=deepcopy(b)
    sentinel='НЕ_ПОКАЗЫВАТЬ_СЕКРЕТ_МЕСТА'
    for g,tab in probe.items():
        if g not in PUBLIC:
            if g!='categories': probe[g]=sentinel
            continue
        for row in tab.values():
            row['extra']=sentinel
            for key in row.keys()-set(PUBLIC[g].split()):
                row[key]=sentinel
                stats['hidden_fields']+=1
    assert field(probe)==field(b)
    for n,rr in b['rules'].items():
        assert rr['quiet']==b['sites'][n]['quiet']
    return dict(stats)

def write_json(path,d):
    path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    if not __debug__: raise RuntimeError('No -O')
    b=load()
    checks=tests(b)
    print(checks)
    if len(sys.argv)>1:
        out=Path(sys.argv[1]).resolve(strict=True)
        for name,rows in [('atlas',b),('field',field(b))]:
            data=export(rows)
            write_json(out/(name+'.json'),data)
            ui='director' if name=='atlas' else 'field'
            payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
            page=(ROOT/'shell.in').read_text(encoding='utf8')
            for token,file in [('STYLE','paper.css'),('EDITION',ui+'.js'),('APP','atlas.js')]:
                page=page.replace('@'+token+'@',(ROOT/file).read_text(encoding='utf8'))
            page=page.replace('@TITLE@','Книга разработчика' if ui=='director' else 'Книга капитана').replace('@JSON@',payload)
            if ui=='field':
                hidden=[r[f] for g,p in PUBLIC.items() for r in b[g].values() for f in r.keys()-set(p.split()) if isinstance(r[f],str) and len(r[f])>24]
                leaked=[s for s in hidden if s in page]
                assert not leaked,leaked[:3]
                checks['withheld_strings']=len(hidden)
            assert json.loads(payload)==data
            (out/('Director.html' if name=='atlas' else 'Atlas.html')).write_text(page,encoding='utf8')
        write_json(out/'checks.json',checks)
        with (out/'ids.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';')
            writer.writerow(['Группа','Ключ I','Ключ II','Название II','Основной ярус II'])
            for g in ('sites','lots','animals','hazards','routes'):
                for key in B.legacy(g):
                    r=b[g][key]
                    writer.writerow([g,tag(key),tag(key),r.get('name',r.get('task')),r.get('floor',key)])
            for src,dst in [('грызуны','gnaw'),('ловчие','hear'),('панцирные','draggers')]:
                writer.writerow(['families',tag(src),tag(dst),b['families'][dst]['name'],''])
        print('Ready',checks['withheld_strings'],'private strings checked')
