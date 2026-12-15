"""Run with external Python, Pillow and numpy. Reads rendered files, no Blender invocation."""
import csv
import json
from pathlib import Path
from statistics import median
import sys
import numpy as np
from PIL import Image

root = Path(sys.argv[1])
views = ['Front','Quarter','Profile']
rows = []

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def pixels(dev, stage, cam):
    path = root/'baku'/f'{dev}_{stage}_{cam}.png'
    with Image.open(path) as im:
        assert im.mode == 'RGBA' and im.size == (768,768)
        return np.asarray(im)

def number(s):
    return float(s.replace(',', '.'))

base = read(root/'base.json')
for dev in ('CPU','GPU'):
    log = root/dev
    print(dev)
    def check(stage):
        return read(log/f'{stage}-check.json')['result']
    a, b = check('A'), check('B')
    print('live change', [k for k in a if b[k]!=a[k]])
    for tag in ('','1','2','3'):
        assert check('R'+tag) == a and check('B'+tag) == b
    for stage in ('R','B'):
        audit = read(root/f'{dev}_{stage}.json')
        state = check(stage)
        assert audit['fnv'] == [state[k][1] for k in ('raw','evaluated','loops')]+[state['uv'][0][1][1]]
        diff = {k for k in audit if audit[k]!=base[k]}
        assert diff == ({'modifiers','fnv','evaluated'} if stage=='B' else set()), diff
    with (log/'times.csv').open() as f:
        times = list(csv.DictReader(f))
    for op,stage in [('edit','B'),('render','B'),('rollback','R'),('render','R')]:
        group = [r for r in times if r['op']==op and r['stage'] in [stage+i for i in '123']]
        assert len(group)==3
        print(op,stage, 'ms, internal',*[round(median(number(r[k]) for r in group),3) for k in ('ms','internal')])
    with (log/'memory.csv').open() as f:
        mem = list(csv.reader(f))
    totals = {}
    for tick,name,pid,rss,peak,dedicated in mem:
        totals.setdefault(int(tick),np.zeros(2))[:] += [int(rss),int(dedicated or 0)]
    print('tree MiB (missing GPU counters counted as zero)',np.max(list(totals.values()),axis=0)/2**20,
          'sample interval ms',np.median(np.diff(sorted(totals)))/1e4)
    for pid in sorted(set(r[2] for r in mem)):
        samples = [r for r in mem if r[2]==pid]
        print(samples[0][1],pid, 'sampled MiB',*[max((int(r[i])/2**20 for r in samples if r[i]),default=None) for i in (3,5)])
    for cam in views:
        ref = pixels(dev,'A',cam)
        stages = ['A','A2','B','R','B1','R1','B2','R2','B3','R3']
        stages.extend(f'A{i}' for i in range(3,7) if (log/f'A{i}-render.json').exists())
        for stage in stages:
            img = pixels(dev,stage,cam)
            mask = img[:,:,3]>=128
            y,x = np.where(mask)
            assert min(x.min(),y.min())>0 and max(x.max(),y.max())<767
            delta = np.abs(img.astype(int)-ref)
            frame = read(log/f'{stage}-render.json')['result'][views.index(cam)]
            assert frame['camera']==cam and not frame['warnings']
            row = dict(device=frame['device'],stage=stage,camera=cam,render_ms=frame['render_ms'],
                       changed=int((delta.max(axis=2)>0).sum()),maximum=int(delta.max()),
                       xor=int((mask!=(ref[:,:,3]>=128)).sum()),area=int(mask.sum()),
                       left=x.min(),right=x.max(),top=y.min(),bottom=y.max(),
                       path=f'baku/{dev}_{stage}_{cam}.png')
            rows.append(row)
            repeat = np.abs(img.astype(int)-pixels(dev,'B',cam)) if stage.startswith('B') else delta
            row.update(repeat_pixels=int((repeat.max(axis=2)>0).sum()),repeat_max=int(repeat.max()))
            print(cam,stage,*[row[k] for k in ['repeat_pixels','repeat_max','xor','area','left','right','top','bottom']])
with (root/'frames.csv').open('w',newline='') as f:
    table = csv.DictWriter(f,fieldnames=rows[0])
    table.writeheader()
    table.writerows(rows)
