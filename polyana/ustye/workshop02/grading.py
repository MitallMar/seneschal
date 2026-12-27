"""Visual proportions only. A kit binding, an outline and the grip are separate dimensions."""
import math
import copy
import re
from base02 import HERE, CODES, ROOM, Catalog, KIT, read, require, sha
from equipment.glb import Glb
from equipment.common import numeric

def merge(base,patch):
    x=copy.deepcopy(base)
    for k,v in patch.items():
        x[k]=merge(x[k],v) if isinstance(v,dict) and isinstance(x.get(k),dict) else copy.deepcopy(v)
    return x

def expand(book,k,stack=()):
    require(k in book['items'] and k not in stack and re.fullmatch('[a-z][a-z0-9_]{0,30}',k),'bad item or inheritance loop')
    item=book['items'][k]
    parent=item.get('parent')
    base=expand(book,parent,(*stack,k)) if parent else book['base']
    r=merge(base,item)
    r['key']=k
    require(r['profile']=='shield' and r['mount']=='watch-left@1','unsupported mount')
    require(r['shape'] in ('eddy','weave') and set(r['sizes'])==set('ABC'),'unknown shape or size')
    require(set(r['overrides'])<=set(CODES) and all(t in 'ABC' and len(t)==1 for t in r['overrides'].values()),'invalid bindings')
    numeric(r['cant'],'cant',0,40)
    require(len(r['labels'])==2 and all(r['labels']) and r['title'] and r['protect'],'missing artistic constraints')
    if r['shape']=='weave':
        require(set(r['stock'])=={'rim','field','heart','laces'},'stock roles')
        for field,lo,hi in [('pitch',23,35),('rib',13,24),('lift',3,5),('aspect',1,1.42),('lip',18,30),('brace',82,130)]:
            numeric(r[field],field,lo,hi)
        numeric(r.get('taper',0),'taper',0,.33)
        require(.52<=r['rib']/r['pitch']<=.76,'weave spacing')
    for s in r['sizes'].values():
        if r['shape']=='eddy':
            numeric(s['diameter'],'diameter',360,554)
            numeric(s['boss'],'boss',55,90)
            numeric(s['lip'],'lip',14,26)
            require(s['boss']+s['lip']+44<s['diameter']/2,'boss too large')
        else:
            numeric(s['width'],'width',430,710)
            numeric(s['height'],'height',780,1240)
            require(s['height']>=s['width']*1.4,'shield too wide for vertical coverage')
            numeric(r['drop'],'drop',.03,.12)
    return r

def measures(cat):
    summary=read(cat.file(KIT,'summary'))['figures']
    out={}
    for name in CODES:
        path=ROOM/name/'lod.glb'
        g=Glb(path)
        require(g.sha==summary[name]['lod']['sha256'],'unverified LOD '+name)
        p=g.pose()[0]
        def length(a,b):
            return round(math.dist(p[g.names[a],:3,3],p[g.names[b],:3,3]),3)
        out[name]=dict(shoulders=length('UpperArm.L','UpperArm.R'),arm=length('Elbow.L','Hand.L'),
                       palm=length('Index1.L','Pinky1.L'),hand=length('Index1.R','Pinky1.R'))
    return out,summary

def bind(r,measure,profiles):
    ans={}
    for name,m in measure.items():
        ratio=m['shoulders']/measure['human_m']['shoulders']
        weights=profiles['shield']['diameterFactors']
        require(len(weights)==3 and 0<weights[0]<weights[1]<weights[2] and all(math.isfinite(x) for x in weights),'bad size factors')
        idx=min(range(3),key=lambda j:abs(ratio-weights[j]))
        ans[name]=r['overrides'].get(name,'ABC'[idx])
    return ans

def weapon(profile,sizes,grade):
    factors=profile[grade]
    require(set(sizes)==set(profile['dimensions']) and len(factors)==len(sizes),'wrong dimension set')
    return {k:round(sizes[k]*factor,2) for k,factor in zip(profile['dimensions'],factors,strict=True)}

def fitting_table(book,measure):
    out={}
    for name,m in measure.items():
        level='ABC'[min(range(3),key=lambda i:abs(m['hand']/measure['human_f']['hand']-[1.,1.16,1.63][i]))]
        hammer='C' if name=='orc_m' else 'A'
        out[name]=dict(measures_mm=m,hammer_approved_on_orc=hammer,
            hammer_dimensions=weapon(book['profiles']['hammer'],dict(gripRadius=18.75,gripLength=112,reach=429,head=256,depth=62.8),hammer),
            dagger_study=weapon(book['profiles']['dagger'],{'grip':150,'blade':250},level))
    return out
