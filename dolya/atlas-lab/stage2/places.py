"""Placement predicates for callers. The geometric generator is deliberately external."""
from collections import Counter
import math

LINKS={'cross':('z8a','z8c'),'berth':('z12a','z12a'),'reroute':('z14a',)*3,'chain':('z15a',)*3,
       'blindside':('z13a',)*2, 'balance':('z11a',)*2, 'reply':('z4a',)}
SPECIAL={'dust':'cart_due','cart':'winch_on','dark':'lamp_removed','peel':'wet_edge','sweep':'live_threads',
         'breach':'opened_dam','raftfall':'upstream_pulse','hollowWalk':'old_tubes','lensbreak':'salt_front',
         'hush':'opposed_wind','blindhit':'missing_window','balance':'double_draw','circle':'high_inflow',
         'claspwall':'hooks_alive','reroute':'bridge_cut','stun':'coupled_shield','fade':'grey_band'}
# Geometry is exported in metres. Distinct indices may refer to separate patches of the same zone.
def rules(book):
    out={}
    for n,s in book['sites'].items():
        in_area=lambda g:[k for k,r in book[g].items() if r['floor']==n]
        out[n]=dict(quiet=s['quiet'],passage_without_loot=True,habitats=in_area('zones'),
                    finite_inputs={'det':s['energy'],'dead':'только подтверждённые останки или запас охотника'},
                    stock_cap={'part':1,'relic':1,'patch':2},min_empty_segments=1,
                    local_lots=in_area('lots'),local_animals=in_area('animals'),risks=in_area('hazards'))
    return out

def allowed_sources(book,n,stocks,inputs,alive):
    """Least fixed point: a predator loop cannot create its own first meal."""
    legal=set()
    for k in inputs:
        if k not in ('det','dead'): raise ValueError('unknown basal input')
        if type(inputs[k]) is not int or inputs[k]<0: raise ValueError('invalid input')
        if inputs[k]>0: legal.add(k)
    for k,count in stocks.items():
        if type(count) is not int or count<0: raise ValueError('invalid stock')
        if book['lots'][k]['floor']!=n: raise ValueError('foreign food')
        if count>0 and book['lots'][k]['kind'] in ('plant','fungus'): legal.add(k)
    for k in alive:
        if book['animals'][k]['floor']!=n: raise ValueError('foreign animal')
    while True:
        before=len(legal)
        for k in alive:
            if legal.intersection(book['animals'][k]['diet']): legal.add(k)
        if len(legal)==before: return legal

def eval_slot(book,p,legal):
    n=p['floor']
    z=p['zone']
    if n not in book['sites']: return 'floor'
    k,kind=p['target'],p['type']
    if kind=='empty':
        if k is not None or p.get('count',0)!=0 or p.get('proof'): return 'occupied'
        return 'ok' if z in ('quiet','route') or book['zones'].get(z,{}).get('floor')==n else 'zone'
    if z=='quiet': return 'rest'
    if kind not in ('animals','lots','hazards') or k not in book[kind]: return 'unknown'
    r=book[kind][k]
    if r['floor']!=n or r['zone']!=z: return 'habitat'
    proof=p.get('proof',{})
    if kind=='lots':
        count=p.get('count')
        if type(count) is not int or count<0 or count>(2 if r['renew_days'] else 1): return 'stock'
        if count==0: return 'ok'
        if r['kind']=='part' and (not proof.get('token') or proof.get('from')!=r['source']
                                  or proof.get('state')!='dead_unclaimed'): return 'carcass'
        if r['kind']=='relic' and (not proof.get('token') or proof.get('state')!='lost_unclaimed'):
            return 'history'
        if r['renew_days'] and proof.get('substrate')!=z: return 'substrate'
    elif kind=='animals':
        if k not in legal: return 'food'
        if not proof.get('shelter') or not proof.get('corridor'): return 'range'
    else:
        if proof.get('condition')!=SPECIAL.get(k,k+'_trigger'): return 'trigger'
        nodes=proof.get('anchors',[])
        if tuple(v.get('zone') for v in nodes)!=LINKS.get(k,(z,)): return 'link'
        if any(len(v.get('xy_m',()))!=2 or not all(type(x) in (int,float) and math.isfinite(x) for x in v['xy_m']) for v in nodes): return 'point'
        if len(set(tuple(v['xy_m']) for v in nodes))!=len(nodes): return 'coincident'
        if any(v.get('quiet') for v in nodes): return 'rest'
    return 'ok'

def validate_group(book,slots,legal):
    seen=set()
    found=Counter()
    for p in slots:
        result=eval_slot(book,p,legal)
        if result!='ok': return result
        if p['type']=='empty' and p['zone']=='quiet': found[p['floor']]+=1
        token=p.get('proof',{}).get('token')
        if token:
            if token in seen: return 'duplicate'
            seen.add(token)
    return 'ok' if all(found[p['floor']] for p in slots) and slots else 'missing_quiet'

def fixture(book,k,kind):
    r=book[kind][k]
    n,z=r['floor'],r['zone']
    p=dict(type=kind,floor=n,zone=z,target=k)
    if kind=='animals': p['proof']=dict(shelter=True,corridor=True)
    if kind=='lots':
        p['count']=1
        if r['kind']=='part': p['proof']=dict(token='body_'+k,state='dead_unclaimed',**{'from':r['source']})
        elif r['kind']=='relic': p['proof']=dict(token='loss_'+k,state='lost_unclaimed')
        else: p['proof']=dict(substrate=z)
    if kind=='hazards':
        p['proof']=dict(condition=SPECIAL.get(k,k+'_trigger'),
                        anchors=[dict(zone=v,xy_m=[5+9*i,4+2*i]) for i,v in enumerate(LINKS.get(k,(z,)))])
    return p

def fixtures(book):
    examples={}
    for n,w in book['web'].items():
        group=[dict(type='empty',floor=n,zone='quiet',target=None),dict(type='empty',floor=n,zone='route',target=None)]
        for kind,key in [('lots','quarry'),('lots','root'),('animals','grazer'),('animals','hunter'),('hazards','hazard')]:
            group.append(fixture(book,w[key],kind))
        examples[n]=group
    return examples
