import numpy as np
from scipy.ndimage import maximum_filter1d
for k in ['3_2','3_1','1_3','1_4','1_7','2_1','2_2']:
 m,y,b,s,*_=np.load(k+'.npy')
 for label,x in [('bg',b),('side',s)]:
  r=np.percentile(x.reshape(-1,50),75,1)
  print(k,label,[(round(i*.5,1),round(r[i])) for i in np.where((maximum_filter1d(r,25)==r)&(r>(-35 if label=='bg' else -42)))[0]][:75])
