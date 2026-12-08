import io, sys, math, numpy as np, cairosvg
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage import measure
TOT_W,TOT_H,FR=86.0,118.0,8.0          # cm: whole cloth incl. fringe band; fabric 70x110
H=4096; S=H/TOT_H; W=int(round(TOT_W*S)); MM=S/10
rng=np.random.default_rng(3)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
fx=xx/S-FR; ft=yy/S                    # fabric coords: fx 0..70 (left->right), ft 0..110 from top
def sm(a,r): return ndi.gaussian_filter(a.astype(np.float32),r)
def fnoise(shape,sx,sy,seed,pw=1.5):
    r=np.random.default_rng(seed); w=r.standard_normal(shape)
    fy=np.fft.fftfreq(shape[0])[:,None]; fxx=np.fft.fftfreq(shape[1])[None,:]
    f=np.sqrt((fxx*sx)**2+(fy*sy)**2)+1e-6
    s=np.real(np.fft.ifft2(np.fft.fft2(w)/f**pw*(f>1e-3))); return ((s-s.min())/(s.max()-s.min())).astype(np.float32)
N1=fnoise((H,W),1,1,1,1.6)
# ---------------- fabric mask with slightly ragged edge
edge_j=(fnoise((H,W),1,1,2,1.2)-0.5)*0.35
fab=(fx>0+edge_j)&(fx<70-edge_j)&(ft>0)&(ft<110-edge_j)
# ---------------- layers
col=np.zeros((H,W,3),np.float32); cov=np.zeros((H,W),np.float32); appl=np.zeros((H,W),np.float32)
hgt=np.zeros((H,W),np.float32); rough=np.full((H,W),0.8,np.float32)
def put(mask_f, color, h=None, r=None, a=None):
    m=np.clip(mask_f,0,1)
    global col,cov,hgt,rough,appl
    c=np.asarray(color,np.float32)
    if c.ndim==1: c=c[None,None,:]
    col=col*(1-m[...,None])+c*m[...,None]
    cov=np.maximum(cov,m)
    if h is not None: hgt=np.maximum(hgt,h*(m>0.01))
    if r is not None: rough=rough*(1-m)+r*m
    if a is not None: appl=appl*(1-m)+a*m
