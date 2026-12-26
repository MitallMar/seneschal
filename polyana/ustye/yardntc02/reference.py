from pathlib import Path
import numpy as np,sys,json,struct,itertools
import cv2 as cv
base=Path(sys.argv[1])/'runs'
def read(path):
 b=path.read_bytes();of,n,blob,z=struct.unpack_from('<QQQQ',b,8);j=json.loads(b[of:of+n].strip(b'\x00'))
 def chunk(id,dtype):
  a=j['views'][id]
  return np.frombuffer(b,dtype,offset=blob+a['offset'],count=a['storedSize']//np.dtype(dtype).itemsize)
 arrays=[]
 for layer in j['mlpVersions'][0]['layers']:
  w=chunk(layer['weightView'],'i1').reshape(layer['outputChannels'],layer['inputChannels']).astype(np.float32)
  bias=chunk(layer['biasView'],'<i4').astype(np.float32)
  mul=chunk(layer['scaleView'],'<f4')
  arrays.append((w,bias,mul))
 latents=[]
 for level in j['latents']:
  d=level['width']
  v=np.stack([chunk(i,'<u2').reshape(d,d) for i in level['layerViews']],axis=2)
  latents.append(((v[:,:,:,None]>>np.array([0,4,8,12]))&15).reshape(d,d,12).astype('f')*17)
 return j,arrays,latents
def evaluate(name,k,t,orders):
 j,layers,latents=read(base/k/(name+'.ntc'))
 c=j['colorMips'][t];w=c['width']
 xy=np.random.default_rng(3123).integers(0,w,size=(1152,2))
 x,y=xy.T
 v=np.zeros((len(x),48),dtype='f')
 for i in [0,1]:
  grid=latents[c['latentMip']+i]
  s=grid.shape[0]
  q=(xy+.5)*s/w-.5
  lo=np.floor(q).astype(int);delta=q-lo
  total=np.zeros((len(x),12))
  for dx,dy in itertools.product(range(2),repeat=2):
   uv=np.clip(lo+[dx,dy],0,s-1)
   total+=grid[uv[:,1],uv[:,0],:]*np.abs([1-dx,1-dy]-delta).prod(axis=1,keepdims=True)
  v[:,i*16:i*16+12]=np.floor(total-128+.00001)
 phase=xy*c['positionScale']
 for i in range(3):
  v[:,32+4*i:36+4*i]=np.trunc((((phase[:,[0,1,0,1]]+[0,0,.25,.25])*1)%1*2-1)*127.5)
  phase*=2
 v[:,44:46]=np.trunc(c['positionLod']*127.5)
 pics=[]
 for slot in ('Base','Normal','Orm'):
  path=base/k/name/(slot+'.png' if not t else 'mips/'+slot+f'.{t:02d}.png')
  if path.exists():pics.append(cv.imread(str(path))[y,x,::-1])
 ref=np.hstack(pics).astype(float)
 results=[]
 for order in orders:
  inp=v.copy()
  for i in [0,4,8,16,20,24]:inp[:,i:i+4]=v[:,np.array(order)+i]
  for step,(wgt,bias,mul) in enumerate(layers):
   inp=(inp@wgt.T+bias)*mul
   if step<3:inp=np.round(np.minimum(inp,3)*np.clip(.5+inp/3,0,1)*80)-113
  vout=np.clip(inp[:,:ref.shape[1]],0,1)*255
  results.append((round(abs(ref-vout).mean(),3),order,np.round(abs(ref-vout).mean(0),2)))
 print(k,name,t,sorted(results)[:2])
if __name__=='__main__':
 evaluate('blackiron','n8',0,list(itertools.permutations(range(4))))
 for k in ['n4','n8']:
  for t in (0,2,4,7):
   evaluate('hewn',k,t,[(0,1,2,3),(3,2,1,0)])
