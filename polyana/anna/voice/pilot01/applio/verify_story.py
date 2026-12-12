from pathlib import Path
import numpy as np,soundfile as sf,re,subprocess,json
d=Path('Anna01/story')
for sub in ['story','listen']:
 f=Path('Anna01')/sub/'Listen.html'
 txt=f.read_text(encoding='utf8')
 for link in re.findall(r'(?:src|href)="([^"]+)"',txt):assert (f.parent/link).is_file(),link
 subprocess.run(['node','--check','-'],input=txt.split('<script>')[1].split('</script>')[0].encode(),check=True)
 print(f,'links & syntax OK')
for k in ['result','rvc5','rvc10']:
 for m in ['sync','free']:
  x,r=sf.read(d/(k+'_'+m+'.wav'));assert r==48000 and x.shape[1]==2 and abs(x).max()<1
  if m=='sync':
   for i,key in enumerate(['spoken',k+'_solo']):assert np.array_equal(x[:,i],sf.read(d/(key+'.wav'))[0])
  print(k,m,len(x)/r,x.std(0),abs(x).max())
m=json.loads(Path('Anna01/manifest.json').read_text())
assert not any(x['source'] in ['3_2_208850.wav','3_2_209688.wav','3_2_095640.wav'] for x in m)
rows=json.loads(Path('../Anna_Voice/experiments/Pilot01/catalog.json').read_text(encoding='utf8'))
assert not any(x['k']=='3_2' and x['start']<2402.68 and x['end']>2388.50 and x['split']=='candidate' for x in rows)
print('exclusion OK')
