"""Local interactive report. Uses measured aggregates, no external scripts or network dependencies."""
from pathlib import Path
import json,sys,re
src=Path(__file__).parent
lab=Path(sys.argv[1]).resolve()
assert lab==Path('C:/Polyana/00/03_Codex/Humanoit02')
def read(name):return json.loads((lab/'logs'/name).read_text(encoding='utf8'))
def results(run):
    assert re.fullmatch('(ue|game)[A-Z][0-9]*',run)
    return read(run+'-results.json')
audit=read('audit.json');faces=read('faces.json')
names=json.loads((src/'residents.json').read_text(encoding='utf8'))
cast=[]
for row,entry in zip(names,audit['checks']):
    assert row['id']==entry['id']
    cast.append(dict(id=row['id'],name=row['name'],role=row['role'],height=entry['height'],tri=entry['tri'],ue_slots=entry['ue_slots']))
data=dict(editor=results(sys.argv[2]),cast=cast,bytes=audit['glb_bytes'],images=audit['images'],
        distinct=audit['distinct_payloads'],duplicates=audit['duplicates_bytes'],faceCount=faces['landmark_vertices'],
        minFace=min(r['rms_mm'] for r in faces['pairs']),maxFace=max(r['rms_mm'] for r in faces['pairs']))
if len(sys.argv)>3:data['game']=results(sys.argv[3])
template=(src/'results.html').read_text(encoding='utf8')
assert template.count('__REPORT__')==1
result=template.replace('__REPORT__',json.dumps(data,ensure_ascii=False))
(lab/'evidence'/'Results.html').write_text(result,encoding='utf8')
print('report',list(k for k in ('editor','game') if k in data))
