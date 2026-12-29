"""Paired counts, phase and whole-episode coverage, without fitting any boundaries."""
import json
from pathlib import Path
import sys
import numpy as np
from model import Model, LEVELS, ZONES, PARTS


def spans(mask,loop):
    spans = np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    result = [np.arange(a,b) for a,b in spans]
    if loop and len(result)>1 and mask[0] and mask[-1]:
        result = [np.r_[result[-1],result[0]]]+result[1:-1]
    return result


def episodes(offsets,truth,flag):
    count = hits = between = clips = flagged = shared = only_between = 0
    for name,(offset,n,loop) in offsets.items():
        area = slice(offset,offset+n)
        clips += int(truth[area].any())
        for t,p in zip(truth[area].T,flag[area].T):
            for ix in spans(t,loop):
                count += 1
                hits += int(p[ix].any())
                between += int(not (ix%4==0).any())
                only_between += int(p[ix].any() and not p[ix[ix%4==0]].any())
            for ix in spans(p,loop):
                flagged += 1
                shared += int(t[ix].any())
    return dict(total=count,found=hits,entirely_between_keys=between,
                found_only_between_keys=only_between,clips_with_reference=clips,
                calls=flagged,calls_with_reference=shared)


def paired(truth,p,exempt):
    return dict(ref=int(truth.sum()),alerts=int(p.sum()),hits=int((p&truth).sum()),
                missed=int((truth&~p).sum()),without_line=int((p&~truth&~exempt).sum()),
                only_exempt=int((p&~truth&exempt).sum()))


def weighted(offsets,truth,alert,angles):
    rows = []
    for name,(b,n,_) in offsets.items():
        t,p,f = [x[b:b+n] for x in (truth,alert,angles)]
        rows.append([name,n,int(t.sum()),int(p.sum()),int(f.sum()),int((p&t).sum()),int((f&t).sum())])
    d = np.array([r[1:] for r in rows])
    rates = d[:,1:]/d[:,:1]
    delta = rates[:,1]-rates[:,2]
    loo = (delta.sum()-delta)/(len(delta)-1)
    return dict(clips=rows,means=rates.mean(0).tolist(),alert_delta_mean=float(delta.mean()),
                median=float(np.median(delta)),omit_one=[float(loo.min()),float(loo.max())])


def evaluate(work,run):
    data = dict(np.load(work/(run+'.npz')))
    ref = dict(np.load(work/(run+'_truth.npz')))
    truth,exempt = np.split(ref['count']>0,2,axis=1)
    alerts = data['depth']>0
    angles = data['flag'].any(1)
    lengths = (data['margin']<-.00001).any(1)
    result = dict(poses=len(truth),seconds=float(ref['sec']),region={},pose={})
    is_play = run=='play'
    categories = dict(all=slice(None),self=slice(5),join=slice(5,9),below=slice(9,13),
                      between=slice(13,19),free=slice(9,19))
    if is_play:
        timing = json.loads((work/'timeline.json').read_text())
        offsets = timing['offsets']
    for name,ix in categories.items():
        t,e = truth[:,ix],exempt[:,ix]
        group = {}
        for j,level in enumerate(LEVELS):
            p = alerts[:,j,ix]
            group[level] = paired(t,p,e)
            if is_play:
                group[level]['episodes']=episodes(offsets,t,p)
        result['region'][name]=group
    for name,p in [('length',lengths),('angle',angles)]+[(s,alerts[:,j].any(1)) for j,s in enumerate(LEVELS)]:
        result['pose'][name]=paired(truth.any(1),p,exempt.any(1))
    result['zones']={z:paired(truth[:,k],alerts[:,2,k],exempt[:,k]) for k,z in enumerate(ZONES)}
    if is_play:
        p = alerts[:,2]
        result['weighted']=weighted(offsets,truth.any(1),p.any(1),angles)
        result['playback_s']=timing['seconds']
        result['match_without_angles']=int(((truth&p).any(1)&~angles).sum())
        result['free_match_without_angles']=int(((truth[:,9:]&p[:,9:]).any(1)&~angles).sum())
        result['length_error_mm']=float(abs(data['err']).max()*1000)
        result['shortest_margin_mm']=float(data['margin'].min()*1000)
        result['windows']=len(timing['windows'])
        result['key_error_mm']=float(data['error'].max()*1000)
        result['drift_mm']=float(data['drift'].max()*1000)
        result['double_mm']=float(data['twice'].max()*1000)
        result['low_mm']=float(ref['low'][:,0].min()*1000)
        hold = data['hold']
        result['support_mm']=float(abs(ref['low'][:,1:][hold]).max()*1000)
        result['flight_ticks']=int((~hold.any(1)).sum())
        result['phase']={}
        for k,leg in enumerate(PARTS[1:]):
            result['phase'][leg]={}
            for h in (True,False):
                a = hold[:,k]==h
                result['phase'][leg][str(h)]=dict(samples=int(a.sum()),
                    self=paired(truth[a,k+1],p[a,k+1],exempt[a,k+1]),
                    below=paired(truth[a,k+9],p[a,k+9],exempt[a,k+9]))
        result['cross_limb_episodes']=[]
        for name,(start,n,loop) in offsets.items():
            for z in range(13,19):
                a = slice(start,start+n)
                for ix in spans(truth[a,z],loop):
                    hit = p[start+ix,z]
                    result['cross_limb_episodes'].append([name,ZONES[z],ix[0]/4,ix[-1]/4,len(ix),int(hit.sum())])
        if (work/'blender.json').exists():
            checks = json.loads((work/'blender.json').read_text())
            result['blender'] = [len(checks),max(r[-1] for r in checks if r[1]%4==0),max(r[-1] for r in checks)]
    if (work/(run+'_exact.npz')).exists():
        audit = np.load(work/(run+'_exact.npz'))
        exact = audit['data']
        assert np.array_equal(exact[:,0],ref['count'].sum(1))
        result['cgal']=dict(seconds=float(audit['sec']),totals=exact[:,:4].sum(0).tolist(),
                            extra_areas=exact[:,23:].sum(0).tolist())
    return result


if __name__=='__main__':
    work=Path(sys.argv[1])
    record={k:evaluate(work,k) for k in ('forecast','play')}
    (work/'summary.json').write_text(json.dumps(record,indent=1))
    out=record['play']
    for name,group in out['region'].items():
        print(name,group['work'])
    print(out['pose'],out['free_match_without_angles'])
    print(out['cross_limb_episodes'])
    print(out.get('cgal'))
