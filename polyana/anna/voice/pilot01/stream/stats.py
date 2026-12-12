import numpy as np,soundfile as sf,json
from pathlib import Path
def db(x):return 10*np.log10(x+1e-12)
def frames(k):
 with sf.SoundFile('raw/'+k+'.wav') as f,sf.SoundFile('voice/'+k+'.wav') as g:
  assert len(f)==len(g)
  for a in range(0,len(f),44100*30):
   x=f.read(44100*30,dtype='float32').reshape(-1,441,2);m=(x[:,:,0]+x[:,:,1])*.5
   y=g.read(44100*30,dtype='float32').reshape(-1,441)
   yield np.array([db(np.mean(z**2,axis=1)) for z in [m,y,m-y,(x[:,:,0]-x[:,:,1])*.5]]+[abs(m).max(1),abs(y).max(1),abs(x).max((1,2))])
if __name__=='__main__':
 for k in json.load(open('index.json',encoding='utf8')):
  try:t=np.concatenate(list(frames(k)),1)
  except Exception as ex:print(k,ex);continue
  np.save(k+'.npy',t)
  print(k,np.percentile(t[:4],[10,50,90],axis=1).T.round().astype(int).tolist(),t[4:].max(1).round(3),round((t[1]>-42).mean(),2))