srgb=lambda *c: np.array(c,np.float32)/255
# ---------------- shield (applique), heater shape
SX0,SX1,ST0,SH=15.0,55.0,40.0,50.0
cx=(SX0+SX1)/2; hw0=(SX1-SX0)/2
t=(ft-ST0)/SH
hw=np.where(t<0.36,hw0,hw0*np.clip(1-((t-0.36)/0.64)**1.9,0,1)**0.55)
shield=(t>=0)&(t<=1)&(np.abs(fx-cx)<=hw)
d_in=ndi.distance_transform_edt(shield)/MM          # mm inside
# stripes at 60 deg (lines run from upper-left down to lower-right), 5 bands B G B G B
ang=math.radians(60); n=np.array([-math.sin(ang), math.cos(ang)])   # normal in (x right, y down)
p=fx*n[0]+ft*n[1]
pv=p[shield]; pmin,pmax=pv.min(),pv.max()
band=np.clip(np.floor((p-pmin)/(pmax-pmin)*5),0,4)
bord=srgb(104,20,34); gold=srgb(190,144,56)
dye=0.9+0.2*fnoise((H,W),1,1,7,2.0)
sc=np.where((band%2==0)[...,None],bord[None,None,:],gold[None,None,:])*dye[...,None]
# seams between stripes: narrow darker groove + stitches
bpos=(p-pmin)/(pmax-pmin)*5; dseam=np.abs(bpos-np.round(bpos))*(pmax-pmin)/5*10   # mm to nearest boundary
seam=shield&(dseam<1.2)&(np.round(bpos)>0)&(np.round(bpos)<5)
sc=sc*(1-0.35*np.clip(1-dseam/1.2,0,1)*shield)[...,None]
put(shield.astype(np.float32)*np.clip(d_in*2,0,1), sc, h=np.clip(d_in/2.5,0,1)*0.35, r=0.85, a=1.0)
# seam stitches (natural thread) along stripe boundaries
q=fx*math.cos(ang)+ft*math.sin(ang)                 # coord along stripe lines (cm)
st_on=seam&(np.mod(q*10,4.0)<2.6)&(dseam<0.55)
put(st_on.astype(np.float32), srgb(206,190,150), h=0.6, r=0.7, a=0.0)
# ---------------- twisted cord around shield (stem stitch look), natural thread
cs=[c for c in measure.find_contours(shield.astype(np.float32),0.5) if len(c)>50]
P=np.concatenate(cs); seg=np.sqrt((np.diff(cs[0],axis=0)**2).sum(1)) if len(cs)==1 else None
Sarc=np.concatenate([np.concatenate([[0],np.cumsum(np.sqrt((np.diff(c,axis=0)**2).sum(1)))]) for c in cs])
tree=cKDTree(P)
d_out=ndi.distance_transform_edt(~shield)/MM
cord_w=4.5
cband=((d_in<cord_w*0.55)&shield)|((d_out<cord_w*0.45)&~shield)
by,bx=np.nonzero(cband)
dd,ii=tree.query(np.stack([by,bx],1))
off=np.where(shield[by,bx], -d_in[by,bx], d_out[by,bx])     # mm across, -inner..+outer
ph=(Sarc[ii]/MM + (off+cord_w/2)*1.2)/3.2
cord=np.maximum(np.sin(np.pi*np.mod(ph,1.0)),0)**0.6*np.cos(np.clip(off/(cord_w/2),-1,1)*np.pi/2)**0.5
cm=np.zeros((H,W),np.float32); cm[by,bx]=1.0; ch=np.zeros((H,W),np.float32); ch[by,bx]=cord
cc=srgb(214,196,150)[None,None,:]*(0.7+0.45*ch[...,None])
put(sm(cm,0.6)*cm, cc, h=ch*1.2, r=0.7, a=0.0)
# ---------------- logo embroidery above shield (satin + stem outline), dark slate
svg=open(sys.argv[1],'rb').read()
LHc=22.0; LWc=LHc*2341.92/3607.47
LH=int(LHc*S); LW=int(LWc*S)
lg=np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg,output_width=LW,output_height=LH))).convert('RGBA'))[:,:,3].astype(np.float32)/255
lm=np.zeros((H,W),np.float32); ox=int((FR+35-LWc/2)*S); oy=int(10.5*S); lm[oy:oy+LH,ox:ox+LW]=lg
M=lm>0.5
din=ndi.distance_transform_edt(M)/MM
OUT_W=2.0
lband=M&(din<=OUT_W); lfill=M&(din>OUT_W*0.55)
# satin at 58 deg via rotated frame
crop=(slice(oy-30,oy+LH+30),slice(ox-30,ox+LW+30))
Fm=(lfill[crop]*255).astype(np.uint8); ANG=58.0; rot=-(90-ANG)
Fr=np.asarray(Image.fromarray(Fm).rotate(rot,resample=Image.NEAREST,expand=True))>127
hr,wr=Fr.shape; T=np.zeros((hr,wr),np.float32); SP=1.1*MM; LONG=7.0*MM; SEG=4.0*MM
for x in range(wr):
    c=Fr[:,x]
    if not c.any(): continue
    d=np.diff(np.concatenate([[0],c.astype(np.int8),[0]])); st=np.where(d==1)[0]; en=np.where(d==-1)[0]
    for a,b in zip(st,en):
        L=b-a; ys=np.arange(a,b)
        if L<=LONG: T[ys,x]=(ys-a+0.5)/L
        else:
            o=((x//max(1,int(SP)))%3)*SEG/3; pos=(ys-a)+o; T[ys,x]=np.mod(pos,SEG)/SEG
xs=np.arange(wr)[None,:].astype(np.float32)
prof=np.maximum(np.sin(np.pi*np.mod(xs/SP,1.0)),0)**0.7
hr_=Fr*prof*(0.55+0.45*np.maximum(np.sin(np.pi*np.clip(T,0,1)),0))
def unrot(a,ref):
    A=np.asarray(Image.fromarray(a.astype(np.float32),mode='F').rotate(-rot,resample=Image.BILINEAR,expand=True))
    ch_,cw_=ref.shape; y0=(A.shape[0]-ch_)//2; x0=(A.shape[1]-cw_)//2; return A[y0:y0+ch_,x0:x0+cw_]
hl=np.zeros((H,W),np.float32); hl[crop]=unrot(hr_,Fm); hl*=lfill
cs2=[c for c in measure.find_contours(lm,0.5) if len(c)>20]
P2=np.concatenate(cs2); S2=np.concatenate([np.concatenate([[0],np.cumsum(np.sqrt((np.diff(c,axis=0)**2).sum(1)))])+rng.uniform(0,40) for c in cs2])
t2=cKDTree(P2); by,bx=np.nonzero(lband); dd,ii=t2.query(np.stack([by,bx],1))
nn=din[by,bx]/OUT_W; ph2=(S2[ii]+nn*OUT_W*MM*1.1)/(2.8*MM)
hb=np.zeros((H,W),np.float32); hb[by,bx]=np.maximum(np.sin(np.pi*np.mod(ph2,1)),0)**0.6*1.1
hle=np.maximum(hl,hb)
ink=srgb(61,72,82)
lc=ink[None,None,:]*(0.78+0.42*hle[...,None])
put(np.clip(sm(M,0.6),0,1), lc, h=hle, r=0.62, a=0.0)
# ---------------- hems: folded bands + red running stitch, red cross-stitch row under top hem
red=srgb(140,28,30)
top_h=(ft<3.0); side_h=(fx<1.2)|(fx>68.8); bot_h=(ft>108.5)
hemfold=(top_h|side_h|bot_h)&fab
def running(dl, along, w=0.45, L=0.38, gap=0.22):
    on=(np.abs(dl)<w*0.1*10/10*1)&(np.mod(along,L+gap)<L)
    return on
rs=running(ft-2.3,fx)|running(ft-108.9,fx+0.2)|running(fx-0.75,ft)|running(fx-69.25,ft+0.1)
rs&=fab
put(rs.astype(np.float32), red, h=0.55, r=0.65, a=0.0)
# cross stitches row
xr=np.zeros((H,W),bool)
for k in range(int(66/2.2)):
    x0=2.0+k*2.2; y0=4.6
    for sgn in (1,-1):
        dx=fx-(x0+0.7); dy=ft-y0
        dl=np.abs(dy-sgn*dx*0.85)/math.sqrt(1+0.85**2)
        xr|=(dl<0.09)&(np.abs(dx)<0.65)
put(xr.astype(np.float32), red*0.95, h=0.6, r=0.65, a=0.0)
# ---------------- darned tear (left middle) and patch (right lower)
tx0,ty0,tx1,ty1=8.0,60.0,14.5,66.5
L_=math.hypot(tx1-tx0,ty1-ty0); ux,uy=(tx1-tx0)/L_,(ty1-ty0)/L_
along=(fx-tx0)*ux+(ft-ty0)*uy; across=-(fx-tx0)*uy+(ft-ty0)*ux
tear=(along>0)&(along<L_)&(np.abs(across)<0.07+0.03*np.sin(along*9))
put(tear.astype(np.float32)*0.85, srgb(60,48,38), h=None, r=None, a=0.0)
darn=np.zeros((H,W),bool)
for k in range(int(L_/0.55)):
    a0=0.3+k*0.55; ang2=math.radians(70+rng.uniform(-8,8))
    cxs=tx0+ux*a0; cys=ty0+uy*a0
    dx=fx-cxs; dy=ft-cys
    vx,vy=math.cos(math.atan2(uy,ux)+ang2),math.sin(math.atan2(uy,ux)+ang2)
    al=dx*vx+dy*vy; ac=-dx*vy+dy*vx
    darn|=(np.abs(ac)<0.07)&(np.abs(al)<0.75)
put(darn.astype(np.float32), srgb(120,30,32), h=0.6, r=0.65, a=0.0)
pcx,pcy,pw,ph_,pa=56.5,99.0,9.0,7.0,math.radians(7)
rx=(fx-pcx)*math.cos(pa)+(ft-pcy)*math.sin(pa); ry=-(fx-pcx)*math.sin(pa)+(ft-pcy)*math.cos(pa)
patch=(np.abs(rx)<pw/2)&(np.abs(ry)<ph_/2)
pdin=ndi.distance_transform_edt(patch)/MM
put(patch*np.clip(pdin*2,0,1), srgb(150,132,104)*(0.92+0.12*N1[...,None]), h=np.clip(pdin/2,0,1)*0.3, r=0.85, a=1.0)
pe=patch&(pdin<4.0)
per=np.where(np.abs(np.abs(rx)-pw/2)<np.abs(np.abs(ry)-ph_/2), ry, rx)
wh=pe&(np.mod(per*10,6.0)<1.0)
put(wh.astype(np.float32), red, h=0.6, r=0.65, a=0.0)
# ---------------- fringe: tassels on sides and bottom
fr_img=Image.new('L',(W*2,H*2),0); frd=ImageDraw.Draw(fr_img)
kn_img=Image.new('L',(W*2,H*2),0); knd=ImageDraw.Draw(kn_img)
def P2px(x,y): return ((x+FR)*S*2, y*S*2)
def tassel(x,y,dirx,diry,L):
    knd.ellipse([P2px(x-0.35,y-0.35),P2px(x+0.35,y+0.35)],fill=255)
    for s in range(9):
        sx=x+rng.uniform(-0.22,0.22); sy=y+rng.uniform(-0.22,0.22)
        Ls=L*rng.uniform(0.75,1.05); spread=rng.uniform(-0.18,0.18); curl=rng.uniform(-0.08,0.08)
        pts=[]
        for k in range(14):
            tt=k/13; d=Ls*tt
            px=sx+dirx*d+(-diry)*(spread*d+curl*d*d) ; py=sy+diry*d+(dirx)*(spread*d+curl*d*d)
            if dirx!=0: py+=0.25*d*d/Ls    # droop of side fringe
            pts.append(P2px(px,py))
        frd.line(pts,fill=255,width=max(2,int(0.11*S*2)))
for k in range(int(108/3.0)):
    y=2.0+k*3.0+rng.uniform(-0.3,0.3)
    tassel(-0.3,y,-1,0,rng.uniform(5.5,7.0)); tassel(70.3,y,1,0,rng.uniform(5.5,7.0))
for k in range(int(68/3.0)+1):
    x=1.0+k*3.0+rng.uniform(-0.3,0.3)
    tassel(x,110.2,0,1,rng.uniform(6.0,7.5))
fr=np.asarray(fr_img.resize((W,H),Image.LANCZOS),np.float32)/255
kn=np.asarray(kn_img.resize((W,H),Image.LANCZOS),np.float32)/255
frm=np.clip(np.maximum(fr,kn)*(~fab),0,1)
fh=sm(frm,0.8)*1.2+kn*0.8
thread=srgb(212,196,160)*(0.85+0.3*fnoise((H,W),0.2,1,9,1.0)[...,None])
put(frm, thread, h=fh, r=0.75, a=0.0)
# ---------------- alpha
alpha=np.clip(fab.astype(np.float32)+frm*1.4,0,1)
alpha=(alpha>0.45).astype(np.float32)
# ---------------- wear / dirt multiplier (stored /1.1)
v=ft/110.0
dirt=np.clip((v-0.6)/0.4,0,1)**1.5*0.25*(0.6+0.8*N1)
fade=np.clip(1-v*2.2,0,1)*0.05
ao=sm(np.maximum(shield,M).astype(np.float32),1.5*MM)*(1-np.maximum(shield,M))*0.3
mult=np.clip((1+fade-dirt+0.06*(N1-0.5))*(1-ao),0,1.1)/1.1
# thread colours also get some dirt toward bottom
col*= (1-0.6*dirt)[...,None]
# ---------------- normal
hf=(sm(hemfold.astype(np.float32),0.5*MM)*0.35+hgt+sm(np.maximum(shield,M).astype(np.float32),5*MM)*0.2)
gx=ndi.sobel(hf,1)/8; gy=ndi.sobel(hf,0)/8; k=2.2
nrm=np.dstack([-gx*k,gy*k,np.ones_like(hf)]); nrm/=np.linalg.norm(nrm,axis=2,keepdims=True)
# ---------------- save
O='std/'
Image.fromarray(np.dstack([np.clip(col,0,1)*255,np.clip(cov,0,1)*255]).astype(np.uint8),'RGBA').save(O+'T_Std_Emb_D.png')
Image.fromarray(((nrm*0.5+0.5)*255).astype(np.uint8)).save(O+'T_Std_Emb_N.png')
Image.fromarray((np.clip(rough,0,1)*255).astype(np.uint8)).save(O+'T_Std_Emb_R.png')
Image.fromarray((np.clip(appl*cov,0,1)*255).astype(np.uint8)).save(O+'T_Std_Applique.png')
Image.fromarray((mult*255).astype(np.uint8)).save(O+'T_Std_Wear.png')
Image.fromarray((alpha*255).astype(np.uint8)).save(O+'T_Std_A.png')
# preview over cream wool with simple light
base=srgb(200,185,155)[None,None,:]*(0.9+0.2*N1[...,None])*mult[...,None]*1.1
ov=col*np.where(appl[...,None]>0.5,(0.9+0.2*N1[...,None]),1)
comp=base*(1-cov[...,None])+ov*cov[...,None]
light=np.clip(0.7+0.5*(-0.4*nrm[...,0]+0.55*nrm[...,1]+0.6*nrm[...,2]),0,1.4)
comp=np.clip(comp*light[...,None],0,1)
bg=np.array([0.25,0.32,0.22])
comp=comp*alpha[...,None]+bg*(1-alpha[...,None])
im=Image.fromarray((comp*255).astype(np.uint8))
im.resize((int(W*900/H),900),Image.LANCZOS).save('std_prev.jpg',quality=90)
im.crop((int(W*0.55),int(H*0.55),int(W*0.55)+900,int(H*0.55)+700)).save('std_zoom.jpg',quality=92)
print('ok',W,H)
