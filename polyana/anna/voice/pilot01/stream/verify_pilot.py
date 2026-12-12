from pathlib import Path
import soundfile as sf,json,numpy as np,subprocess
from collections import Counter
import hashlib
rows=json.loads(Path('catalog.json').read_text(encoding='utf8'))
assert len(set(x['id'] for x in rows))==len(rows)==483
last={};totals=Counter()
for x in rows:
 k=x['k'];assert last.get(k,0)<=x['a'] and 300<=x['z']-x['a']<=1200
 last[k]=x['z']
 for d in ['before','after',x['split']]:
  data,sr=sf.read(d+'/'+x['id']+'.wav',dtype='float32')
  assert sr==44100 and data.shape==((x['z']-x['a'])*441,) and np.isfinite(data).all() and abs(data).max()<1
  if d==('before' if x['method']=='raw' else 'after'):ref=data
 assert np.array_equal(data[132:-132],ref[132:-132])
 totals[x['split']]+=x['dur']
 if x['split']=='candidate':totals[k[0]]+=x['dur']
html=Path('Listen.html').read_text(encoding='utf8')
js=html.split('<script>')[1].split('</script>')[0]
subprocess.run(['node','--check','-'],input=js.encode(),check=True)
records=json.loads(js.split('const data=')[1].split(';\nconst el=')[0])
assert len(records)==len(rows) and all(Path(x['file']).is_file() for x in records)
assert sum(bool(x['review']) for x in records)==9
print(totals)
print('WAV files OK',len(rows)*3)
for p in Path('weights').rglob('*.pt'):print(p,hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
