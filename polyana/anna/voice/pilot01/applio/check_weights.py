from pathlib import Path
import torch,json,hashlib
torch.set_num_threads(3)
l=Path('logs/Anna01')
out={}
for f in list(l.glob('Anna01*.pth'))+[l/'Anna01.index']:
 with f.open('rb') as h: out[f.name]=hashlib.file_digest(h,'sha256').hexdigest()
 if f.suffix=='.pth':
  d=torch.load(f,map_location='cpu',weights_only=True)
  assert d['step']==58*d['epoch']
  assert all(torch.isfinite(y).all() for y in d['weight'].values())
  print(f.name,len(d['weight']),d['epoch'],d['step'])
print(out)
Path('Anna01/checksums.json').write_text(json.dumps(out,indent=2))
