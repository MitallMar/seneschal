"""Prepare two byte-identical workspaces and pre-labelled held-out windows."""
import copy
import csv
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REV = '7e3f0621a9d5ed26d608a9c188ca7cc3c3668bbf'
RNG = random.Random(9356)


def dump(obj):
    return json.dumps(obj, separators=(',',':'), allow_nan=False).encode()


def tree(repo):
    git = ['git','-C',repo]
    names = subprocess.check_output(git+['ls-tree','-r','-z','--name-only',REV,'--',
                                    'polyana/tools/bench59','polyana/tools/seneschal'])
    names = [s for s in names.decode().split('\0') if s.endswith(('.md','.py','.cjs'))
             and '/gait-ab/' not in s and '/lod-ba/' not in s]
    buf = subprocess.check_output(git+['cat-file','--batch'],
                                  input=''.join(REV+':'+s+'\n' for s in names).encode())
    out = {}
    for name in names:
        header, buf = buf.split(b'\n',1)
        n = int(header.split()[-1])
        out[name], buf = buf[:n], buf[n+1:]
    return out


def capture(root):
    def read(name):
        return json.loads((root/name).read_bytes())
    raw, truth = {}, {}
    streams = {d:read(d+'/rows.json') for d in ['direct','reverse','grass']}
    insights = read('windows.json')
    with (root/'comparison.csv').open(encoding='utf-8-sig',newline='') as f:
        control = list(csv.DictReader(f))
    for item in control:
        key = item['key']
        part, start = key[:-2], 220*int(key[-2:])
        with (root/part/item['profile']).open(encoding='utf-8-sig',newline='') as f:
            full = list(csv.reader(f))
        assert len(full)==93 and full[0]==full[-2]
        cols = [full[0].index(k) for k in ('FrameTime','GPUTime','GPU/ShadowDepths','GPU/DynamicWind')]
        data = [[r[i] for i in cols] for r in full[:-1]]+[['[Metadata]']]
        with (root/part/item['vsm']).open(encoding='utf-8-sig',newline='') as f:
            vsm = [dict(OVERFLOW_FLAGS=r['OVERFLOW_FLAGS']) for r in csv.DictReader(f)]
        trace = insights[key]['gpu']
        raw[key] = dict(key=key,camera=streams[part][start:start+220],csv=data,vsm=vsm,
                        insights=dict(metric=trace['metric'],gpu_frame_count=trace['gpu_frame_count'],
                                      gpu_time_ms={'p50':trace['gpu_time_ms']['p50']}))
        # Historical values from the original viewer, independent of the candidate programs.
        code = 'review' if abs(float(item['gpu'])-float(item['insights'])) > .15 else 'ok'
        truth[key] = dict(status=code,gpu=float(item['gpu']),p95=float(item['p95']),overflow=int(item['overflow']))
    assert len(raw)==60 and sum(v['status']=='review' for v in truth.values())==3
    return raw,truth


def controls(real, truth):
    held, notes = [], {}
    def add(note, flag='invalid', src='direct00'):
        sample = copy.deepcopy(real[src])
        k = 'run'+str(400+len(held)*7)
        sample['key'] = k
        held.append(sample)
        notes[k] = note
        v = dict(status=flag,gpu=None,p95=None,overflow=None)
        if flag!='invalid':
            v.update(truth[src])
            v['status']=flag
        truth[k] = v
        return sample

    add('moving, renamed','ok','direct12')
    add('review while moving','review','reverse11')
    add('moving, wrong target at 80')['camera'][80][4][3] += 1
    add('last response at 170')['camera'][170][2][0] += 1
    add('inactive ticks excluded','ok')['camera'][171][2][0] += 500
    add('unused target at 170','ok')['camera'][170][4][2] += 2
    add('viewport at 80')['camera'][80][3] = [1920,1080]
    add('fov')['camera'][170][2][5] = 45
    add('bad game step')['camera'][155][1] += .005
    add('partial interval')['camera'].pop()
    add('inside position limit','ok')['camera'][111][2][0] = 420.029
    add('outside position limit')['camera'][111][2][0] = 420.031
    add('inside time step limit','ok')['camera'][90][1] += .00009
    for n in (86,87,93,94):
        add('frame count '+str(n),'ok' if n in (87,93) else 'invalid')['insights']['gpu_frame_count']=n
    add('wrong metric')['insights']['metric']='gpu_busy'
    s=add('exact review tolerance','ok')
    s['insights']['gpu_time_ms']['p50']=25.9929
    add('over review tolerance','review')['insights']['gpu_time_ms']['p50']=25.99291
    add('missing time')['insights']['gpu_time_ms'].pop('p50')
    add('truncated CSV')['csv'].pop(16)
    add('repeated header differs')['csv'][-2][0]='wrong'
    add('no GPU column')['csv'][0][1]='NoGPU'
    s=add('shifted columns and nonzero flags','ok')
    for row in s['csv'][:-1]:
        row.reverse()
    for i,flag in enumerate(('2','4','7')):
        s['vsm'][i]['OVERFLOW_FLAGS']=flag
    truth[s['key']]['overflow']=3
    add('nonfinite GPU')['csv'][20][1]='NaN'
    add('incomplete VSM')['vsm'].pop()
    add('missing VSM bitmask')['vsm'][5].clear()
    s=add('even median, nearest rank, shuffled','ok')
    nums=list(range(1,91))
    RNG.shuffle(nums)
    for row,v in zip(s['csv'][1:91],nums):
        row[1]=str(v)
    s['insights']['gpu_time_ms']['p50']=45.5
    truth[s['key']].update(gpu=45.5,p95=86)
    s=add('position failure takes precedence over review',src='reverse07')
    s['camera'][105][2][1]+=4
    assert len(held)==30
    RNG.shuffle(held)
    return held,notes


def build(repo,source):
    files=tree(repo)
    raw, truth = capture(Path(source))
    held, notes = controls(raw,truth)
    shared={**files,'task.md':(ROOT/'task.md').read_bytes(),'captures.json':dump(list(raw.values()))}
    batch={'judge/hidden.json':dump(held),'judge/expected.json':dump(truth),'judge/notes.json':dump(notes)}
    for side in ['North','South']:
        batch.update({side+'/'+k:v for k,v in shared.items()})
    return batch


if __name__=='__main__':
    items=build(*sys.argv[1:])
    for name, value in items.items():
        dest=ROOT/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:
            f.write(value)
    for side in ('North','South'):
        with (ROOT/side/'summary.py').open('xb') as f:
            f.write((ROOT/'starter.py').read_bytes())
    for name in ('starter.py','task.md','protocol.md','prepare.py'):
        items[name]=(ROOT/name).read_bytes()
    with (ROOT/'sealed.txt').open('xb') as f:
        for name,value in sorted(items.items()):
            f.write(f'{hashlib.sha256(value).hexdigest()}  {name}\n'.encode())
    print(len(items),'sealed files')
