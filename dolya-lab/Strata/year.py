"""Audit the paired return trips in a LYR2 experiment. Python 3, stdlib only."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import random
from statistics import median, mean

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import survey
import verify


def read(path, thorough):
    # Rebuild the bands from full disks, independently of the generator's crescents.
    # This checks both successful walks and the absence of a walk when one is claimed.
    def inspect(h, i, j, flags):
        survey.measure(h, i, j, flags)
    h = verify.load(path, inspect if thorough else None)
    assert h['schema'] == 'dolya.layers/2' and path.name == f"{h['seed']}-{h['depth']}.lyr"
    return h


def rows(h):
    first = h['frames'][0]
    depth = h['depth']
    goals = 3 if h['byTrip'] else 5
    for goal in range(goals):
        initial = [first['trips'][i]['paths'][0] for i in (goal, goal+5)]
        n = sum(len(p['cells'])-1 for p in initial)
        was = sum(p['seconds'] for p in initial)
        if h['stable']:
            series = [(0,t) for t in (1,6,12)]
        else:
            series = [(i,f['epoch']) for i,f in enumerate(h['frames']) if i>0]
            if not h['byTrip']:
                assert all(t % 30 == 0 for i,t in series), 'Year table uses whole months'
                series = [(i,t//30) for i,t in series]
        for i,t in series:
            f = h['frames'][i]
            checks = [f['trips'][j] for j in (goal,goal+5)]
            assert checks[0]['to'] == checks[1]['from']
            blocked = sum(a['blocked'] for a in checks)
            ok = all(a['band']==20 for a in checks)
            wide = all(a['band']>0 for a in checks)
            best = sum(a['paths'][0]['seconds'] for a in checks)
            nearby = (sum(h['history'][i]['local'][j]['seconds'] for j in (goal,goal+5))
                      if ok and i else best if ok else None)
            assert not ok or nearby >= best-.001
            yield dict(seed=h['seed'],depth=depth,month_or_trip_offset=t,goal=checks[0]['to'],
                       changed_pct=100*f['changed']/(h['w']*h['h']),
                       steps_pct=100*(n-blocked)/n,edges=n,closed=blocked,
                       through=int(ok),within60=int(wide),exact_edges=int(blocked==0),
                       light20=int(checks[0]['band']==20),cargo20=int(checks[1]['band']==20),
                       base_s=round(was,2),fast_s=round(best,2),
                       near20_s=round(nearby,2) if ok else '',
                       corrections=h['history'][i]['restored'])


def interval(group):
    # Resample whole worlds: paths on a shared trunk are correlated.
    seeds = defaultdict(list)
    for r in group:
        seeds[r['seed']].append(r['through'])
    assert len({len(v) for v in seeds.values()})==1
    scores = [mean(seeds[k]) for k in sorted(seeds)]
    rng = random.Random(1993)
    sample = sorted(100*sum(rng.choices(scores,k=len(scores)))/len(scores) for _ in range(2500))
    return round(sample[62],1),round(sample[-63],1)


def report(data):
    groups = defaultdict(list)
    lookup = {}
    for r in data:
        d,t = r['depth'],r['month_or_trip_offset']
        groups[d,t].append(r)
        k = d,t,r['seed'],r['goal']
        assert k not in lookup
        lookup[k] = r
    print('depth  months_or_extra_trips  n  both20  %  bootstrap95%  both60  exact  steps_mean%  steps_median%  change_mean%  abs_dt_median%  detour20_p90%  corrected_maps')
    for (d,t),group in sorted(groups.items()):
        ok = sum(r['through'] for r in group)
        n = len(group)
        add = sorted(100*(r['near20_s']/r['fast_s']-1) for r in group if r['through'])
        p90 = round(add[(9*len(add)-1)//10],1) if add else '-'
        print(d,t,n,ok,round(100*ok/n,1),interval(group),sum(r['within60'] for r in group),
              sum(r['exact_edges'] for r in group),round(mean(r['steps_pct'] for r in group),2),
              round(median(r['steps_pct'] for r in group),2),round(mean(r['changed_pct'] for r in group),2),
              round(median(abs(100*(r['fast_s']/r['base_s']-1)) for r in group),2),
              p90,len({r['seed'] for r in group if r['corrections']}))
    print('depth  n  passed_at_1_6_12  returned_by_12_after_missing_at_6  failed_at_12_after_passing_at_6')
    for d,t in sorted(groups):
        if t!=12 or (d,6) not in groups or (d,1) not in groups:
            continue
        tests = [[lookup[d,m,r['seed'],r['goal']]['through'] for m in (1,6,12)] for r in groups[d,t]]
        print(d,len(tests),sum(all(a) for a in tests),sum(not b and c for a,b,c in tests),
              sum(b and not c for a,b,c in tests))


def table(data, seeds):
    groups = defaultdict(list)
    for row in data:
        groups[row['depth'],row['month_or_trip_offset']].append(row)
    result = []
    for depth in range(1,11):
        cells = []
        for age in (1,6,12):
            group = groups[depth,age]
            assert len(group)==len(seeds)*(3 if depth==10 else 5)
            cells.append(dict(age=age,n=len(group),through=sum(r['through'] for r in group),
                              wide=sum(r['within60'] for r in group),
                              exact=sum(r['exact_edges'] for r in group),
                              steps=round(mean(r['steps_pct'] for r in group),3)))
        result.append(dict(depth=depth,cells=cells))
    return dict(schema='dolya.seasons/1',seeds=sorted(seeds),rows=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('csv',type=Path)
    parser.add_argument('--quick', action='store_true',help='Omit the independent strip search')
    parser.add_argument('--depths',default='1,2,3,4,5,6,7,8,9,10')
    parser.add_argument('--seeds',type=int,required=True,help='Expected number of complete worlds')
    parser.add_argument('--table', type=Path, help='Also export the 10 × 3 overview for Layer02')
    args = parser.parse_args()
    depths = {int(d) for d in args.depths.split(',')}
    seeds = defaultdict(set)
    dates = {}
    result = []
    count = 0
    for file in sorted(args.folder.glob('*.lyr')):
        if int(file.stem.rsplit('-',1)[1]) not in depths:
            continue
        h = read(file, not args.quick)
        seed,d = h['seed'],h['depth']
        assert d not in seeds[seed]
        seeds[seed].add(d)
        stamps = tuple(f['epoch'] for f in h['frames'])
        assert dates.setdefault(d,stamps)==stamps
        count += len(h['frames'])
        result.extend(rows(h))
    assert len(seeds)==args.seeds and all(v==depths for v in seeds.values()), seeds
    assert result
    print('Seeds', sorted(seeds),'frames',count,'independent strips',not args.quick)
    print('Observation dates / trip offsets',dates)
    report(result)
    with args.csv.open('x',encoding='utf8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)
    if args.table:
        with args.table.open('x',encoding='utf8') as stream:
            json.dump(table(result,seeds),stream,indent=2)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    main()
