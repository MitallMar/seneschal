import io, sys, math, numpy as np, cairosvg
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage import measure
W,H=4096,2731; PXCM=W/150.0; PXMM=PXCM/10
svg=open(sys.argv[1],'rb').read()
LH=int(H*0.70); LW=int(LH*2341.92/3607.47)
png=cairosvg.svg2png(bytestring=svg, output_width=LW, output_height=LH)
lg=np.asarray(Image.open(io.BytesIO(png)).convert('RGBA'))[:,:,3].astype(np.float32)/255
mask=np.zeros((H,W),np.float32); ox=(W-LW)//2+int(4*PXCM); oy=(H-LH)//2
mask[oy:oy+LH, ox:ox+LW]=lg
M=mask>0.5
rng=np.random.default_rng(5)
def smooth(a,r): return ndi.gaussian_filter(a.astype(np.float32),r)
def fnoise(shape,sx,sy,seed,pw=1.5):
    r=np.random.default_rng(seed); w=r.standard_normal(shape)
    fy=np.fft.fftfreq(shape[0])[:,None]; fx=np.fft.fftfreq(shape[1])[None,:]
    f=np.sqrt((fx*sx)**2+(fy*sy)**2)+1e-6
    s=np.real(np.fft.ifft2(np.fft.fft2(w)/f**pw*(f>1e-3))); return (s-s.min())/(s.max()-s.min())
