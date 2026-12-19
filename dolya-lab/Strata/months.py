"""Cross-check calendar snapshots, renewed maps and the two sides of the transitional level."""
from collections import defaultdict
from statistics import mean
from pathlib import Path
import argparse
import csv
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import survey


def unpack(path):
    with path.open('rb') as f:
        assert f.read(4) == b'LYR2'
        h = json.loads(f.read(int.from_bytes(f.read(4),'little')))
        n = h['w']*h['h']
        zones = f.read(n)
        snaps = {}
        for fr,log in zip(h['frames'],h['history'],strict=True):
            day = fr['day']
            assert day==fr['epoch'] and day not in snaps
            snaps[day] = fr,log,f.read(n),f.read(n),f.read(n)
            assert len(snaps[day][-1])==n
        assert not f.read(1)
    return h,zones,snaps


def compatible(h, known, current, j):
    a = known[0]['trips'][j]['paths'][0]['cells']
    b = current[0]['trips'][j]['paths'][0]['cells']
    area = survey.band(h['w'],h['h'],a,int(20/h['step']))
    return (all(area[u] for u in b)
            or survey.reaches(area,h['w'],current[-1],4*(j>=5),b[0],b[-1]))


def sides(folder):
    # Compare like-sized halves of the same map. Assign the side by geometry,
    # never by looking at which half actually changed more.
    pairs = defaultdict(list)
    for path in sorted(folder.glob('*-6.lyr')):
        h,_,snaps = unpack(path)
        assert h['depth']==6
        w = h['w']
        assert w%2==0 and h['wideSide'] in (-1,1)
        old = snaps[0][2]
        broad_right = h['wideSide'] > 0

        def side(i):
            return int((i%w >= w//2) != broad_right)

        floor = [[],[]]
        roads = [[],[]]
        for i,b in enumerate(old):
            if b==1:
                floor[side(i)].append(i)
        for t in snaps[0][0]['trips']:
            shift = 4 if t['profile']=='cargo' else 0
            cells = t['paths'][0]['cells']
            for a,b in zip(cells,cells[1:]):
                bit = 1 << (shift+(1,w,-1,-w).index(b-a))
                roads[side(a)].append((a,bit))
        for day in (30,180,360):
            fr,_,ground,_,_ = snaps[day]
            left = sum(1 for i,(a,b) in enumerate(zip(old,ground)) if a!=b and i%w<w//2)
            right = fr['changed']-left
            wide,narrow = (left,right) if h['wideSide']<0 else (right,left)
            held = [all(fr['trips'][k]['band']==20 for k in (j,j+5)) for j in range(5)]
            # A broad hall has more floor to lose per square kilometre.
            # Compare loss against initial floor and initial directed steps too.
            lost = [100*mean(ground[i]!=1 for i in half) for half in floor]
            broken = [100*mean(not snaps[day][-1][i]&bit for i,bit in half) for half in roads]
            pairs[day].append((200*wide/len(old),200*narrow/len(old),held[2]+held[4],sum(held[:2]),
                               *lost,*broken))
    assert pairs
    print('depth 6, broad/narrow: days worlds material_change%  destinations_held%  lost_floor%  blocked_steps%')
    for day, group in pairs.items():
        a,b,c,d,e,f,g,h = zip(*group)
        print(day,len(group),round(mean(a),2),round(mean(b),2),round(50*mean(c),1),
              round(50*mean(d),1),*[round(mean(col),2) for col in (e,f,g,h)])


def longitudinal(baseline, folder, count, output, table):
    rows = []
    matches = 0
    by_depth = defaultdict(set)
    dates = [0]+list(range(30,391,30))+[540,720]
    for path in sorted(folder.glob('*.lyr')):
        h,zones,snaps = unpack(path)
        ref,zones0,bookends = unpack(baseline/path.name)
        assert zones==zones0 and list(snaps)==dates
        assert (h['seed'],h['depth'])==(ref['seed'],ref['depth'])
        by_depth[h['depth']].add(h['seed'])
        # A jump to a date and a sequence of visits must reconstruct the
        # exact same geology, directed edges, landmarks, routes and durations.
        for day in (0,30,180,360):
            assert snaps[day]==bookends[day], (path,day)
            matches += 1
        for j in range(5):
            def ok(start,end):
                return all(compatible(h,snaps[start],snaps[end],k) for k in (j,j+5))

            status = {}
            for day in dates[1:]:
                legs = snaps[day][0]['trips']
                status[day] = all(legs[k]['band']==20 for k in (j,j+5))
            # Independent reachability of the same old roads on all key dates.
            for day in (30,180,360):
                assert status[day] == ok(0,day)
            row = dict(seed=h['seed'],depth=h['depth'],goal=snaps[0][0]['trips'][j]['to'])
            row.update({'m'+str(day//30):int(value) for day,value in status.items()})
            row.update(all12=int(all(status[d] for d in dates[1:13])),
                       fresh11_12=int(ok(330,360)),fresh6_12=int(ok(180,360)),
                       fresh12_13=int(ok(360,390)),fresh12_18=int(ok(360,540)),fresh12_24=int(ok(360,720)))
            rows.append(row)
    assert rows and set(by_depth)=={3,4,5,6,7}
    assert len(by_depth[3])==count and all(x==by_depth[3] for x in by_depth.values())
    print('Matched full snapshots',matches)
    print('depth n  held_at_each_month_1_to_12  all12  reopened_at12  nov_dec  jun_dec  updated_map_in_year_two_after_1_6_12')
    stats = []
    for d in sorted(by_depth):
        group = [r for r in rows if r['depth']==d]
        def total(k):
            return sum(r[k] for r in group)
        months = [total('m'+str(i)) for i in range(1,13)]
        stats.append(dict(depth=d,n=len(group),months=months,always=total('all12'),
                          reopened=total('m12')-total('all12'),fresh=total('fresh11_12')))
        print(d,len(group),months,total('all12'),total('m12')-total('all12'),
              total('fresh11_12'),total('fresh6_12'),*[total('fresh12_'+str(k)) for k in (13,18,24)])
    with output.open('x',encoding='utf8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if table:
        with table.open('x',encoding='utf8') as stream:
            json.dump(dict(schema='dolya.months/1',seeds=sorted(by_depth[3]),rows=stats),stream,indent=2)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('--monthly',type=Path)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--table',type=Path)
    parser.add_argument('--seeds',type=int,default=15)
    options=parser.parse_args()
    sides(options.baseline)
    if options.monthly:
        if not options.csv:
            parser.error('--csv required with --monthly')
        longitudinal(options.baseline,options.monthly,options.seeds,options.csv,options.table)
