"""Compare old/new snapshots at the same actual times, on the same initial terrain."""
from collections import defaultdict
import argparse
import json
from pathlib import Path


def read(path):
    with path.open('rb') as f:
        assert f.read(4) in (b'LYR1',b'LYR2')
        h=json.loads(f.read(int.from_bytes(f.read(4),'little')))
        start=f.read(4*h['w']*h['h'])  # zones, initial ground, elevation, masks
    return h,start


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference',type=Path)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--layers',default='3,4,5,6')
    parser.add_argument('--seeds',type=int,required=True)
    opt=parser.parse_args()
    levels={int(x) for x in opt.layers.split(',')}
    series=defaultdict(set)
    totals=defaultdict(list)
    for path in sorted(opt.reference.glob('*.lyr')):
        seed,depth=map(int,path.stem.rsplit('-',1))
        if depth not in levels:
            continue
        a,base=read(path)
        b,current=read(opt.candidate/path.name)
        assert base==current and a['frames'][0]==b['frames'][0], path
        assert (a['seed'],a['depth'])==(b['seed'],b['depth'])==(seed,depth)
        assert depth in range(3,10) and depth not in series[seed]
        series[seed].add(depth)
        for before,after in zip(a['frames'][1:],b['frames'][1:],strict=True):
            day=before['day']
            assert day==after['day']>0
            for j in range(5):
                def available(f):
                    return all(f['trips'][q]['band']==20 for q in (j,j+5))
                entry=available(before),available(after)
                totals[depth,day].append(entry)
                totals[depth,'total'].append(entry)
    assert len(series)==opt.seeds and all(part==levels for part in series.values())
    print('Identical starting maps',len(series)*len(levels))
    print('depth days trips before after improved lost')
    for d,day in sorted(totals,key=lambda k:(k[0], k[1] if k[1]!='total' else 1e9)):
        sample=totals[d,day]
        print(d,day,len(sample),sum(a for a,b in sample),sum(b for a,b in sample),
              sum(b and not a for a,b in sample),sum(a and not b for a,b in sample))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    main()
