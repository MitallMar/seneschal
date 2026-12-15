"""Recalculate the pixel and timing tables. Python, Pillow, NumPy."""
import csv
import json
from pathlib import Path
from statistics import median
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
rows = [json.loads(line) for line in (root/'steps.jsonl').read_text().splitlines()]
memory = list(csv.DictReader((root/'memory.csv').open()))
views = ['Front','Quarter','Profile']
labels = 'A A2 B R B1 R1 B2 R2 B3 R3 A3 A4 A5 A6'.split()
traces = [l.split('Path tracing on: ')[1] for l in (root/'editor.log').read_text(errors='replace').splitlines()
          if 'Path tracing on: ' in l]
print(len(rows),'Python calls',len(traces),'traces',set(traces))
assert len(traces)==86 and all('[CPU]' in l for l in traces[:43])
assert all('5070 Ti' in l and 'OPTIX' in l.upper() and '[CPU]' not in l for l in traces[43:])
frames = []
for device in ('CPU','GPU'):
    seq = [r for r in rows if r['device']==device]
    print(device,len(seq),'requests')
    assert [r['stage'] for r in seq if r['op']=='render']==labels
    for op,first in [('edit','B'),('render','B'),('rollback','R'),('render','R')]:
        reps = [r for r in seq if r['op']==op and r['stage'] in [first+n for n in '123']]
        assert len(reps)==3
        print(op,first,round(median(r['external'] for r in reps),3),round(median(r['result']['ms'] for r in reps),3))
    print('snapshot',[(r['external'],r['result']['ms']) for r in seq if r['op']=='snapshot'])
    samples = [m for m in memory if seq[0]['end'] <= int(m['ms']) <= seq[-1]['end']]
    times = sorted({int(m['ms']) for m in samples})
    print('samples',len(times),'median interval',median(np.diff(times).tolist()))
    for group in ['all','editor','server',*sorted({m['pid'] for m in samples})]:
        peaks = []
        for field in ('ram','vram'):
            sums = {}
            for m in samples:
                if group in ('all',m['tree'],m['pid']) and m[field]:
                    sums[m['ms']] = sums.get(m['ms'],0)+int(m[field])
            peaks.append(round(max(sums.values())/2**20,2) if sums else None)
        print(group,peaks)
    sheet = Image.new('RGB',(960,1044),'#21252b')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('segoeui.ttf',19)
    for col,view in enumerate(views):
        by_label = {}
        for label in labels:
            path = root/f'{device}_{label}_{view}.png'
            with Image.open(path) as im:
                assert im.size==(768,768) and im.mode=='RGBA'
                pixels = np.array(im).astype(np.int16)
                if label in ('A','B','R'):
                    y = ('A','B','R').index(label)*348
                    x = col*320
                    draw.text((x+14,y+5),f'{device}    {label}    {view}',font=font,fill='#edf1f3')
                    thumb = im.resize((320,320),Image.Resampling.LANCZOS)
                    sheet.paste(thumb,(x,y+28),thumb)
            if label=='A':
                base = pixels
            dif = abs(pixels-base)
            mask = pixels[:,:,3]>=128
            assert mask.any()
            xor = int((mask!=(base[:,:,3]>=128)).sum())
            changed = dif.any(axis=2)
            n = int(changed.sum())
            y,x = np.unravel_index(dif.max(axis=2).argmax(),mask.shape)
            by_label[label] = (n,int(dif.max()),xor)
            frames.append([device,view,label,n,int(dif.max()),xor,x,y,base[y,x].tolist(),pixels[y,x].tolist()])
            assert (xor>0)==label.startswith('B')
        print(view,by_label)
    sheet.save(root/(device+'.png'))
assert len(frames)==84
with (root/'frames.csv').open('w',newline='') as f:
    writer = csv.writer(f)
    writer.writerow('device view stage rgba_pixels max_delta xor x y base_rgba sample_rgba'.split())
    writer.writerows(frames)
