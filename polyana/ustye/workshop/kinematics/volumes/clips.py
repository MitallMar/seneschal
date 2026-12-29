"""One playback of each GLB action, plus unmodified motion.json parent track."""
from pathlib import Path
import json
import sys
import time
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from extract import read_glb, verified, sha
from model import Model, norm, PARTS
from freeze import digest, FROZEN


def check(work):
    base = Path(__file__).parent
    original = json.loads((base/'forecast.json').read_text())
    actual = json.loads((work/'forecast.json').read_text())
    assert actual == original, 'Forecast changed'
    for name in FROZEN:
        import hashlib
        assert hashlib.sha256((base/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==original['files'][name]
    assert digest(np.load(work/'bind.npz')) == original['bind']
    model = Model(work)
    assert digest(dict(i=model.i,j=model.j,zone=model.zone,local=model.local,
                       bound_um=np.rint(model.bound*1e6).astype('i4'))) == original['rules']
    for i,rec in enumerate(original['balls_mm']):
        p,b,*values = rec
        assert p==model.part[i] and b==model.names[model.bone[i]]
        assert abs(np.r_[model.c[i],model.radii[:,i]]*1000-values).max()<.000051
    proof = json.loads(verified(work,'proof').read_text(encoding='utf-8-sig'))
    assert proof['version']=='DI-0001@v11'
    for slot in ('motion','glb'):
        file = verified(work,slot)
        assert proof['hashes'][file.name] == sha(file)
    return np.array(original['bend_deg'])


def sample(doc,arr,anim,m,t):
    count = len(t)
    joints = doc['skins'][0]['joints']
    local = np.tile(np.eye(4),(count,len(joints),1,1))
    seen = set()
    scale = np.empty((count,len(joints),3))
    for channel in anim['channels']:
        index = joints.index(channel['target']['node'])
        key = channel['target']['path']
        sampler = anim['samplers'][channel['sampler']]
        assert sampler['interpolation']=='LINEAR' and (index,key) not in seen
        seen.add((index,key))
        ts = arr(sampler['input']).ravel().astype(float)
        assert len(ts)==len(t[::4]) and abs(ts-t[::4]).max()<1e-6
        values = arr(sampler['output']).astype(float)
        if key=='rotation':
            local[:,index,:3,:3] = Slerp(ts,Rotation.from_quat(values))(t.clip(ts[0],ts[-1])).as_matrix()
        else:
            v = np.column_stack([np.interp(t,ts,x) for x in values.T])
            if key=='translation':
                local[:,index,:3,3] = v
            else:
                assert key=='scale'
                scale[:,index] = v
    assert len(seen)==3*len(joints)
    local[:,:,:3,:3] *= scale[:,:,None,:]
    for k,i in enumerate(m.parent):
        if i>=0:
            local[:,k] = local[:,i]@local[:,k]
    delta = local@m.inv
    assert abs(delta[:,0]-np.eye(4)).max()<1e-5
    return delta


def playback(work):
    limit = check(work)
    doc,arr = read_glb(verified(work,'glb'))
    book = json.loads(verified(work,'motion').read_text(encoding='utf-8-sig'))
    assert book['fps']==60 and len(book['clips'])==len(doc['animations'])==33
    m = Model(work)
    samples = []
    windows = []
    offsets = {}
    t0 = time.perf_counter()
    for anim in doc['animations']:
        name = anim['name']
        meta = book['clips'][name]
        t = np.arange(round(meta['duration']*240)+1)/240
        delta = sample(doc,arr,anim,m,t)
        root = np.array(meta['root'])
        trace = np.column_stack([np.interp(t,root[:,0],x) for x in root[:,1:].T])
        parent = Rotation.from_euler('y',trace[:,2,None]).as_matrix()
        move = trace[:,[0,0,1]].copy()
        move[:,1]=0
        hold = np.zeros((len(t),4),dtype=bool)
        error = np.zeros((len(t),4))
        drift = np.zeros_like(error)
        twice = np.zeros_like(error)
        for k,leg in enumerate(PARTS[1:]):
            paw = delta[:,m.id('Paw'+leg)]@np.r_[book['paw_rest'][leg],1]
            point = (parent@paw[:,:3,None])[...,0]+move
            target = np.array(meta['paws'][leg])
            assert abs(target[:,0]-t[::4]).max()<1e-6
            error[::4,k]=norm(point[::4]-target[:,1:])
            wrong = (parent@point[:,:,None])[...,0]+move
            for a,b in meta['contacts'][leg]:
                i,j = round(a*240),round(b*240)+1
                assert 0<=i<j<=len(t)
                hold[i:j,k] = True
                drift[i:j,k] = norm(point[i:j]-point[i])
                twice[i:j,k] = norm(wrong[i:j]-wrong[i])
                windows.append([name,leg,i,j-1])
        offsets[name] = [sum(len(s[0]) for s in samples),len(t),bool(meta['loop'])]
        samples.append((delta,hold,error,drift,twice,trace))
    d,hold,error,drift,twice,trace = [np.concatenate(a) for a in zip(*samples)]
    assert len(d)==6725 and len(offsets)==33 and error.max()<.00003
    t1=time.perf_counter()
    joints = m.joints(d)
    margin,err = m.reach(joints)
    bend = m.bend(joints)
    flag = (bend>limit+1e-6).any(-1)
    t2=time.perf_counter()
    v,p = (np.concatenate(a) for a in zip(*(m.summary(b) for b in np.array_split(d,160))))
    t3=time.perf_counter()
    print('s playback, angles+reach, five levels',np.round([t1-t0,t2-t1,t3-t2],3))
    print('ticks, supports, windows, max errors mm, drift, wrong, slack, length',len(d),hold.sum(0),len(windows),
          np.round(1000*np.array([error.max(),drift.max(),twice.max(),margin.min(),abs(err).max()]),5))
    print('angles per limb, alerts per level, work by zone',flag.sum(0),(v.max(-1)>0).sum(0),(v[:,2]>0).sum(0))
    np.savez(work/'play.npz',d=d,hold=hold,error=error,drift=drift,twice=twice,trace=trace,
             depth=v,pair=p,margin=margin,err=err,bend=bend,flag=flag)
    record = dict(offsets=offsets,windows=windows,seconds=[t1-t0,t2-t1,t3-t2])
    (work/'timeline.json').write_text(json.dumps(record,indent=1))


if __name__=='__main__':
    playback(Path(sys.argv[1]))
