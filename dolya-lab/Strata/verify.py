"""Check saved LYR1 series using the exported directed edges, independently of C#."""
import json
import struct
import sys
from pathlib import Path


def load(file, inspect=None):
    with file.open('rb') as f:
        magic, length = struct.unpack('<4sI', f.read(8))
        assert magic == b'LYR1' and 0 < length < 32000000
        h = json.loads(f.read(length))
        n = h['w']*h['h']
        zones = f.read(n)
        assert h['schema'] == 'dolya.layers/1'
        old = {}
        for index, fr in enumerate(h['frames']):
            assert fr['epoch'] == index or (index == 1 and len(h['frames']) == 2 and fr['epoch'] > 1)
            assert fr['day'] == fr['epoch']*h['period']
            w = h['w']
            terrain, height, flags = f.read(n), f.read(n), f.read(n)
            assert len(flags) == n
            assert set(terrain) <= set(range(6))
            marks = {m['id']: m['cell'] for m in fr['marks']}
            assert len(marks) == len(set(marks.values())) == (6 if h['depth'] == 1 else 8)
            assert len(fr['trips']) == 10
            if index == 0:
                base = terrain, height, marks
            else:
                assert fr['stamp'] != h['frames'][0]['stamp']
                assert fr['opened'] > 0 and fr['closed'] > 0
            assert fr['changed'] == sum(x != y for x,y in zip(terrain,base[0]))
            for i, zone in enumerate(zones):
                if zone:
                    assert terrain[i] == base[0][i] and height[i] == base[1][i]
            for m in fr['marks']:
                u = m['cell']
                v = base[2][m['id']]
                if m['zone']:
                    assert zones[u] == m['zone']
                if m['passage']:
                    assert (u%w-v%w)**2 + (u//w-v//w)**2 <= h['radius']**2
                elif not h['byTrip']:
                    assert u == v
            for j, t in enumerate(fr['trips']):
                shift = 4 if t['profile'] == 'cargo' else 0
                paths = t['paths']
                goal = ('first', 'second', 'third', 'camp', 'cache')[j%5]
                expected = ('mouth', goal, 'light') if j<5 else (goal, 'mouth', 'cargo')
                assert (t['from'], t['to'], t['profile']) == expected
                need = 2 if j%5 in (0, 2) or (j%5 == 1 and h['depth'] <= 2) else 1
                assert len(paths) >= t['need'] == need
                assert all(0 < p['seconds'] and 0 < p['metres'] for p in paths)
                assert all(p['seconds'] <= q['seconds'] for p,q in zip(paths,paths[1:]))
                assert len({tuple(sorted(p['witnesses'])) for p in paths}) == len(paths)
                def count(cells):
                    bad = 0
                    for a,b in zip(cells,cells[1:]):
                        assert abs(a%w-b%w)+abs(a//w-b//w) == 1
                        d = (1,w,-1,-w).index(b-a)
                        if not flags[a] & (1 << (shift+d)):
                            bad += 1
                    return bad
                for p in paths:
                    cells = p['cells']
                    assert cells[0] == marks[t['from']] and cells[-1] == marks[t['to']]
                    assert len(cells) == len(set(cells)) and count(cells) == 0
                now = paths[0]['cells']
                if index == 0:
                    old[j] = now
                assert count(old[j]) == t['blocked']
                a,b = set(old[j]),set(now)
                assert abs(len(a&b)/len(a|b)-t['reuse']) < .000006
                if inspect is not None:
                    inspect(h, index, j, flags)
        if h['depth'] == 1:
            a,b,c = (t['paths'][0]['seconds'] for t in h['frames'][0]['trips'][:3])
            assert a <= 900 and a <= 0.64*max(b,c)+.01
        assert not f.read(1)
    return h


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    folder,seed = Path(sys.argv[1]), int(sys.argv[2])
    for d in range(1,11):
        h = load(folder/f'{seed}-{d}.lyr')
        assert (h['seed'], h['depth']) == (seed,d)
        assert h['stable'] == (d<=2) and h['byTrip'] == (d==10)
        assert (len(h['frames'])==1) == h['stable']
        links = {m['passage'] for m in h['frames'][0]['marks'] if m['passage']}
        up = {'surface'} if d==1 else {f'{d-1}/{i}' for i in range(1,4)}
        assert links == up | {f'{d}/{i}' for i in range(1,4)}
        print(d, [(round(100*f['changed']/(h['w']*h['h']),1),
                   sum(t['blocked']>0 for t in f['trips'])) for f in h['frames'][1:]])
    print('PASS', seed)
