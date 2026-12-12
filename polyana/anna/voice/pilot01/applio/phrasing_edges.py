from soft_stats import *
from scipy.interpolate import PchipInterpolator
d=base/'phrasing'
x=read('softness/both')
t=np.arange(len(x))/sr
nodes=[(0,-17),(.038,-13),(.05,-8),(.076,-4.8),(.13,-2.8),(.22,-.9),(.33,0),
 (4.08,0),(4.19,-.7),(4.27,-1.7),(4.33,-3.6),(4.38,-1.4),(4.45,0),(4.52,-2.7),(4.55,-4.4),(4.61,-2.6),(4.70,-.8),(4.78,0),
 (7.77,0),(7.91,-1.3),(7.986,-3),(8.05,0),(8.21,0),(8.279,-3.7),(8.32,-2.5),(8.43,0),
 (12.952,0),(13.07,-.4),(13.139,-1.6),(13.18,-3.5),(13.235,-.7),(13.27,0),(13.353,-1.6),(13.40,-1.1),(13.44,-1.8),(13.49,-4),(13.514,-16)]
env=PchipInterpolator(*zip(*nodes))(t)
json.dump(nodes,open(d/'envelope.json','w'))
for k,factor in [('base',0),('light',.65),('gentle',1.25)]:
 y=x*10**(env*factor/20)
 sf.write(d/(k+'.wav'),y,sr,subtype='PCM_24')
 print(k,len(y)/sr,db((y*y).mean()),np.max(abs(y)))
 assert np.allclose(x[t>.36][:(3*sr)],y[t>.36][:(3*sr)])
for group,start,end in [('onsets',0,4.49),('ends',10.395,13.514)]:
 parts=[]
 for k in ['base','light','gentle']:
  y=read('phrasing/'+k)[round(start*sr):round(end*sr)].copy()
  if start:y[:240]*=np.linspace(0,1,240)
  y[-240:]*=np.linspace(1,0,240)
  parts+=[y,np.zeros(18000)]
 sf.write(d/(group+'.wav'),np.concatenate(parts[:-1]),sr,subtype='PCM_24')
