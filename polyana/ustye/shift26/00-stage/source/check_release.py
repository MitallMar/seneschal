from pathlib import Path
import csv,hashlib,struct,json,sys,re
from urllib.parse import unquote
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parents[2]
stage=root/'00-stage';rev=root/'90-review'
def read(p):return p.read_text(encoding='utf-8-sig')
def checked(name):
    p=(root/name).resolve()
    assert p.is_relative_to(root) and p.is_file() and p.stat().st_size>0,str(p)
    return p
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
seen={}
with (rev/'ART-I-RIGHTS.csv').open(encoding='utf-8-sig') as h:
    entries=list(csv.DictReader(h,delimiter=';'))
for row in entries:
    path=row['Файл и версия']
    if not path:
        assert row['Статус'] in ('Отложено','Только два эскиза','Архив вместо новой модели')
        continue
    f,_,fragment=path.partition('#')
    p=checked(f)
    if fragment:
        b=p.read_bytes()
        n,=struct.unpack_from('<I',b,12)
        doc=json.loads(b[20:20+n])
        img=doc['images'][int(fragment.split('/')[-1])]
        v=doc['bufferViews'][img['bufferView']]
        start=28+n+v.get('byteOffset',0)
        actual=hashlib.sha256(b[start:start+v['byteLength']]).hexdigest()
    else:actual=sha(p)
    assert row['SHA256']==actual,path
    checked(row['Локальное доказательство'])
    if row['Статус']=='Отклонено':assert 'Вне поставки' in row['ИИ в поставке']
    seen[row['Код']]=actual
assert len(seen)==sum(bool(x['Файл и версия']) for x in entries)
assert len({x['Код'] for x in entries})==len(entries)
for code,filename in [('K01-MODEL','K01_v01'),('M3-MODEL','M3_v01'),('M4-MODEL','M4_v02'),('M5-MODEL','M5_v01'),('M6-MODEL','M6_v01'),('F03-GLB','F03_v01_ink'),('F05-GLB','F05_v01')]:
    p=checked('00-stage/Stand01/animals/'+filename+'.glb')
    assert sha(p)==seen[code]
excluded={v for k,v in seen.items() if k.startswith('T4-') or k.endswith('-PIX')}
for p in (stage/'Stand01/animals').glob('*'):
    if p.suffix in ('.glb','.png'):assert sha(p) not in excluded,p
for m in ('Stand01-Fresh-import','Stand01-Fresh-smoke','Stand01-Motion-check','Stand01-Controls-check','Stand01-Controls-shoot'):
    assert not read(stage/f'logs/{m}.err').strip(),m
assert 'SUMMARY failed=0' in read(stage/'logs/Stand01-Motion-check.out')
assert 'PASS controls 82' in read(stage/'logs/Stand01-Controls-shoot.out')
plate=list(csv.reader(read(rev/'measurements.csv').splitlines(),delimiter=';'))
assert len(plate)==21
assert len({r[-1] for r in plate[1:]})==20
assert {r[0] for r in plate[1:]}=={'height','M1','M2','M3','M4','M5','M6'}
assert all(r[-1] in seen.values() for r in plate[1:])
assert sha(stage/'frames/post03/post_service.png')==sha(stage/'frames/post03/post_restored.png')
for page in ('index.html','ambush.html','workshop.html'):
    doc=BeautifulSoup(read(checked(page)),'html.parser')
    for el in doc.select('[href],[src],[poster]'):
        for what in ('href','src','poster'):
            field=el.get(what)
            if field and not field.startswith('#'):
                assert not field.startswith(('https:','//','http:')),field
                checked(unquote(field.split('#')[0]))
for file in [rev/'RIGHTS.md',rev/'RESULT.md']:
    if file.exists():
        for dest in re.findall(r'\]\(([^)]+)\)',read(file)):
            if not dest.startswith('https:'):checked((file.parent/dest.split('#')[0]).resolve())
stats={'rows':len(entries),'hashes':len(seen),'deferred':len(entries)-len(seen),'families':6,'variants':19,'excluded_hashes':len(excluded),'controls':82}
(rev/'validation.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
print(stats)
