"""python -I -B build.py [output directory]"""
import csv, json, sys, runpy
from pathlib import Path
from copy import deepcopy

base = Path(__file__).resolve().parent
def read(name):
    with (base/(name+'.psv')).open(encoding='utf8') as f:
        rows=list(csv.DictReader(f,delimiter='|'))
    for r in rows:
        assert None not in r and all(r.values()), r
        for k,v in r.items():
            if k in ('lots','out_m','back_m','detour_m'):
                r[k]=[int(x) if x.isdigit() else x for x in v.split()]
            elif v.isdigit() and k!='id':
                r[k]=int(v)
    assert len(set(r['id'] for r in rows))==len(rows)
    return {r.pop('id'):r for r in rows}

data={k:read(k) for k in ('sites','animals','lots','hazards','routes')}
S,A,L,H,R=data.values()
zones={'сухой шов':'iron chalk leaf seam heart','сырой край':'felt cup reed lid','сток':'oil brine',
       'гнездо породы':'wick rose bell lens','утрата':'pin','останки':'tooth skin plate'}
for zone,ids in zones.items():
    for key in ids.split():
        L[key]['zone']=zone
for i,s in S.items():
    s['band']='верх' if int(i)<=3 else 'середина' if int(i)<=8 else 'глубина' if int(i)<=12 else 'у ядра'
    s['zones']=sorted(set(L[x]['zone'] for x in s['lots']))
data['placements']=[
 dict(floor=1,zone='тишь',lot=None,stock=0,animal='none',hazard=None),
 dict(floor=1,zone='сухой шов',lot='iron',stock=1,animal='none',hazard=None),
 dict(floor=1,zone='проход',lot=None,stock=0,animal='scrape',hazard='dust'),
 dict(floor=2,zone='сток',lot='oil',stock=1,animal='none',hazard='cart'),
 dict(floor=4,zone='гнездо породы',lot='rose',stock=1,animal='ear',hazard='reply'),
 dict(floor=8,zone='сухой шов',lot='seam',stock=2,animal='drag',hazard='cross')]
def valid(p):
    s=S[str(p['floor'])]
    x=p['lot']
    if p['zone']=='тишь':
        return not x and not p['stock'] and p['animal']=='none' and not p['hazard']
    if p['animal'] not in ('none',s['animal']) or p['hazard'] not in (None,s['hazard']):
        return False
    if not x:
        return p['zone']=='проход' and p['stock']==0
    return (x in s['lots'] and L[x]['zone']==p['zone'] and 0<=p['stock']<=2
            and (L[x]['renew_days']>0 or (p['stock']<=1 and p['animal']=='none'
            and (x=='pin' or A[s['animal']]['part']==x))))

def check():
    assert set(S)==set(map(str,range(1,16)))
    assert set().union(*(s['lots'] for s in S.values()))==set(L)
    assert {s['hazard'] for s in S.values()}==set(H)
    assert {s['animal'] for s in S.values()}==set(A)|{'none'}
    for s in S.values():
        assert len(set(s['lots']))==len(s['lots'])
        parts=[x for x in s['lots'] if L[x]['kind']=='часть']
        assert parts==([] if s['animal']=='none' else [A[s['animal']]['part']])
    for l in L.values():
        assert min(l[k] for k in ('g','ml','count','work_s'))>0
        assert (l['renew_days']==0)==(l['kind'] in ('часть','вещь'))
    for r in R.values():
        assert r['lot'] in S[str(r['floor'])]['lots']
        assert r['out_m'][::-1]==r['back_m'] and len(r['path'].split(' → '))==len(r['out_m'])+1
        assert min(r['back_m']+r['detour_m'])>0
    P=data['placements']
    assert all(map(valid,P))
    bad=[dict(P[i],**patch) for i,patch in [
        (0,dict(animal='scrape')),(1,dict(lot='heart')),(1,dict(stock=-1)),
        (3,dict(zone='сухой шов')),(4,dict(hazard='cross')),(5,dict(animal='ear')),
        (4,dict(lot='skin',zone='останки'))]]
    assert not any(map(valid,bad))
    print('15 floors, 19 lots, 6 placements, 7 rejected')

def visit(action,stock=1):
    r=R['gate']
    l=L[r['lot']]
    t=sum(r['out_m'])+20
    mined=action in ('carry','drop') and stock>0
    if mined:
        stock-=1
        t+=l['work_s']+20
    loaded=mined and action=='carry'
    if action=='detour':
        first,*tail=r['detour_m']
        t+=first
    else:
        a,b,*tail=r['back_m']
        t+=a+b+(30 if mined else 0)+(10 if action=='drop' and mined else 0)
    h=H['dust']
    start=1215+h['delay_s']
    end=start+h['active_s']
    wait=end-t if loaded and start<=t<end else 0
    return dict(action=action,rail_s=t,wait_s=wait,home_s=t+wait+sum(tail),stock=stock,
                g=l['g'] if loaded else 0,cache_g=l['g'] if mined and not loaded else 0)

def replay():
    results=[visit(x) for x in ('carry','drop','detour','skip')]
    assert [(r['rail_s'],r['home_s']) for r in results]==[(1270,2070),(1280,2060),(1120,1900),(1040,1820)]
    assert [r['stock'] for r in results]==[0,0,1,1]
    assert visit('carry',results[0]['stock'])['g']==0
    assert visit('carry',0)['home_s']==1820
    assert results[1]['cache_g']==6000 and results[1]['g']==0
    data['runs']=results
    for r in R.values():
        t=sum(r['out_m'])+40+L[r['lot']]['work_s']
        r['base_s']=t+sum(r['back_m'])
        r['loop_s']=t+sum(r['detour_m'])
    print(results)
if not __debug__:
    raise RuntimeError('Run without -O')
check()
replay()
data['controls']=runpy.run_path(str(base/'cases.py'))['cases'](L,H,visit)
# All local references use the same namespace in export.
def tag(x):
    return 'atlas_'+str(x) if x and x!='none' else x
export=deepcopy(data)
for name in ('sites','animals','lots','hazards','routes'):
    export[name]={tag(k):r for k,r in export[name].items()}
for r in [*export['sites'].values(),*export['routes'].values(),*export['animals'].values(),*export['placements']]:
    for k in ('floor','animal','hazard','lot','part','family'):
        if k in r: r[k]=tag(r[k])
    if 'lots' in r: r['lots']=list(map(tag,r['lots']))
if len(sys.argv)>1:
    out=Path(sys.argv[1])
    (out/'atlas.json').write_text(json.dumps(export,ensure_ascii=False,indent=2),encoding='utf8')

    render=runpy.run_path(str(base/'render.py'))['render']
    (out/'Atlas.html').write_text(render(base,S,A,L,H,R),encoding='utf8')
