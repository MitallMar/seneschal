from pathlib import Path
import json, random, sys
root=Path(__file__).parent
sample=sys.argv[1]
test=sample=='reserve'
names=['elm','ash'] if test else ['iris','jade','oak']
d=root/('panel_'+sample)
d.mkdir()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
r=random.Random(16510)
rows={}
keys={}
for name in names:
 answers=json.loads((root/name/'answers.json').read_text(encoding="utf-8-sig"))
 assert set(answers)=={f'{c}{i}' for c in 'CD' for i in (range(9,11) if test else range(1,9))}
 for k,a in answers.items():
  rows.setdefault(k,[]).append((name,a))
  if len(a.split())>65:print(name,k,len(a.split()))
cases={}
for k in sorted(rows):
 r.shuffle(rows[k])
 cases[k]={str(i):a for i,(_,a) in enumerate(rows[k])}
 keys[k]={str(i):n for i,(n,_) in enumerate(rows[k])}
dump(d/'cases.json',cases)
dump(root/(sample+'_key.json'),keys)
(d/'brief.md').write_bytes((root/(sample+'.md')).read_bytes())
(d/'criteria.md').write_text('\n'.join(l for l in (root/'rubric.md').read_text(encoding='utf8').splitlines() if l.split(' ')[0] in cases),encoding='utf8')
print(len(rows))
