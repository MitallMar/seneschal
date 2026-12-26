"""Validate the public result and prepare the local review index from measured poses."""
from pathlib import Path
import math,json,hashlib
import numpy as np
root=Path(__file__).resolve().parents[1]
def read(n):return json.loads((root/n).read_text(encoding='utf-8-sig'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rev='review/'
proof=read('v02/protection.json')
assert proof['sha256']==digest(root/'v02/Hound.glb')==digest(root/'40-stage/Stand/Hound/Hound.glb')
assert digest(root/'v02/motion.json')==proof['sidecar']==digest(root/'40-stage/Stand/Hound/motion.json')
native=read('review/native.json')
assert native['sha256']==digest(root/'v02/Hound.blend')
a=read('50-trials/Original/ground.json')
b=read('50-trials/Hound02/ground.json')
assert a['passed'] and b['passed'] and len(b['joins'])==457
assert all(a['data'][k]==b['data'][k] for k in proof['unchanged'])
cards=read('40-stage/Stand/cases.json')
cross=read(rev+'cross.json')
survey=read(rev+'survey02.json')
chest=read(rev+'chest02.json')
brief={'version':proof['sha256'],'donor':proof['control'],'selected':proof['reference'],'motion':proof['sidecar'],
       'sampling':dict(hz=240,poses=b['samples'],joins=len(b['joins'])), 'native':native,
       'protected':proof['unchanged'],'jumps':{},'older':{},'media':{}}
for d in cards:
    k=d['id']
    d['pictures']=[]
    if k in chest:
        arm={}
        for part,old in chest[k]['Original'].items():
            new=chest[k]['Hound'][part]
            assert len(new)==len(old) and len(new)>100
            assert not any(y and not x for x,y in zip(old,new))
            arm[part]=[sum(i>0 for i in old),sum(i>0 for i in new)]
        before=sum(len(v) for v in cross['Original'][k].values())
        after=sum(len(v) for v in cross['Hound02'][k].values())
        assert before>0 and after==0
        data=brief['jumps'][k]=dict(contacts=arm,before=before,after=after,
            slip_mm=b['data'][k]['lock_mm'],floor_mm=b['data'][k]['min_y_mm'],
            tip_mm=max(s['transfer']['delta_mm'][-1] for s in survey[k].values()),
            apex={s:[item['transfer']['original'][1],item['transfer']['current'][1]] for s,item in survey[k].items()})
        assert data['tip_mm']<1 and all(abs(v[1]-12.)<.1 for v in data['apex'].values())
        d['pictures']=[['Вся фигура','50-trials/proof/'+k+'.jpg'],['Запястья','50-trials/proof/'+k+'_paws.jpg'],['Сбоку','50-trials/proof/'+k+'_side.jpg']]
        d['transfer']=data
    else:
        brief['older'][k]={key:d[key] for key in ('code','frames','cross','score','smallest')}
        for index,(frame,side,reason) in enumerate(d['samples']):
            file='50-trials/proof/'+k+'_'+str(index)+'.jpg'
            if k=='fall':file='50-trials/extra/fall-45.jpg'
            d['pictures'].append([{'shape':'Изгиб','cross':'Пересечение','ratio':'Сжатие'}[reason],file])
    for _,f in d['pictures']:assert (root/f).is_file()
for label in ['jumps','audit']:
    movie=read(rev+label+'-video.json')
    for f in movie['outputs']:
        assert digest(root/f['path'])==f['sha256']
        assert f['max_mean_error']<6 and int(f['video']['nb_frames'])==movie['frames']
    brief['media'][label]=movie['outputs']
    for cut in movie['cuts']:
        d=next(x for x in cards if x['id']==cut['id'])
        d['cut']=cut
        d['movie']=label
assert len(brief['older'])==27 and len(brief['jumps'])==6 and len(cards)==33
assert sum(d['code'] in ('both','bend') for d in cards)==8
assert sum(d['code'] in ('both','skin') for d in cards)==7
payload=json.dumps(cards,ensure_ascii=False,separators=(',',':'))
(root/'review/cards.json').write_text(payload,encoding='utf8')
(root/'v02/checks.json').write_text(json.dumps(brief,ensure_ascii=False,indent=2),encoding='utf8')
if (root/'source/viewer.html').is_file():
    page=(root/'source/viewer.html').read_text(encoding='utf-8-sig')
    assert page.count('/*CASES*/')==1
    (root/'index.html').write_text(page.replace('/*CASES*/',payload),encoding='utf8')
print('PASS',len(cards),'actions',sum(d['before'] for d in brief['jumps'].values()),'paw samples with crossings before')
