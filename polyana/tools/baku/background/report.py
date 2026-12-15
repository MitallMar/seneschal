"""Audit one completed run without starting Blender. Recomputes frames.csv and summary.txt."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from PIL import Image

out = Path(sys.argv[1])
views = ('Front', 'Quarter', 'Profile')
stages = 'A A2 B R B1 R1 B2 R2 B3 R3 A3 A4 A5 A6'.split()
requests = [json.loads(line) for line in (out / 'requests.jsonl').read_text().splitlines()]
summary = []
rows = []


def show(*items):
    line = ' '.join(map(str, items))
    summary.append(line)
    print(line)


def inventory(name):
    return json.loads((out / (name + '.json')).read_text(encoding='utf8'))


def memory(dev):
    with (out / dev / 'memory.csv').open() as f:
        samples = list(csv.DictReader(f))
    ticks = sorted({int(s['tick']) for s in samples})
    show('polls', len(ticks), 'median ms', median(np.diff(ticks)) / 1e4)
    for pid in sorted({s['pid'] for s in samples} | {'tree'}):
        group = [s for s in samples if pid in ('tree', s['pid'])]
        peaks = []
        for field in ('rss', 'dedicated'):
            total = {}
            for sample in group:
                if sample[field]:
                    t = sample['tick']
                    total[t] = total.get(t, 0) + int(sample[field])
            peaks.append(round(max(total.values()) / 2**20, 2) if total else None)
        show(pid, group[0]['name'] if pid != 'tree' else '', 'MiB', *peaks)


def pixels(label, view):
    with Image.open(out / f'{label}_{view}.png') as im:
        assert im.mode == 'RGBA' and im.size == (768, 768)
        return np.asarray(im, dtype=np.int16)


def compare(ref, img):
    delta = np.abs(img - ref)
    y, x = np.where(delta.max(axis=2) > 0)
    first = ''
    if len(y):
        pos = y[0], x[0]
        first = f'{x[0]} {y[0]} {ref[pos].tolist()} -> {img[pos].tolist()}'
    return len(y), int(delta.max()), first


if not __debug__:
    raise SystemExit('Run with assertions enabled')
traces = [line.split('Path tracing on: ', 1)[1] for line in
          (out / 'worker.log').read_text(encoding='utf8', errors='replace').splitlines()
          if 'Path tracing on: ' in line]
assert len(traces) == 86  # one warm-up per device
assert all('Ryzen 7 7700' in line and '[CPU]' in line for line in traces[:43])
assert all('RTX 5070 Ti (OptiX)' in line and '[CPU]' not in line for line in traces[43:])
base = inventory('base')
assert base['counts'] == [27541, 56721, 29146, 113476] and base['rig'] == [0, 0, 0]
assert len(base['images']) == 4 and len(base['materials']) == len(base['uv']) == 1
show(requests[0], requests[1]['ms'], requests[1]['internal'])
for dev in ('CPU', 'GPU'):
    calls = [r for r in requests if r.get('dev') == dev]
    renders = {r['stage']: r['result'] for r in calls if r['op'] == 'render'}
    assert list(renders) == stages
    show(dev, len(calls), 'requests')
    b = inventory(dev + '_B')
    assert {k for k in base if base[k] != b[k]} == {'fnv', 'evaluated', 'modifiers'}
    assert b['fnv'][0] == base['fnv'][0] and b['fnv'][2:] == base['fnv'][2:]
    assert b['fnv'][1] != base['fnv'][1]
    assert inventory(dev + '_A') == inventory(dev + '_R') == base
    for stage in ['A', 'end', 'B', 'R', 'B1', 'R1', 'B2', 'R2', 'B3', 'R3']:
        assert inventory(f'{dev}_{stage}-live') == (b if stage.startswith('B') else base)
    for op, state in [('edit', 'B'), ('render', 'B'), ('rollback', 'R'), ('render', 'R')]:
        group = [r for r in calls if r['op'] == op and r['stage'] in [state + i for i in '123']]
        assert len(group) == 3
        show(op, state, 'ms', *[median(r[key] for r in group) for key in ('ms', 'internal')])
    for checks in (False, True):
        cycles = [sum(r['ms'] for r in calls if r['stage'] in ('B' + i, 'R' + i)
                      and (checks or r['op'] != 'check')) for i in '123']
        show('cycle ms, checks', checks, median(cycles))
    memory(dev)
    for index, view in enumerate(views):
        a_pixels = pixels(dev + '_A', view)
        b_pixels = pixels(dev + '_B', view)
        for stage in stages:
            label = dev + '_' + stage
            img = pixels(label, view)
            mask = img[:, :, 3] >= 128
            y, x = np.where(mask)
            assert min(x.min(), y.min()) > 0 and max(x.max(), y.max()) < 767
            xor = int((mask != (a_pixels[:, :, 3] >= 128)).sum())
            variant = stage.startswith('B')
            assert (xor > 0) == variant and (not variant or np.array_equal(mask, b_pixels[:, :, 3] >= 128))
            changed, maximum, first = compare(a_pixels, img)
            repeat, amplitude, _ = compare(b_pixels if variant else a_pixels, img)
            frame = renders[stage][index]
            assert frame['camera'] == view
            if dev == 'GPU':
                assert frame['device'][1] == 'OPTIX' and 'RTX 5070 Ti' in frame['device'][0]
            else:
                assert frame['device'] == ['CPU']
            rows.append(dict(device=dev, stage=stage, camera=view, render_ms=frame['ms'],
                             changed=changed, maximum=maximum, first=first, xor=xor, area=len(x),
                             left=x.min(), right=x.max(), top=y.min(), bottom=y.max(),
                             repeat_pixels=repeat, repeat_max=amplitude, path=f'{label}_{view}.png'))
        group = rows[-len(stages):]
        for kind in 'ARB':
            part = [r for r in group if r['stage'].startswith(kind) and r['stage'] != 'A']
            show(view, kind, 'vs A', [r['changed'] for r in part], 'max channel',
                 max(r['maximum'] for r in part), 'xor', part[0]['xor'],
                 'repeat', max(r['repeat_pixels'] for r in part))
assert len(rows) == 84
with (out / 'frames.csv').open('w', newline='') as f:
    table = csv.DictWriter(f, fieldnames=rows[0])
    table.writeheader()
    table.writerows(rows)
(out / 'summary.txt').write_text('\n'.join(summary) + '\n', encoding='utf8')
