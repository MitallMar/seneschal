"""Verify the frozen sample and the separate deployment decisions."""
import hashlib
import json
from pathlib import Path

d = Path(__file__).resolve().parent
repo = d.parents[1]
src = repo / 'polyana/codex-skills/packages'
data = json.loads((d/'scored.json').read_bytes())
counts = {}
for group in ('C','D'):
    main = [data[group+str(i)] for i in range(1,9)]
    held = [data[group+str(i)] for i in (9,10)]
    for name in ('N','A','B'):
        for row in main:
            assert type(row[name]) is bool
    wins = [r['case'] for r in main if r['B'] and not r['A']]
    losses = [r['case'] for r in main+held if r['A'] and not r['B']]
    counts[group] = dict(main={k:sum(r[k] for r in main) for k in 'NAB'},
        hold={k:sum(r[k] for r in held) for k in 'AB'},wins=wins,losses=losses,
        critical=[r['case'] for r in main+held if r['critical']])
    if group=='C':
        counts[group]['exclude_C4']={k:sum(r[k] for r in main if r['case']!='c4') for k in 'NAB'}
    assert len(wins)==1 and not losses and not counts[group]['critical']
    assert all(r['B'] for r in held)
    assert len(set(r['shaA'] for r in main+held))==10
    for r in main+held:
        if r['shaA']==r['shaB']: assert r['A']==r['B']
for pkg in ['character-visual-qa','blender-unreal-pipeline']:
    for f in (d/'oak'/pkg).rglob('*'):
        if not f.is_file(): continue
        rel=f.relative_to(d/'oak')
        for folder in (src,Path.home()/'.codex/skills'):
            assert (folder/rel).read_bytes().replace(b'\r\n',b'\n')==f.read_bytes().replace(b'\r\n',b'\n')
def save(p,a):
    (d/p).write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
save('decision.json',counts)
print(counts)
runs=[]
for name,arm in [('jade','N'),('oak','A'),('iris','B'),('ash','A'),('elm','B')]:
    for k in json.loads((d/name/'answers.json').read_bytes()):
        row=data[k]
        obs=dict(selection=dict(status='na',note='Явное использование или контроль без навыков.'),
                 opened=dict(status='na' if arm=='N' else 'unknown',note='Трасса открытия не оценивалась.'),
                 result=dict(status='pass' if row[arm] else 'fail',note=row['why'+arm],evidence='scored.json'))
        runs.append(dict(id=f'{k}-{arm}',observations=obs))
save('observations.json',dict(checks=['selection','opened','result'],runs=runs))
assert len(runs)==56
for file in ['tasks.md','reserve.md','rubric.md','prepare.py','replay.py','blind.py','score.py','verify.py']:
    print(file,hashlib.sha256((d/file).read_bytes()).hexdigest()[:10])
