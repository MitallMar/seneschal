"""Procedural brushed iron, ground steel and dyed hide for both routes."""
import numpy as np
from PIL import Image,ImageDraw
from pathlib import Path
import sys
dest=Path(sys.argv[1])
rng=np.random.default_rng(128)
for name,col,rough in [('Iron',(43,43,46),.52),('Steel',(180,182,183),.32),('Nickel',(119,113,107),.39),('Leather',(69,38,27),.73)]:
    long=name in ['Steel','Iron']
    w,h=(1024,4096) if long else (1024,1024)
    def noise(x,y):
        return np.asarray(Image.fromarray(rng.standard_normal((h//y,w//x)).astype('f')).resize((w,h),Image.Resampling.BICUBIC))
    grain=noise(1,1)
    body=noise(95,102)*.55+noise(24,22)*.35+noise(5,6)*.24
    brush=noise(1,145)*.55+noise(2,34)*.35
    cuts=Image.new('L',(w,h))
    pen=ImageDraw.Draw(cuts)
    for _ in range(h//2):
        x,y=rng.uniform(0,w),rng.uniform(0,h)
        angle=rng.normal(0,.39) if rng.random()<.78 else rng.uniform(-2,2)
        d=rng.exponential(28)
        pen.line((x,y,x+np.sin(angle)*d,y+np.cos(angle)*d),fill=int(rng.uniform(15,220)))
    wear=np.asarray(cuts)/255.
    patina=np.maximum(0,-body-.47)
    if name=='Leather':
        v=body*15+grain*7+noise(3,2)*5+wear*48
    else:
        v=body*6+grain*4+brush*(14 if name=='Steel' else 6)+wear*78
    if long:
        xx=np.abs(np.linspace(-1,1,w))
        v+=np.maximum(0,xx-.94)*520
        v-=np.exp(-abs(xx-.596)*130)*11
    rgb=np.stack([base+v-patina*delta for base,delta in zip(col,[0,6,13])],axis=2)
    Image.fromarray(rgb.clip(0,255).astype('uint8')).save(dest/(name+'.jpg'),quality=94)
    r=rough+.048*body+.035*grain-.14*wear+.045*brush
    Image.fromarray((255*r).clip(8,245).astype('uint8')).save(dest/(name+'_rough.jpg'),quality=90)
    small=Image.fromarray((255*r).clip(8,245).astype('uint8')).resize((w//2,h//2),Image.Resampling.LANCZOS)
    small.save(dest/(name+'_rough.jpg'),quality=92)
    dy,dx=np.gradient(np.asarray(small,dtype='f')/255)
    amp=2.3 if name=='Leather' else 1.15
    normal=np.stack([-dx*amp,dy*amp,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray((127.5+127.5*normal).astype('uint8')).save(dest/(name+'_normal.jpg'),quality=95,subsampling=0)
