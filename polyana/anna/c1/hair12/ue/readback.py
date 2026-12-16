import numpy as np
with open('data.bin','rb') as f:
 for i in range(5):
  n=int(np.fromfile(f,'i',1)[0])
  x=np.fromfile(f,'f',n*38*4).reshape(-1,4)
  if i==0: groups=[]
  groups.append(x)
d=np.abs(np.concatenate(groups)-np.fromfile('readback.bin','f').reshape(-1,4))*10
print(len(d),np.percentile(np.linalg.norm(d[:,:3],axis=1),[50,95,100]),d[:,3].max())
assert len(d)==3154380 and d.max()==0