# ---------- regions
dist_in=ndi.distance_transform_edt(M)            # px to edge, inside
OUT_W=2.4*PXMM
band=M&(dist_in<=OUT_W)
fill=M&(dist_in>OUT_W*0.55)                         # satin slightly under the outline
# ---------- satin / tatami fill via rotated frame
ANG=58.0                                            # stitch direction, degrees from horizontal
SP=1.15*PXMM                                        # thread spacing
crop=(slice(oy-40,oy+LH+40), slice(ox-40,ox+LW+40))
F=fill[crop].astype(np.uint8)*255
rot=-(90-ANG)                                       # make stitch direction vertical
Fr=np.asarray(Image.fromarray(F).rotate(rot,resample=Image.NEAREST,expand=True))>127
hr,wr=Fr.shape
T=np.zeros((hr,wr),np.float32); TID=np.zeros((hr,wr),np.float32)
LONG=7.5*PXMM; SEG=4.2*PXMM
for x in range(wr):
    col=Fr[:,x]
    if not col.any(): continue
    d=np.diff(np.concatenate([[0],col.astype(np.int8),[0]]))
    st=np.where(d==1)[0]; en=np.where(d==-1)[0]
    for a,b in zip(st,en):
        L=b-a; ys=np.arange(a,b)
        if L<=LONG:
            T[a:b]=0; T[ys,x]=(ys-a+0.5)/L; TID[ys,x]=rng.random()
        else:
            off=((x//max(1,int(SP)))%3)*SEG/3.0
            pos=(ys-a)+off; k=np.floor(pos/SEG); t=(pos-k*SEG)/SEG
            T[ys,x]=t; TID[ys,x]=np.mod(k*0.618+x*0.0137,1.0)
xs=np.arange(wr)[None,:].astype(np.float32)
prof=np.maximum(np.sin(np.pi*np.mod(xs/SP,1.0)),0)**0.7             # rounded thread across
h_r=Fr*(prof*(0.55+0.45*np.sin(np.pi*np.clip(T,0,1))))
id_r=Fr*(np.floor(xs/SP)*0.137%1.0*0.6+TID*0.4)
def unrot(a):
    im=Image.fromarray(a.astype(np.float32),mode='F').rotate(-rot,resample=Image.BILINEAR,expand=True)
    A=np.asarray(im); ch,cw=F.shape; y0=(A.shape[0]-ch)//2; x0=(A.shape[1]-cw)//2
    return A[y0:y0+ch,x0:x0+cw]
h_fill=np.zeros((H,W),np.float32); id_fill=np.zeros((H,W),np.float32)
h_fill[crop]=unrot(h_r); id_fill[crop]=unrot(id_r)
h_fill*=fill
# ---------- stem-stitch outline along contours
cs=measure.find_contours(mask,0.5)
pts=[];arc=[];
for c in cs:
    if len(c)<20: continue
    seg=np.sqrt((np.diff(c,axis=0)**2).sum(1)); s=np.concatenate([[0],np.cumsum(seg)])
    pts.append(c); arc.append(s+rng.uniform(0,50))
P=np.concatenate(pts); S=np.concatenate(arc)
tree=cKDTree(P)
by,bx=np.nonzero(band)
dd,ii=tree.query(np.stack([by,bx],1))
s_here=S[ii]; n_here=dist_in[by,bx]/OUT_W            # 0 edge .. 1 inner
STL=3.0*PXMM; SLANT=1.1
ph=(s_here + n_here*OUT_W*SLANT)/STL
fr=np.mod(ph,1.0)
cord=np.maximum(np.sin(np.pi*fr),0)**0.6*(0.75+0.25*np.sin(np.pi*n_here))
h_band=np.zeros((H,W),np.float32); h_band[by,bx]=cord*1.15
id_band=np.zeros((H,W),np.float32); id_band[by,bx]=np.mod(np.floor(ph)*0.381,1.0)
h_emb=np.maximum(h_fill,h_band)
cov=np.clip(smooth(M.astype(np.float32),0.7),0,1)
tid=np.where(band,id_band,id_fill)
# ---------- hem running stitch + sleeve stitch (undyed thread)
hem=1.6*PXCM; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def running(dist_line, along, w=0.9*PXMM, L=4.0*PXMM, gap=2.2*PXMM):
    on=(np.abs(dist_line)<w)&(np.mod(along,L+gap)<L)
    t=np.mod(along,L+gap)/L
    return on*np.maximum(np.sin(np.pi*np.clip(t,0,1)),0)**0.5*np.cos(np.clip(dist_line/w,-1,1)*np.pi/2)
hs=np.maximum(running(yy-hem,xx),running(yy-(H-hem),xx+7))
hs=np.maximum(hs,running(xx-4*PXCM,yy+3))
hs*= (xx>2.0*PXMM)
# ---------- colours
ink=np.array([61,72,82],np.float32)/255
fib=fnoise((H,W),0.3,1.0,21,1.0)
tcol=ink[None,None,:]*(0.86+0.22*tid[...,None])*(0.78+0.4*h_emb[...,None])*(0.94+0.12*fib[...,None])
hemcol=np.array([150,138,112],np.float32)/255
rgb=np.where((hs>0.05)[...,None],hemcol[None,None,:]*(0.8+0.3*hs[...,None]),tcol)
alpha=np.maximum(cov*np.clip(0.35+h_emb*1.6,0,1)*0+cov, np.clip(hs*1.6,0,1))
# small wear: a few broken/fuzzed spots in the embroidery
wear=np.clip((fnoise((H,W),1,1,33,2.0)-0.83)*8,0,1)*M
alpha*= (1-0.6*wear)
Image.fromarray(np.dstack([np.clip(rgb,0,1)*255,np.clip(alpha,0,1)*255]).astype(np.uint8),'RGBA').save('flag/T_Flag_Emb_D.png')
# ---------- height -> normal (embroidery + hem stitches + hem folds + puckering)
hemfold=((yy<hem)|(yy>H-hem)|(xx<4*PXCM)).astype(np.float32)
pucker=smooth(M.astype(np.float32),6*PXMM)*0.25
hgt=h_emb*0.9*(1-0.6*wear)+hs*0.5+smooth(hemfold,0.6*PXMM)*0.35+pucker
gx=ndi.sobel(hgt,1)/8; gy=ndi.sobel(hgt,0)/8
k=2.2
n=np.dstack([-gx*k,gy*k,np.ones_like(hgt)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8)).save('flag/T_Flag_Emb_N.png')
# ---------- roughness of thread (wool, crowns a bit smoother)
r=np.clip(0.82-0.22*h_emb,0,1)
Image.fromarray((r*255).astype(np.uint8)).save('flag/T_Flag_Emb_R.png')
# ---------- wear/dirt multiplier for the whole cloth (stored /1.1)
u=xx/W; v=yy/H
blot=fnoise((H//4,W//4),1,1,41,2.2); blot=np.asarray(Image.fromarray(blot.astype(np.float32),mode='F').resize((W,H),Image.BILINEAR))
dirt=np.clip((v-0.55)/0.45,0,1)**1.5*0.22+np.clip((u-0.75)/0.25,0,1)**2*0.12
dirt*= (0.6+0.8*blot)
fade=np.clip(1-v*1.6,0,1)*0.06
ao=smooth(M.astype(np.float32),1.2*PXMM)*(1-M)*0.35   # shadow at embroidery edge on cloth
mult=np.clip((1+fade-dirt+0.08*(blot-0.5))*(1-ao),0,1.1)/1.1
Image.fromarray((mult*255).astype(np.uint8)).save('flag/T_Flag_Wear.png')
# preview: composite on a plain cream cloth
base=np.array([0.80,0.74,0.62])[None,None,:]*mult[...,None]*1.1
comp=base*(1-alpha[...,None])+rgb*alpha[...,None]
light=np.clip(0.75+0.5*(n[...,0]*-0.4+n[...,1]*0.5+n[...,2]*0.6),0,1.3)
comp=np.clip(comp*light[...,None],0,1)
im=Image.fromarray((comp*255).astype(np.uint8))
im.resize((1200,800),Image.LANCZOS).save('emb_prev_full.jpg',quality=90)
im.crop((int(W*0.47),int(H*0.30),int(W*0.47)+900,int(H*0.30)+600)).save('emb_prev_zoom.jpg',quality=92)
print('ok', W,H)
