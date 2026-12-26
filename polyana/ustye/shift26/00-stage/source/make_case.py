"""Refresh the warning footprint and the browser vignette from completed measurements."""
from pathlib import Path
import sys,json
s=Path(__file__).resolve().parents[1]
root=s.parent
def read(p):return p.read_text(encoding="utf-8-sig")
def document(p):return json.loads(read(p))
ref=root/'20-motion/ready/K01/засада/v01/sweep.json'
if '--sweep' in sys.argv:
    trial=document(ref)
    assert trial['rate_hz']==120 and trial['parent_scale_included']==1.5
    points=[dict(x=x,z=z,t=m['t']) for m in trial['samples'] if 1.1<=m['t']<=1.5 for x,z in m['below_0_2']]
    assert len(points)==545
    dest=s/'Etude/animals/K01_sweep.json'
    if dest.exists():assert document(dest)==points,'Footprint changed. Check poses before replacing reference.'
    else:dest.write_text(json.dumps(points,separators=(',',':')),encoding='utf8')
    print(len(points),'claw samples')
if '--page' in sys.argv:
    folder='field01'
    frames=s/'frames'/folder
    positions=document(frames/'positions.json')
    for slot,items in positions.items():
        for key in items:assert (frames/f'{slot}_{key}.png').is_file(),(slot,key)
    page=read(s/'source/playcase.html').replace('__POSITIONS__',json.dumps(positions,ensure_ascii=False)).replace('__FIELD__',folder)
    (root/'ambush.html').write_text(page,encoding='utf-8')
    print('Browser vignette',sum(map(len,positions.values())),'stills')
