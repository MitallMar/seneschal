import numpy as np,json
from scipy.ndimage import uniform_filter1d
tasks=json.load(open('index.json',encoding='utf8'))
ref=np.vstack([np.load('tmp_'+k+'.npy') for k in ['1_2','1_6','1_7']]).mean(0)
ref/=np.linalg.norm(ref)
def runs(m):
 return np.where(np.diff(np.r_[False,m,False]))[0].reshape(-1,2)
for k,t in tasks.items():
 a=np.load(k+'.npy');s=np.load('tmp_'+k+'.npy')@ref
 np.save('score_'+k,s)
 print(k,'sim',np.percentile(s,[1,5,10,25,50,80]).round(2),'quiet',[(d,len(runs(uniform_filter1d(a[1],7)<d))) for d in [-40,-45,-50]],'strong bg',[(int(i+t['a']),int(j+t['a'])) for i,j in runs(np.median(a[2].reshape(-1,100),1)>-37) if j-i>=2][:20])
 if k in ['1_3','2_1','2_2']:print('low',runs(s<.42).tolist())
 if k=='3_2':
  for j in range(0,len(s),300):print(j+300,np.percentile(s[j:j+300],[10,50,90]).round(2),np.percentile(a[2,j*100:(j+300)*100],[10,50,90]).round())
