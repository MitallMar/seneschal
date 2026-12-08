import numpy as np
from PIL import Image
W,H=512,2048    # u: around the pole (~17 cm), v: 1 m
rng=np.random.default_rng(11)
def pnoise(sx, sy, seed, power=2.0):
    r=np.random.default_rng(seed)
    w=r.standard_normal((H,W))
    fy=np.fft.fftfreq(H)[:,None]; fx=np.fft.fftfreq(W)[None,:]
    f=np.sqrt((fx*sx)**2+(fy*sy)**2)+1e-6
    s=np.real(np.fft.ifft2(np.fft.fft2(w)/f**power*(f>1e-3)))
    s=(s-s.min())/(s.max()-s.min()); return s
grain=pnoise(0.06,1.0,1,1.2)              # long streaks along v
fine=pnoise(0.15,1.0,2,0.8)
blot=pnoise(1,1,3,2.2)
cr=pnoise(0.03,1.0,4,1.0)
cracks=np.clip((cr-0.86)*14,0,1)          # thin long cracks
yy,xx=np.mgrid[0:H,0:W]
knots=np.zeros((H,W),np.float32)
for _ in range(5):
    cx,cy=rng.uniform(0,W),rng.uniform(0,H); rx,ry=rng.uniform(8,18),rng.uniform(14,30)
    dx=np.minimum(np.abs(xx-cx),W-np.abs(xx-cx)); dy=np.minimum(np.abs(yy-cy),H-np.abs(yy-cy))
    d=(dx/rx)**2+(dy/ry)**2; knots=np.maximum(knots,np.clip(1.2-d,0,1))
base=np.array([0.47,0.43,0.38])          # sRGB weathered grey-brown
lum=0.72+0.35*grain+0.15*fine+0.15*(blot-0.5)
col=base[None,None,:]*lum[...,None]
col=col*(1-0.55*cracks)[...,None]
col=col*(1-0.45*knots)[...,None]+np.array([0.30,0.22,0.15])[None,None,:]*0.0
col[...,0]+=0.04*(blot-0.5); col[...,2]-=0.03*(blot-0.5)
Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)).save('flag/T_FlagPole_D.png')
h=0.5*grain+0.25*fine-0.8*cracks+0.3*knots
gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0)
n=np.dstack([-gx*3,gy*3,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)).save('flag/T_FlagPole_N.png')
r=np.clip(0.78+0.1*(fine-0.5)+0.1*cracks-0.1*knots,0,1)
Image.fromarray((r*255).astype(np.uint8)).save('flag/T_FlagPole_R.png')
Image.fromarray((np.clip(col,0,1)*255).astype(np.uint8)).resize((256,1024)).save('pole_prev.jpg')
print('ok')
