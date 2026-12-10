import cv2, numpy as np, sys
ref8k, mesh, out = sys.argv[1:4]
s, dy = 0.43, 25.5            # из боковых видов (сетка 1024 -> 512)
mm = cv2.imread(mesh, cv2.IMREAD_UNCHANGED); msk = ((mm[:,:,3] > 128)*255).astype(np.uint8)
a = cv2.imread(ref8k); A = cv2.resize(a, (2048, 2048), interpolation=cv2.INTER_AREA)
am = (np.abs(cv2.resize(A,(512,512),interpolation=cv2.INTER_AREA).astype(np.int16)-164).max(2)>18).astype(np.float32)
best=(0,0)
for dx in np.arange(0,120,0.5):
    M=np.float32([[s,0,dx],[0,s,dy]]); t=(cv2.warpAffine(msk,M,(512,512))>127).astype(np.float32)
    # только голова и шея выше плеч (строки < 330), где нет волос: лицо и шея
    r=slice(150,330); i=(t[r]*am[r]).sum(); u=((t[r]+am[r])>0).sum(); v=i/u
    if v>best[0]: best=(v,dx)
print('front: scale %.3f dx %.1f dy %.1f IoU(лицо-шея) %.3f'%(s,best[1],dy,best[0]))
k=4; M=np.float32([[s*k,0,best[1]*k],[0,s*k,dy*k]])
rw=cv2.warpAffine(mm[:,:,:3],M,(2048,2048)); mw=cv2.warpAffine(msk,M,(2048,2048))
x0,y0,w=650,650,760
fa=A[y0:y0+w,x0:x0+w]; fm=rw[y0:y0+w,x0:x0+w]
mix=cv2.addWeighted(fa,0.5,fm,0.5,0)
e=cv2.Canny(cv2.cvtColor(fm,cv2.COLOR_BGR2GRAY),40,110); ov=fa.copy(); ov[e>0]=(0,0,255)
cv2.imwrite(out, np.hstack([fa,fm,mix,ov]), [cv2.IMWRITE_JPEG_QUALITY,88])
