"""Verify the frozen file selection before switching roots. Does not rename anything."""
import runpy,csv,json,re
from pathlib import Path
audit=Path(__file__).resolve().parent
assert audit==Path("C:/Polyana_5.9/_audit")
def table(name):
    with (audit/name).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f,delimiter=';')
src=runpy.run_path(str(audit/'snapshot.py'))
src['visit'](src['root'])
def info(rows):
    return {p:(s,t) for p,s,t,_ in rows}
snapshot=info(json.loads((audit/'snapshot.json').read_text(encoding='utf8')))
current=info(src['rows'])
changes=set(snapshot.items())^set(current.items())
print('Snapshot',len(current),'changes',len(changes),sorted(changes)[:4])
assert not changes
def selection():
    with (audit/'C.csv').open(encoding='utf-8-sig',newline='') as f:
        return {p:(int(s),int(t)) for p,s,t,k in list(csv.reader(f,delimiter=';'))[1:]}
selected=selection()
assert len(selected)==155734 and all(current[p]==v for p,v in selected.items())
seen=set()
for r in table('verified.csv'):
    p=r['Path']
    assert p not in seen and selected[p][0]==int(r['Size']) and re.fullmatch('[a-f0-9]{64}',r['SHA256']) and not r['Error'],p
    seen.add(p)
assert seen==set(selected)
print('Verified',len(seen),sum(s for s,t in selected.values()))
