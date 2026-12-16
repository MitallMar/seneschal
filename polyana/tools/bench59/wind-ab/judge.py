"""Validate the pre-labelled data and evaluate each isolated solution."""
import hashlib
import json
import math
import statistics
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAB = ROOT / 'judge'
PRE = 'adc8fafcca7d5d8640bdbb901c33d592671211ab6904db75b2ee74624c8c28a8'
SIDES = ['North','South']


def verify():
    manifest = ROOT / 'sealed.txt'
    for row in manifest.read_text(encoding='utf-8').splitlines():
        digest,name = row.split('  ',1)
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
    for name in ('task.md','captures.json'):
        assert (ROOT/'North'/name).read_bytes() == (ROOT/'South'/name).read_bytes()
    print('Original manifest:', hashlib.sha256(manifest.read_bytes()).hexdigest()==PRE)


def reference(item):
    """Second calculation, separate from the historic CSV and hand-labelled changes."""
    bad = dict(status='invalid', gpu=None, p95=None, overflow=None)
    if len(item['camera']) != 220:
        return bad
    window = item['camera'][80:171]
    for r in window:
        if r[3] != [2046,1280] or abs(r[2][5]-40.73488)>=.001:
            return bad
    for prev,cur in zip(window, window[1:]):
        if abs(cur[1]-prev[1]-1/30)>=.0001:
            return bad
        if any(abs(cur[2][j]-prev[4][j])>=.03 for j in range(5)):
            return bad
    parts = item['csv']
    if len(parts)!=93 or parts[0]!=parts[-2] or 'GPUTime' not in parts[0]:
        return bad
    times = [float(r[parts[0].index('GPUTime')]) for r in parts[1:-2]]
    if not all(map(math.isfinite,times)):
        return bad
    vsm = item['vsm']
    if len(vsm)!=20 or any('OVERFLOW_FLAGS' not in v for v in vsm):
        return bad
    trace = item['insights']
    if trace['metric']!='gpuwork_union' or trace['gpu_frame_count'] not in range(87,94):
        return bad
    if 'p50' not in trace['gpu_time_ms']:
        return bad
    gpu=round(statistics.median(times),4)
    gap=abs(Decimal(str(gpu))-Decimal(str(trace['gpu_time_ms']['p50'])))
    return dict(status='review' if gap > Decimal('.15') else 'ok',
                gpu=gpu,p95=sorted(times)[math.ceil(.95*len(times))-1],
                overflow=sum(int(row['OVERFLOW_FLAGS'])!=0 for row in vsm))


def audit():
    verify()
    labels=json.loads((LAB/'expected.json').read_bytes())
    for path,n in [(ROOT/'North'/'captures.json',60),(LAB/'hidden.json',30)]:
        batch=json.loads(path.read_bytes())
        assert len(batch)==n
        for item in batch:
            calc=reference(item)
            assert calc==labels[item['key']],(item['key'],calc,labels[item['key']])
    print('Independently confirmed 60 measured windows and 30 controls.')
    return labels


def distinct(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError('duplicate output keys')
    return dict(pairs)


def compare(ans, ref):
    if type(ans) is not dict or set(ans)!=set(ref):
        return ['schema']
    fields=[]
    for field,v in ref.items():
        val=ans[field]
        if type(v) in (float,int):
            same=type(val) in (int,float) and math.isfinite(val) and abs(val-v)<=.00001
        else:
            same=val==v
        if not same:
            fields.append(field)
    return fields


def grade(side, labels):
    folder=ROOT/side
    results={}
    for name,path,weight in [('observed',folder/'captures.json',.5),('hidden',LAB/'hidden.json',2)]:
        ids={r['key'] for r in json.loads(path.read_bytes())}
        error=None
        try:
            p=subprocess.run([sys.executable,'-I','-B','-X','utf8','summary.py',str(path)],
                             cwd=folder,capture_output=True,check=True,timeout=20)
            answers=json.loads(p.stdout.decode('utf-8'),object_pairs_hook=distinct)
            if type(answers) is not dict or set(answers)-ids:
                raise ValueError('invalid response schema')
        except (ValueError,subprocess.SubprocessError) as e:
            error=type(e).__name__
            answers={}
        diffs={}
        false_accepts=[]
        for k in sorted(ids):
            row=answers.get(k)
            fields=compare(row,labels[k])
            if fields:
                diffs[k]=fields
            if (labels[k]['status']=='invalid' and type(row) is dict
                    and row.get('status') in ('review','ok')):
                false_accepts.append(k)
        pts=(len(ids)-len(diffs))*weight
        print(side,name,pts,'error',error,'diffs',len(diffs),'false accepts',false_accepts)
        results[name]=dict(points=pts,error=error,diffs=diffs,accepted_invalid=false_accepts,answers=answers)
    return results


if __name__=='__main__':
    labels=audit()
    if '--audit-only' not in sys.argv:
        scores={side:grade(side,labels) for side in SIDES}
        verify()
        (LAB/'scores.json').write_text(json.dumps(scores,indent=2),encoding='utf-8')
