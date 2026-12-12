import numpy as np,json
from scipy.ndimage import uniform_filter1d
from pathlib import Path
tasks=json.load(open('index.json',encoding='utf8'))
rows=[]
def runs(m):return np.where(np.diff(np.r_[False,m,False]))[0].reshape(-1,2)
for k,t in tasks.items():
 m,y,b,side,mp,yp,xp=np.load(k+'.npy');s=np.load('score_'+k+'.npy')
 level=uniform_filter1d(y,5)
 # Keep only natural boundaries inside low-energy regions.
 gaps=[]
 for u,v in runs(level<-41):
  if v-u<8:continue
  mid=int((u+v)//2)
  gaps.append((int(min(mid,u+19)),int(max(mid,v-18)),min(45,int(v-u)),float(level[mid])))
 cursor=0
 while cursor<len(gaps)-1:
  a=gaps[cursor][1]
  choices=[(j,g) for j,g in enumerate(gaps[cursor+1:],cursor+1) if 300<=g[0]-a<=1200]
  if not choices:cursor+=1;continue
  cursor,end=max(choices,key=lambda p:p[1][2]*.75-abs(p[1][0]-a-740)*.046-.35*p[1][3])
  z=end[0];r=s[int(np.ceil(a/100)):int(z//100)-1]
  if not len(r):r=s[max(0,round(a/100)):max(0,round(a/100))+1]
  q=s[max(0,round(a/100)):max(1,round(z/100)-2)]
  busy=np.mean(y[a:z]>-36)
  silence=max([v-u for u,v in runs(level[a:z]<-44)]+[0])
  bg=np.percentile(b[a:z],90)
  problems=[]
  lo,hi=a/100+t['a'],z/100+t['a']
  if k=='1_3' and lo<1352 and hi>1325:problems.append('donation')
  if k=='1_5' and lo<1889:problems.append('intro')
  if k=='3_2' and any(lo<v and hi>u for u,v in [(412,437),(950,972)]):problems.append('burst')
  if q.min()<.52 or np.median(q)<.63:problems.append('timbre')
  if bg>-34:problems.append('background')
  if busy<.47 or silence>105:problems.append('pause')
  if max(level[a],level[z])>-44:problems.append('edge')
  if min(a, len(y)-z)<3:problems.append('boundary')
  method='raw' if bg<-55 and max(b[a:z])<-39 else 'voice'
  rows.append(dict(id=f'{k}_{a:06}',k=k,start=lo,end=hi,a=a,z=z,dur=(z-a)/100,method=method,sim=round(float(q.min()),3),median=round(float(np.median(q)),3),bg=round(float(bg),1),busy=round(float(busy),3),flags=problems))
 group=[x for x in rows if x['k']==k]
 print(k,len(group),round(sum(x['dur'] for x in group)),sum(not x['flags'] for x in group),round(sum(x['dur'] for x in group if not x['flags'])))
Path('cuts.json').write_text(json.dumps(rows,indent=1))
