"""Audit entrances and test whether a second old road helps. Reads only LYR1."""
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median


def visit(w, flags, shift, root, goals, reverse):
    todo = [root]
    pending = set(goals) - {root}
    seen = bytearray(len(flags))
    seen[root] = 1
    # Walking the transpose proves routes back even on one-way slopes.
    steps = [(delta, 1 << (shift+(i^2 if reverse else i)))
             for i, delta in enumerate((1, w, -1, -w))]
    for u in todo:
        for delta, bit in steps:
            v = u+delta
            if not seen[v] and flags[v if reverse else u] & bit:
                seen[v] = 1
                todo.append(v)
                pending.discard(v)
        if not pending:
            return
    assert not pending, (root, pending, shift, reverse)


def survived(cells, flags, w, shift):
    deltas = (1,w,-1,-w)
    return all(flags[a] & (1 << (shift+deltas.index(b-a))) for a,b in zip(cells,cells[1:]))


def examine(path, totals, ratios):
    with path.open('rb') as f:
        assert f.read(4) in (b'LYR1', b'LYR2')
        h = json.loads(f.read(int.from_bytes(f.read(4),'little')))
        d,w = h['depth'],h['w']
        n = w*h['h']
        f.read(n)
        first = h['frames'][0]
        if d == 1:
            for j in (0,1,2,5,6,7):
                a,b = first['trips'][j]['paths'][:2]
                ratios[j].append(b['seconds']/a['seconds'])
        for frame in h['frames']:
            f.read(2*n)
            flags = f.read(n)
            assert len(flags) == n
            assert not any(flags[:w]+flags[-w:]+flags[::w]+flags[w-1::w])
            marks = {m['id']:m['cell'] for m in frame['marks']}
            goals = list(marks.values()) + [m['cell'] for m in first['marks'] if m['passage']]
            for shift in (0,4):
                for reverse in (False,True):
                    visit(w,flags,shift,marks['mouth'],goals,reverse)
            if frame['epoch'] == 0:
                continue
            for j, t in enumerate(first['trips']):
                if d == 10 and j%5 >= 3:
                    continue
                still = [survived(p['cells'], flags,w, 4 if j>=5 else 0) for p in t['paths']]
                assert still[0] == (frame['trips'][j]['blocked']==0)
                bucket = totals[d]
                bucket[0] += 1
                bucket[1] += int(still[0])
                bucket[2] += int(not still[0] and any(still[1:]))
        assert not f.read(1)
    return len(h['frames'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    folder = Path(sys.argv[1])
    totals = defaultdict(lambda: [0,0,0])
    ratios = defaultdict(list)
    paths = sorted(folder.glob('*.lyr'))
    assert paths
    frames = sum(examine(p, totals, ratios) for p in paths)
    print('PASS files',len(paths),'frames',frames)
    print('depth  queries  intact  alternative_intact')
    for d, group in sorted(totals.items()):
        print(d, *group)
    print('upper trip (0..2 light, 5..7 cargo)  n  median  max  count_over_double')
    for j, a in sorted(ratios.items()):
        print(j,len(a),round(median(a),3),round(max(a),3),sum(x>2 for x in a))
