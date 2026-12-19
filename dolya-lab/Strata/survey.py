"""Measure how much of a known road still helps after the layer changes. No game state."""
from collections import defaultdict, deque
from math import isqrt, ceil
from pathlib import Path
from statistics import median
import csv
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify


def band(w, h, line, r):
    # Union of metric disks on the grid, clipped on all four sides.
    out = bytearray(w*h)
    spans = [(dy, isqrt(r*r-dy*dy)) for dy in range(-r, r+1)]
    for p in line:
        y, x = divmod(p, w)
        for dy, dx in spans:
            if 0 <= y+dy < h:
                pos = (y+dy)*w
                a, b = pos+max(0, x-dx), pos+min(w, x+dx+1)
                out[a:b] = b'\1'*(b-a)
    return out


def reaches(area, w, flags, shift, start, end):
    if not area[start] or not area[end]:
        return False
    todo = deque([start])
    offsets = (1, w, -1, -w)
    area[start] = 0
    while todo:
        u = todo.popleft()
        if u == end:
            return True
        mask = (flags[u] >> shift) & 15
        while mask:
            low = mask & -mask
            v = u + offsets[low.bit_length()-1]
            if area[v]:
                todo.append(v)
                area[v] = 0
            mask -= low
    return False


def measure(h, index, j, flags):
    frames, w, height = h['frames'], h['w'], h['h']
    f = frames[index]
    trip = f['trips'][j]
    back = trip['profile'] == 'cargo'
    goal = trip['from'] if back else trip['to']
    first = frames[0]['trips'][j]
    assert (trip['from'], trip['to'], trip['profile']) == (first['from'], first['to'], first['profile'])
    old, now = first['paths'][0], trip['paths'][0]
    a, b = old['cells'], now['cells']
    row = dict(seed=h['seed'], depth=h['depth'], epoch=f['epoch'], goal=goal, back=int(back),
               area=100*f['changed']/(w*height), blocked=trip['blocked'], paths=len(trip['paths']),
               was=old['seconds'], now=now['seconds'], delta=now['seconds']-old['seconds'])
    # On ten, room locations themselves move. Keep them out of the road statistics.
    if not index:
        return row
    for radius in (20, 60):
        r = int(radius/h['step'])
        assert r*h['step'] == radius
        area = band(w, height, a, r)
        if h['schema']=='dolya.layers/2' and trip['band']==radius:
            assert all(area[u] for u in h['history'][index]['local'][j]['cells'])
        inside = sum(area[i] for i in b)
        if radius == 20:
            row['near'] = 100*inside/len(b)
        ok = (inside == len(b) or reaches(area, w, flags, 4*back, b[0], b[-1]))
        row['within'+str(radius)] = int(ok)
        if ok and radius == 20:
            row['within60'] = 1
            break
    if 'band' in trip:
        assert trip['band'] == (20 if row['within20'] else 60 if row['within60'] else 0)
    if h['byTrip'] and goal in ('camp', 'cache'):
        for name in ('near','within20','within60'):
            del row[name]
    return row


def summary(rows):
    groups = defaultdict(list)
    for row in rows:
        if 'near' in row:
            groups[row['depth']].append(row)
    print('depth  n  area%  cut  within20  within60  near%  |dt|%  p90%  worse>25%  better>25%  both20  both60')
    for d, group in sorted(groups.items()):
        def med(key):
            return round(median(x[key] for x in group), 1)
        def count(key):
            return sum(x[key] > 0 for x in group)
        paired = defaultdict(lambda: [0,0,0,0,0])
        for x in group:
            p = paired[x['seed'],x['epoch'],x['goal']]
            p[0] += x['was']
            p[1] += x['now']
            p[2] += 1
            p[3] += x['within20']
            p[4] += x['within60']
        assert all(p[2] == 2 for p in paired.values())
        diff = [100*(p[1]/p[0]-1) for p in paired.values()]
        dev = sorted(map(abs, diff))
        print(d, len(group), med('area'), count('blocked'), count('within20'), count('within60'),
              med('near'), round(median(dev),1), round(dev[ceil(.9*len(dev))-1],1),
              sum(delta>25 for delta in diff), sum(delta < -25 for delta in diff),
              sum(p[3]==2 for p in paired.values()), sum(p[4]==2 for p in paired.values()))


def check():
    # A missing forward step, a short detour and a shift beyond the margin.
    w, h = 7, 5
    line = [8, 9, 10, 11, 12]
    f = bytearray(w*h)
    f[8], f[9], f[16], f[17], f[10], f[11] = 1, 2, 1, 8, 1, 1
    assert not reaches(band(w,h,line,0), w, f, 0, 8, 12)
    assert reaches(band(w,h,line,1), w, f, 0, 8, 12)
    assert not reaches(band(w,h,line,1), w, f, 4, 8, 12)
    assert not reaches(band(w,h,line,1), w, f, 0, 12, 8)
    assert not reaches(band(w,h,line,1), w, f, 0, 8, 26)
    assert sum(band(w,h,[0],2)) == 6


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    check()
    output, *folders = sys.argv[1:]
    rows, seen = [], set()
    for folder in folders:
        for path in sorted(Path(folder).glob('*.lyr')):
            h = verify.load(path, lambda *args: rows.append(measure(*args)))
            key = h['seed'], h['depth']
            assert key not in seen and path.name == f'{key[0]}-{key[1]}.lyr'
            seen.add(key)
            print('checked', *key, flush=True)
    assert rows
    with open(output, 'x', newline='', encoding='utf8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)
    summary(rows)
