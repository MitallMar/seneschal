from pathlib import Path
import json,sys,hashlib
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]/'polyana/codex-skills/experience'))
import learn
def load(path):return json.loads((d/path).read_text(encoding="utf-8-sig"))
def save(path,data):(d/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding="utf8")
def sha(b):return hashlib.sha256(b).hexdigest()
for path,h in load("lock.json").items():assert sha((d/path).read_bytes())==h,path
mapping={'oak':'A','iris':'B','jade':'N','ash':'A','elm':'B'}
all_cases={}
for sample in ['tasks','reserve']:
 key=load(sample+'_key.json')
 base='panel_'+sample+'/'
 grades=load(base+'grades.json')
 cases=load(base+'cases.json')
 assert set(grades)==set(cases)==set(key)
 for k,variants in key.items():
  assert len(grades[k])==len(variants)
  row={'case':k.lower()}
  for i,name in variants.items():
   code=mapping[name]
   raw=cases[k][i]
   assert raw==load(name+'/answers.json')[k]
   a,note=grades[k][i]
   assert a in (0,1) and note
   row[code]=bool(a)
   row['sha'+code]=sha(raw.encode())
   row['why'+code]=note
  row['critical']='CRITICAL' in row['whyB']
  all_cases[k]=row
  print(k, *[int(row.get(c,False)) for c in ('N','A','B')], *[c+':'+row['why'+c] for c in ('N','A','B') if row.get(c)==False])
save('scored.json',all_cases)
for c in 'CD':
 rows=[all_cases[c+str(i)] for i in range(1,11)]
 core=rows[:8]
 print(c,learn.judge(core),[sum(r[n] for r in core) for n in 'NAB'],[sum(r[n] for r in rows[8:]) for n in 'AB'])
 print('gain',[r['case'] for r in rows if r['B'] and not r['A']], 'loss',[r['case'] for r in rows if r['A'] and not r['B']])
 print('eligible',learn.judge(core)=='на рассмотрение' and sum(r['B'] for r in core)>=6 and all(r['B'] and not r['critical'] for r in rows[8:]))
