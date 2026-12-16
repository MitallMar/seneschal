"""Unscored sensitivity test devised after submission. A single dip while moving away."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / 'South' / 'data.json').read_bytes())
case = next(s for s in data if s['id']=='P42')
case['id'] = 'dip'
by_name = {s['name']:s for s in case['samples']}
target = by_name['auto8_800']
other = by_name['auto6_600']
for field in ('predict','after','render','render_after','median_rgb'):
    target[field] = other[field]
path = root/'judge'/'dip.json'
path.write_text(json.dumps([case]),encoding='utf-8')
out = {}
for side in ('South','North'):
    res = subprocess.check_output([sys.executable,'-I','-B','-X','utf8','check.py',str(path)],
                                  cwd=root/side,timeout=20)
    out[side] = json.loads(res)['dip']['code']
print('700, 800, 950 cm', [by_name[k]['predict'] for k in ('auto7_700','auto8_800','auto9_950')])
print(out)
(root/'judge'/'dip-result.json').write_text(json.dumps(out),encoding='utf-8')
