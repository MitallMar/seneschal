import csv,json,re,html
from pathlib import Path
import numpy as np,soundfile as sf
from scipy.ndimage import uniform_filter1d
from collections import Counter
tasks=json.load(open('index.json',encoding='utf8'))
rows=json.load(open('cuts.json'))
texts={x['id']:x['text'] for x in map(json.loads,open('text.jsonl',encoding='utf8'))}
assert len(rows)==len(texts)
manual={
'1_1_000718':'Громкая музыка • повторения и шипящие',
'3_1_000459':'Скороговорки • согласные на высокой скорости',
'1_2_001253':'Без музыки • протяжные гласные',
'1_7_002363':'Без музыки • интонация и тихое окончание',
'3_2_000176':'Перепад высоты • смех внутри фразы',
'3_2_095640':'Разговорная речь • длинная фраза',
'3_2_208850':'Спокойный рассказ • вдох в начале',
'3_2_240063':'Стиль • «паква-паква» и «кваролева»',
'3_2_258222':'Смех и повтор фразы • конец записи'}
folders=['before','after','candidate','reserve','control','style']
for f in folders:Path(f).mkdir(exist_ok=True)
def stamp(t):
 n=round(t*100);return f'{n//360000:02}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'
def save(p,y):
 assert np.isfinite(y).all() and abs(y).max()<1
 sf.write(p,y,44100,subtype='PCM_24')
def csvout(p,data):
 with open(p,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys());w.writeheader();w.writerows(data)
flags={'donation':'донат','intro':'заставка','burst':'перебивка','timbre':'тембр','background':'фон','pause':'пауза','edge':'граница','boundary':'край записи','alert':'эффект или чужая речь','asr':'проверить речь','water':'вода или донат','style':'манера речи','adjacent':'рядом с контролем'}
def overl(a,z,ranges):return any(a<end and z>start for start,end in ranges)
for x in rows:
 k=x['k'];i=x['id'];a=x['a']/100;z=x['z']/100
 txt=texts[i];f=x['flags']
 if k=='2_1' and a<56:f.append('water')
 if (k=='3_2' and overl(a,z,[(110,140),(648,680),(1016,1026),(1593,1621),(1789,1812),(2220,2230),(2284,2295),(2324,2348),(2354,2364),(2376,2398),(2424,2442)])) or (k=='2_2' and z>43) or (k=='1_4' and z>307):f.append('alert')
 if re.search(r'донат|спасибо за |стрим подряд|(.{1,8})\1{5}|субтит|^смех',txt,re.I) or len(txt.split())<3:f.append('asr')
 if re.search('ква[чр]|паква|квак',txt,re.I):f.append('style')
 x['split']='style' if i=='3_2_240063' else 'control' if i in manual else 'reserve' if f else 'candidate'
 x['note']=manual.get(i,'')
 x['text']=txt
for x in rows:
 if x['split']=='candidate' and any(v['k']==x['k'] and v['id'] in manual and v['end']+2>x['start'] and v['start']-2<x['end'] for v in rows):
  x['split']='reserve';x['flags'].append('adjacent')
summary=[]
for k,t in tasks.items():
 group=[x for x in rows if x['k']==k]
 m,y,b,s,*_=np.load(k+'.npy')
 quiet=(uniform_filter1d(y,10)<-48)
 loud=(y>-25)
 qgain=round(float(np.median(m[quiet]-y[quiet])),1) if quiet.any() else None
 vgain=round(float(np.median(m[loud]-y[loud])),1)
 with sf.SoundFile('raw/'+k+'.wav') as raw,sf.SoundFile('voice/'+k+'.wav') as vox:
  for x in group:
   a,z=x['a']*441,x['z']*441
   raw.seek(a);vox.seek(a)
   r=raw.read(z-a,dtype='float32').mean(1);v=vox.read(z-a,dtype='float32')
   assert len(r)==len(v)==z-a
   name=x['id']+'.wav'
   save('before/'+name,r);save('after/'+name,v)
   final=(v if x['method']=='voice' else r).copy()
   fade=np.linspace(0,1,132);final[:132]*=fade;final[-132:]*=fade[::-1]
   save(x['split']+'/'+name,final)
 result=dict(interval=k,source=t['source'],start=t['start'],end=t['end'],seconds=t['b']-t['a'],quiet_frames_s=round(quiet.sum()/100,2),quiet_drop_db=qgain,loud_drop_db=vgain)
 for field in folders[2:]:result[field]=round(sum(x['dur'] for x in group if x['split']==field),2)
 result['uncut']=round(result['seconds']-sum(result[g] for g in folders[2:]),2)
 summary.append(result)
 print(k,qgain,vgain,result['candidate'])
csvout('summary.csv',summary)
csvout('clips.csv',[dict(id=x['id'],source=tasks[x['k']]['source'],start=stamp(x['start']),end=stamp(x['end']),seconds=x['dur'],file=x['split']+'/'+x['id']+'.wav',method=x['method'],reason=', '.join(flags[g] for g in x['flags']),review=x['note'],similarity_min=x['sim'],similarity_median=x['median'],residual_p90=x['bg'],active_fraction=x['busy'],asr=x['text']) for x in rows])
for f in folders[2:]:
 g=[x for x in rows if x['split']==f]; print(f,len(g),round(sum(x['dur'] for x in g),2),Counter(x['method'] for x in g))
print('uncut',sum(x['uncut'] for x in summary))
Path('catalog.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
