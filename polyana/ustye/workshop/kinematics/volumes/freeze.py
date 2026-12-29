"""Produce a complete deterministic forecast before exposing any test motion."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from extract import sha, CAT
from model import Model, LEVELS, ZONES, norm

FROZEN = ('PLAN.md','extract.py','fit.py','model.py','freeze.py','RULES.md')


def digest(arrays):
    h = hashlib.sha256()
    for name,a in sorted(arrays.items()):
        h.update(str((name,a.shape,a.dtype.str)).encode())
        h.update(a.tobytes())
    return h.hexdigest()


def synthetic(m):
    # Rest, one-sided and bilateral adduction, grid of coupled limb rotations.
    poses = [m.turn({})]
    ids = ['bind']
    for group,q in [('F',0),('H',2)]:
        for mode,sign in [('R',(1,0)),('L',(0,1)),('both',(1,1))]:
            a = np.arange(1,21)
            poses.append(m.turn({(m.names[m.chains[q,0]],'z'):-a*sign[0],
                                 (m.names[m.chains[q+1,0]],'z'):a*sign[1]}))
            ids.extend(f'{group}.{mode}.{i}' for i in a)
    for k,tag in enumerate(('FR','FL','HR','HL')):
        a,b = np.mgrid[-80:81:10,-100:121:10].reshape(2,-1)
        poses.append(m.turn({(m.names[m.chains[k,0]],'x'):a,(m.names[m.chains[k,1]],'x'):b}))
        ids.extend(f'{tag}.{i}.{j}' for i,j in zip(a,b))
    return ids,np.concatenate(poses)


def limits(m):
    result = np.zeros((4,2))
    stop = {}
    for q in range(4):
        for j in (1,2):
            name = m.names[m.chains[q,j]]
            for sign in (-1,1):
                a = np.arange(181)*sign
                d = m.turn({(name,'x'):a})
                depths,_ = m.summary(d)
                angle = m.bend(m.joints(d))[:,q,j-1]
                crossings = []
                for v in depths[:,:,1+q].T:
                    hit = np.where(v>0)[0]
                    crossings.append(int(a[hit[0]]) if len(hit) else None)
                stop[f'{name}/{sign}'] = crossings
                end = crossings[2]
                # Largest individual bend in the continuous collision-free interval.
                result[q,j-1] = max(result[q,j-1],angle[:abs(end) if end else 181].max())
    return result,stop


def target(m):
    chain = m.pos[m.chains[0]]
    lengths = norm(np.diff(chain,axis=0))
    reach = lengths.sum()
    vec = (chain[-1]-chain[0])/norm(chain[-1]-chain[0])
    # End position just inside unrestricted reach. Reverse last link only.
    goal = vec*(reach-.02)
    wrist = norm(goal - np.array([1,-1])[:,None]*vec*lengths[2])
    slack = np.minimum(wrist-abs(lengths[0]-lengths[1]),lengths[:2].sum()-wrist)
    assert slack[0]>0>slack[1]
    return dict(lengths=lengths.tolist(),slack_free=.020,slack_oriented=slack.tolist(),
                slack_too_far=reach-norm(vec*(reach+.010)))


def freeze(work):
    m = Model(work)
    ids,d = synthetic(m)
    limit,stop = limits(m)
    flag = (m.bend(m.joints(d))>limit+1e-6).any(axis=-1)
    margin,errors = m.reach(m.joints(d))
    assert margin.min()>-1e-6 and abs(errors).max()<1e-6
    v,p = (np.concatenate(a) for a in zip(*(m.summary(b) for b in np.array_split(d,40))))
    pick = [ids.index(k) for k in ('bind','F.R.10','F.L.10','F.both.10','FR.0.60','FR.0.-60')]
    assert not (v[pick[:3],2]>0).any() and v[pick[3],2,13]>0 and not flag[pick[:4]].any()
    assert v[pick[4],2,1]>0>v[pick[5],2,1]
    assert (np.diff(v,axis=1)>=-1e-10).all()
    np.savez(work/'forecast.npz',ids=ids,d=d,depth=v,pair=p,flag=flag,margin=margin)
    values = np.rint(v*1e6).astype(np.int32)
    result = dict(asset='DI-0001@v11',source=next(f['sha256'] for ver in
        json.loads(CAT.read_text(encoding="utf-8-sig"))['versions'] if ver['rev']=='v11'
        for f in ver['files'] if f['slot']=='glb'),
        files={file:hashlib.sha256(Path(__file__).with_name(file).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
               for file in FROZEN},
        bind=digest(np.load(work/'bind.npz')),levels=LEVELS,zones=ZONES,
        small=m.small, t=m.t, pairs=len(m.i), local=int(m.local.sum()),
        balls_mm=[[int(part),m.names[bone],*np.round(np.r_[c,r]*1000,4).tolist()]
                  for part,bone,c,r in zip(m.part,m.bone,m.c,m.radii.T)],
        rules=digest(dict(i=m.i,j=m.j,zone=m.zone,local=m.local,bound_um=np.rint(m.bound*1e6).astype('i4'))),
        contact_degrees=stop,bend_deg=limit.tolist(),target=target(m),tests=len(ids),
        predictions=digest(dict(ids=np.array(ids),gap_um=-values,flags=flag)),
        count_by_level=(v.max(-1)>0).sum(0).tolist(),
        cases={ids[i]:{ZONES[j]:values[i,:,j].tolist() for j in (1,5,9,13)} for i in pick})
    path = work/'forecast.json'
    path.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    print(sha(path),len(ids),result['count_by_level'],limit.round(2).tolist(),result['target'])


if __name__ == '__main__':
    freeze(Path(sys.argv[1]))
