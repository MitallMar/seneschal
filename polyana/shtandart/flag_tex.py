import io, sys, numpy as np, cairosvg
from PIL import Image, ImageFilter
rng=np.random.default_rng(7)
W,H=3072,2048            # 150 x 100 cm  -> 20.48 px/cm
PXCM=W/150.0
svg=open(sys.argv[1],'rb').read()
# --- logo mask
LH=int(H*0.70); LW=int(LH*2341.92/3607.47)
png=cairosvg.svg2png(bytestring=svg, output_width=LW, output_height=LH)
lg=np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))[:,:,3].astype(np.float32)/255
logo=np.zeros((H,W),np.float32)
ox=(W-LW)//2+int(4*PXCM); oy=(H-LH)//2
logo[oy:oy+LH, ox:ox+LW]=lg
def blur(a,r): return np.asarray(Image.fromarray((np.clip(a,0,1)*65535).astype(np.uint16)).filter(ImageFilter.GaussianBlur(r)),np.float32)/65535 if False else np.asarray(Image.fromarray(np.clip(a*255,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),np.float32)/255
def noise(scale, oct=4, seed=0):
    r=np.random.default_rng(seed); out=np.zeros((H,W),np.float32); amp=1; tot=0
    for o in range(oct):
        s=max(2,int(scale/(2**o)))
        g=r.random((H//s+2, W//s+2)).astype(np.float32)
        im=Image.fromarray((g*255).astype(np.uint8)).resize((W+s,H+s),Image.BICUBIC)
        out+=amp*(np.asarray(im,np.float32)[:H,:W]/255); tot+=amp; amp*=0.5
    return out/tot
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
u=xx/W; v=yy/H                 # v=0 top
# --- weave: plain weave, ~2.2 px thread (coarse homespun linen)
P=4.4
wx=np.sin(xx/P*np.pi); wy=np.sin(yy/P*np.pi)
slub_x=noise(3*W/150*8,3,1)    # thickness variation streaks
row=np.asarray(Image.fromarray((rng.random((H,1))*255).astype(np.uint8)).resize((W,H),Image.NEAREST),np.float32)/255
col=np.asarray(Image.fromarray((rng.random((1,W))*255).astype(np.uint8)).resize((W,H),Image.NEAREST),np.float32)/255
row=np.asarray(Image.fromarray((row*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur((0,1))),np.float32)/255 if False else row
checker=np.sign(wx*wy)
warp=0.5+0.5*np.abs(wy)*(checker>0); weft=0.5+0.5*np.abs(wx)*(checker<=0)
weave_h=np.maximum(warp,weft)            # 0.5..1
thread_var=0.85+0.3*(0.6*row+0.4*col-0.5)
# --- base linen colour (sRGB), natural, slightly greyed
base=np.array([196,184,156],np.float32)/255
blot=noise(260,4,2)-0.5                    # large blotches
fade_top=np.clip(1-v*1.6,0,1)*0.06          # sun-faded top
dirt=np.clip((v-0.55)/0.45,0,1)**1.5*0.22 + np.clip((u-0.75)/0.25,0,1)**2*0.12
dirt*= (0.6+0.8*noise(120,4,3))
lum=(0.82+0.18*weave_h)*thread_var*(1+0.10*blot)+fade_top-dirt
lum=np.clip(lum,0.35,1.25)
rgb=base[None,None,:]*lum[...,None]
rgb[...,2]*= (1-0.25*dirt)                 # dirt is warm
# --- hems top/bottom (1.6 cm) + stitch line, hoist sleeve band (4 cm)
hem=1.6*PXCM
in_hem=((yy<hem)|(yy>H-hem)).astype(np.float32)
sleeve=(xx<4*PXCM).astype(np.float32)
rgb*= (1-0.07*np.maximum(in_hem,sleeve))[...,None]
st_y=np.minimum(np.abs(yy-hem), np.abs(yy-(H-hem)))
st_x=np.abs(xx-4*PXCM)
stitch_line=np.maximum((st_y<2.2)&(np.mod(xx,0.9*PXCM)<0.55*PXCM), (st_x<2.2)&(np.mod(yy,0.9*PXCM)<0.55*PXCM)).astype(np.float32)
rgb*= (1-0.28*stitch_line)[...,None]
# --- logo: dark slate paint soaked in, slightly bled, worn
ink=np.array([61,72,82],np.float32)/255
lb=blur(logo,1.4)
wear=np.clip((noise(40,4,5)-0.62)*6,0,1)*0.35 + np.clip((noise(8,2,6)-0.72)*5,0,1)*0.25
cov=np.clip(lb*(0.96-wear)*(0.85+0.15*weave_h),0,1)
inkc=ink[None,None,:]*(0.9+0.2*thread_var)[...,None]*(1+0.12*blot)[...,None]
rgb=rgb*(1-cov[...,None])+inkc*cov[...,None]
Image.fromarray((np.clip(rgb,0,1)*255).astype(np.uint8)).save('flag/T_Flag_Klejmo_D.png')
# --- alpha: frayed fly edge + a couple of small holes
d_fly=(W-xx)/PXCM                          # cm from fly edge
fray=noise(6,2,8)*1.4+ (np.sin(yy/1.1)*0.5+0.5)*0.5
alpha=(d_fly>fray*0.9).astype(np.float32)
holes=noise(30,3,9)
alpha*= ~((holes>0.80)&(u>0.6)&(v>0.55))
Image.fromarray((alpha*255).astype(np.uint8)).save('flag/T_Flag_Klejmo_A.png')
# --- normal from height
h=weave_h*0.6+0.4*in_hem+0.25*sleeve-0.3*stitch_line+0.15*cov
gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0)
k=1.6
n=np.dstack([-gx*k,gy*k,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)).save('flag/T_Flag_Klejmo_N.png')
# --- roughness
r=np.clip(0.88-0.12*cov+0.04*(noise(50,3,10)-0.5),0,1)
Image.fromarray((r*255).astype(np.uint8)).save('flag/T_Flag_Klejmo_R.png')
# preview
Image.fromarray((np.clip(rgb,0,1)*255).astype(np.uint8)).resize((1200,800),Image.LANCZOS).save('flag/preview_flag.jpg',quality=90)
print('ok', LW, LH)
