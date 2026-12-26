"""Find the submitted crop in the published comparison. No sources are changed."""
from pathlib import Path
import cv2 as cv,numpy as np,json
cv.setNumThreads(3)
root=Path(__file__).parents[1]
turn=root.parents[1]/'art/HoundTurn01'
src=cv.imdecode(np.fromfile(root/'review/crop.png',np.uint8),0)
sift=cv.SIFT_create(nfeatures=370,contrastThreshold=.015)
matches=cv.BFMatcher()
def desc(a):
 p,d=sift.detectAndCompute(a,None)
 return np.float32([q.pt for q in p]),d
def search(ids,ratio):
 cap=cv.VideoCapture(str(turn/'Гончая — развороты.mp4'))
 assert cap.isOpened()
 x,d=desc(cv.resize(src,None,fx=ratio,fy=ratio,interpolation=cv.INTER_AREA))
 result=[]
 for i in range(max(ids)+1):
  assert cap.grab()
  if i not in ids:continue
  ok,rgb=cap.retrieve()
  a=cv.cvtColor(rgb,cv.COLOR_BGR2GRAY)
  for side in range(2):
   g=a[116:1000,side*960:(side+1)*960]
   if ratio<1:g=cv.resize(g,None,fx=ratio,fy=ratio,interpolation=cv.INTER_AREA)
   y,e=desc(g)
   if e is None:continue
   pairs=[(p.queryIdx,p.trainIdx) for p,q in matches.knnMatch(d,e,k=2) if p.distance<.79*q.distance]
   if len(pairs)<4:continue
   u,v=np.int32(pairs).T
   m,good=cv.estimateAffinePartial2D(x[u],y[v],ransacReprojThreshold=2.)
   if m is None or abs(m[0,1])>.06 or m[0,0]<.16:continue
   result.append([int(good.sum()),i,side,m.tolist()])
 cap.release()
 return sorted(result,reverse=True)
a=search(set(range(0,2010,5)),.47)
assert a
b=search({j for _,i,_,_ in a[:6] for j in range(max(0,i-5),min(i+6,2010))},1.)
(root/'review/match.json').write_text(json.dumps(b[:15],indent=2))
print(src.shape,[(n,i,s,round(m[0][0],3)) for n,i,s,m in b[:4]])
