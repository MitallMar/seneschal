import json,re,sys
from pathlib import Path
sys.path.insert(0,'polyana/tools/dsh')
from meter_core import Meter
p=Path(sys.argv[1])
m=Meter()
for l in (p/'events.jsonl').read_text('utf8').splitlines():
 try:e=json.loads(l)
 except:continue
 m.feed(e)
 if e.get('type')=='final':
  print(e['reason'])
  t=e.get('text','')
  out=re.search(r'```(?:python|py)?\s*(.*?)```',t,re.S)
  (p/'candidate.py').write_text(out.group(1) if out else t,'utf8')
print(m.finish(),(p/'time.txt').read_text())
(p/'usage.json').write_text(json.dumps(m.finish()))
