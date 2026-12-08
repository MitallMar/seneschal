# Полотнище с толщиной (лицо/изнанка/кромка), объёмные кисти-маятники, петли как раньше.
import json, math, random
from PIL import Image
import numpy as np
from scipy import ndimage
random.seed(7)
XL,XR,ZB,ZT=-43.0,43.0,134.0,252.0
TX=[-28.6,-10.1,10.1,28.6]; TW=8.0
BARZ=262.0; BARR=1.7; BARL=96.0; T=0.55; TR=BARR+T/2+0.08
TH=0.15                       # половина толщины полотна, см
def barz(x): return BARZ+0.25*math.sin(3.1*(x+BARL/2)/BARL)
def ease(s): return s*s*(3-2*s)
def uv(x,z):
    U=(32+(x-XL)/(XR-XL)*960)/1024.0; V=(171+(ZT-z)/(ZT-ZB)*1804)/2048.0
    return (U,1.0-V)
def pxuv(px,py): return (px/1024.0, 1.0-py/2048.0)
NX=round((XR-XL)/1.5); NZ=round((ZT-ZB)/1.5)
gx=[XL+(XR-XL)*i/NX for i in range(NX+1)]; gz=[ZB+(ZT-ZB)*j/NZ for j in range(NZ+1)]
I0,I1,J0=2,NX-2,3
xb0,xb1,zb0=gx[I0],gx[I1],gz[J0]
# ---- кисти: места
im=np.array(Image.open('/home/claude/banner_in/Textures/T_MarchBanner_BC.tga'))
a=im[...,3]>127
prof=a[1912:1980,:].mean(0); lab,n=ndimage.label(prof>0.3)
bot_px=[float(np.mean(np.flatnonzero(lab==k+1))) for k in range(n)]
SRC=[int(round(c)) for c in bot_px]            # столбцы-образцы для цвета кистей
tassels=[]   # (attach (i,j), xc, yc, ztop, src)
for k,px in enumerate(bot_px):
    x=XL+(px-32)/960*86
    if x<xb0+0.3 or x>xb1-0.3: continue
    i=min(range(I0,I1+1),key=lambda ii:abs(gx[ii]-x))
    tassels.append(((i,J0),x,0.0,zb0,SRC[k%len(SRC)]))
zs=[]; z=ZT-2.2
while z>zb0+0.5: zs.append(z); z-=2.4
for side,(ie,xs) in enumerate(((I0,xb0-0.75),(I1,xb1+0.75))):
    for k,z in enumerate(zs):
        j=min(range(J0,NZ+1),key=lambda jj:abs(gz[jj]-z))
        yc=0.32 if k%2 else -0.32
        tassels.append(((ie,j),xs,yc,gz[j],SRC[(k*7+side*3)%len(SRC)]))
print('tassels',len(tassels))
def wobj(path,objs):
    off=0
    with open(path,'w') as f:
        nm=path.split('/')[-1][:-4]
        f.write("mtllib %s.mtl\no %s\n"%(nm,nm))
        for o in objs:
            for p in o[0]: f.write("v %.4f %.4f %.4f\n"%tuple(p))
        for o in objs:
            for t in o[1]: f.write("vt %.6f %.6f\n"%tuple(t))
        for o in objs:
            for n_ in o[4]: f.write("vn %.4f %.4f %.4f\n"%tuple(n_))
        for o in objs:
            f.write("usemtl %s\n"%o[3])
            for t in o[2]: f.write("f "+" ".join("%d/%d/%d"%(i+1+off,i+1+off,i+1+off) for i in t)+"\n")
            off+=len(o[0])
    open(path[:-4]+'.mtl','w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n"%m for m in sorted({o[3] for o in objs})))
class M:
    def __init__(s): s.V=[];s.UV=[];s.F=[];s.N=[]
    def v(s,p,t,n=(0,-1,0)): s.V.append(p); s.UV.append(t); s.N.append(n); return len(s.V)-1
def suv(x,z): return ((x+50.0)/100.0, (z-120.0)/200.0)
# ================= SIM
S=M(); body={}
for j in range(J0,NZ+1):
    for i in range(I0,I1+1): body[(i,j)]=S.v((gx[i],0.0,gz[j]),suv(gx[i],gz[j]))
for j in range(J0,NZ):
    for i in range(I0,I1):
        p,q,r_,s_=body[(i,j)],body[(i+1,j)],body[(i+1,j+1)],body[(i,j+1)]
        S.F.extend([(p,q,r_),(p,r_,s_)] if (i+j)%2 else [(p,q,s_),(q,r_,s_)])
pin=[]; heavy=[]
for tx in TX:
    bz=barz(tx)
    cols=[i for i in range(I0,I1+1) if abs(gx[i]-tx)<=TW/2+0.01]
    xs=[gx[i] for i in cols]; path=[]
    for k in range(1,8):
        s_=k/7; path.append((-TR*ease(s_), ZT+(bz-ZT)*s_, False))
    for k in range(1,16):
        ang=math.pi-math.pi*k/16
        path.append((TR*math.cos(ang), bz+TR*math.sin(ang), abs(math.degrees(ang)-90)<12))
    for k in range(0,7):
        s_=k/6; path.append((TR-(TR-0.45)*ease(s_), bz+(ZT+1.0-bz)*s_, False))
    prev=[body[(i,NZ)] for i in cols]; heavy+=prev
    Lu=ZT; py_,pz_=0.0,ZT
    for (y,z,p) in path:
        Lu+=math.hypot(y-py_,z-pz_); py_,pz_=y,z
        row=[S.v((x,y,z),suv(x,Lu)) for x in xs]
        for c in range(len(xs)-1):
            S.F.extend([(prev[c],prev[c+1],row[c+1]),(prev[c],row[c+1],row[c])])
        heavy+=row; prev=row
        if p: pin+=row
ROWS=[1.3,2.6,3.9,5.0]; HW=0.4; BR=0.7    # BR — ширина тесьмы
# тесьма вдоль низа: верхний ряд — вершины нижней кромки полотнища, нижний — пары вершин у каждой кисти
def ribbon(top_ids, top_pos, bot_ids, bot_pos):
    # top/bot отсортированы по параметру t; треугольники «лесенкой»
    i=j=0
    while i<len(top_ids)-1 or j<len(bot_ids)-1:
        if j>=len(bot_ids)-1 or (i<len(top_ids)-1 and top_pos[i+1]<=bot_pos[j+1]):
            S.F.append((top_ids[i],top_ids[i+1],bot_ids[j])); i+=1
        else:
            S.F.append((top_ids[i],bot_ids[j+1],bot_ids[j])); j+=1
bot=[t for t in tassels if t[3]==zb0]; bot.sort(key=lambda t:t[1])
side={0:[],1:[]}
for t in tassels:
    if t[3]!=zb0: side[0 if t[1]<0 else 1].append(t)
attach={}   # tassel -> (va, vb) — ребро тесьмы, к которому пришита кисть
# низ
tid=[body[(i,J0)] for i in range(I0,I1+1)]; tpos=[gx[i] for i in range(I0,I1+1)]
bid=[];bpos=[]
zbr=zb0-BR
first=S.v((xb0,0.0,zbr),suv(xb0,zbr)); heavy.append(first); bid.append(first); bpos.append(xb0)
for t in bot:
    xc=t[1]
    l=S.v((xc-HW,0.0,zbr),suv(xc-HW,zbr)); r=S.v((xc+HW,0.0,zbr),suv(xc+HW,zbr)); heavy+=[l,r]
    bid+=[l,r]; bpos+=[xc-HW,xc+HW]; attach[id(t)]=(l,r,xc,0.0,zbr)
last=S.v((xb1,0.0,zbr),suv(xb1,zbr)); heavy.append(last); bid.append(last); bpos.append(xb1)
ribbon(tid,tpos,bid,bpos)
# бока (тесьма по вертикали, начиная со второго ребра снизу, чтобы не касаться угла)
for sd,ie,sg in ((0,I0,-1),(1,I1,1)):
    js=list(range(J0+1,NZ+1))
    tid=[body[(ie,j)] for j in js]; tpos=[gz[j] for j in js]
    xbr=gx[ie]+sg*BR
    lst=sorted(side[sd],key=lambda t:t[3])
    bid=[];bpos=[]
    v0=S.v((xbr,0.0,gz[J0+1]),suv(xbr,gz[J0+1])); heavy.append(v0); bid.append(v0); bpos.append(gz[J0+1])
    for t in lst:
        zc=t[3]
        lo=S.v((xbr,0.0,zc-HW),suv(xbr,zc-HW)); hi=S.v((xbr,0.0,zc+HW),suv(xbr,zc+HW)); heavy+=[lo,hi]
        bid+=[lo,hi]; bpos+=[zc-HW,zc+HW]; attach[id(t)]=(lo,hi,xbr,0.0,zc)
    v1=S.v((xbr,0.0,ZT-0.3),suv(xbr,ZT-0.3)); heavy.append(v1); bid.append(v1); bpos.append(ZT-0.3)
    if sd==0: ribbon(tid,tpos,bid,bpos)
    else:
        # зеркальная ориентация для правой стороны
        i=j=0
        while i<len(tid)-1 or j<len(bid)-1:
            if j>=len(bid)-1 or (i<len(tid)-1 and tpos[i+1]<=bpos[j+1]):
                S.F.append((tid[i+1],tid[i],bid[j])); i+=1
            else:
                S.F.append((bid[j+1],tid[i],bid[j])); j+=1
# кисти-маятники, пришитые к своему ребру тесьмы
TASSEL_TOP={}
for t in tassels:
    va,vb,xa,ya,za=attach[id(t)]
    (key,xc,yc,zt,src)=t
    if zt==zb0: xc_,zt_=xc,zbr
    else: xc_,zt_=xa+(-0.45 if xa<0 else 0.45),za
    TASSEL_TOP[id(t)]=(xc_,yc,zt_,(xa,za))
    prev=(va,vb)
    for k,dz in enumerate(ROWS):
        l=S.v((xc_-HW,yc,zt_-dz),suv(xc_-HW,zt_-dz)); r=S.v((xc_+HW,yc,zt_-dz),suv(xc_+HW,zt_-dz)); heavy+=[l,r]
        S.F.extend([(prev[0],l,r),(prev[0],r,prev[1])])
        prev=(l,r)
wobj('std/SM_Std_ClothSim.obj',[(S.V,S.UV,S.F,'Std_Cloth',S.N)])
json.dump({'pin':pin,'heavy':sorted(set(heavy)),'nverts':len(S.V)},open('std/sim_idx.json','w'))
print('sim verts',len(S.V),'pin',len(pin),'heavy',len(set(heavy)))
# ================= RENDER
step=0.6
nxb=round((xb1-xb0)/step); nzb=round((ZT-zb0)/step)
def bgrid(m,y,nrm):
    idx=[[m.v((xb0+(xb1-xb0)*a_/nxb,y,zb0+(ZT-zb0)*b_/nzb),uv(xb0+(xb1-xb0)*a_/nxb,zb0+(ZT-zb0)*b_/nzb),nrm) for a_ in range(nxb+1)] for b_ in range(nzb+1)]
    for b_ in range(nzb):
        for a_ in range(nxb):
            p,q,r_,s_=idx[b_][a_],idx[b_][a_+1],idx[b_+1][a_+1],idx[b_+1][a_]
            m.F.extend([(p,q,r_),(p,r_,s_)] if (a_+b_)%2 else [(p,q,s_),(q,r_,s_)])
    return idx
FR=M(); bgrid(FR,-TH,(0,-1,0))
BK=M(); bi=bgrid(BK,TH,(0,1,0))
# кромка по периметру
per=[]
for a_ in range(nxb+1): per.append((xb0+(xb1-xb0)*a_/nxb, zb0, (0,0,-1)))
for b_ in range(1,nzb+1): per.append((xb1, zb0+(ZT-zb0)*b_/nzb, (1,0,0)))
for a_ in range(nxb-1,-1,-1): per.append((xb0+(xb1-xb0)*a_/nxb, ZT, (0,0,1)))
for b_ in range(nzb-1,0,-1): per.append((xb0, zb0+(ZT-zb0)*b_/nzb, (-1,0,0)))
per.append(per[0])
prevp=None
for (x,z,n_) in per:
    f_=BK.v((x,-TH,z),uv(x,z),n_); b2=BK.v((x,TH,z),uv(x,z),n_)
    if prevp: BK.F.extend([(prevp[0],f_,b2),(prevp[0],b2,prevp[1])])
    prevp=(f_,b2)
# кисти
TS=M()
def ring_tube(m,pts,rads,uvs,seg):
    rings=[]
    for i,p in enumerate(pts):
        a0=pts[max(i-1,0)]; b0=pts[min(i+1,len(pts)-1)]
        t=[b0[k]-a0[k] for k in range(3)]; tl=math.sqrt(sum(c*c for c in t)) or 1; t=[c/tl for c in t]
        up=[0,1,0] if abs(t[1])<0.9 else [1,0,0]
        n1=[up[1]*t[2]-up[2]*t[1],up[2]*t[0]-up[0]*t[2],up[0]*t[1]-up[1]*t[0]]; l=math.sqrt(sum(c*c for c in n1)); n1=[c/l for c in n1]
        n2=[t[1]*n1[2]-t[2]*n1[1],t[2]*n1[0]-t[0]*n1[2],t[0]*n1[1]-t[1]*n1[0]]
        rg=[]
        for s in range(seg):
            an=2*math.pi*s/seg; d=[math.cos(an)*n1[k]+math.sin(an)*n2[k] for k in range(3)]
            rg.append(m.v(tuple(p[k]+d[k]*rads[i] for k in range(3)),uvs[i],tuple(d)))
        rings.append(rg)
    for i in range(len(rings)-1):
        for s in range(seg):
            m.F.extend([(rings[i][s],rings[i][(s+1)%seg],rings[i+1][(s+1)%seg]),(rings[i][s],rings[i+1][(s+1)%seg],rings[i+1][s])])
    # заглушка на конце
    c=m.v(pts[-1],uvs[-1],(0,0,-1))
    for s in range(seg): m.F.append((rings[-1][s],rings[-1][(s+1)%seg],c))
for tt in tassels:
    (key,_x,_y,_z,src)=tt
    xc,yc,zt,(xa,za)=TASSEL_TOP[id(tt)]
    # шнурок от кромки к головке
    ring_tube(TS,[(xa,0.0,za+0.15),((xa+xc)/2,yc/2,(za+zt)/2-0.2),(xc,yc,zt-0.45)],[0.09,0.09,0.11],[pxuv(src,1912)]*3,6)
    # головка-обмотка
    hp=[];hr=[];hu=[]
    for k in range(9):
        t=k/8; z=zt-0.45-1.15*t
        r=0.16+0.22*math.sin(math.pi*min(1,t*1.1))**0.7
        if k==8: r=0.2
        hp.append((xc,yc,z)); hr.append(r); hu.append(pxuv(src,1912+18*t))
    ring_tube(TS,hp,hr,hu,10)
    # нити
    L0=3.1+random.uniform(-0.25,0.25); nth=9
    for q in range(nth):
        an=2*math.pi*q/nth+random.uniform(-0.2,0.2); L=L0*random.uniform(0.88,1.05)
        rt=0.12; rb=0.3+random.uniform(0,0.12)
        pts=[];rr=[];uu=[]
        for k in range(6):
            t=k/5; rad=rt+(rb-rt)*t
            pts.append((xc+rad*math.cos(an),yc+rad*math.sin(an),zt-1.5-L*t)); rr.append(0.065 if k<5 else 0.04)
            uu.append(pxuv(src+2*math.cos(an),1930+42*t))
        ring_tube(TS,pts,rr,uu,4)
TV=[];TUV=[];TF=[];TN=[]
for l in open('std/SM_Std_Tabs.obj'):
    s=l.split()
    if not s: continue
    if s[0]=='v': TV.append(tuple(map(float,s[1:4])))
    elif s[0]=='vn': TN.append(tuple(map(float,s[1:4])))
    elif s[0]=='vt': TUV.append(tuple(map(float,s[1:3])))
    elif s[0]=='f': TF.append(tuple(int(x.split('/')[0])-1 for x in s[1:]))
wobj('std/SM_Std_ClothRender.obj',[(FR.V,FR.UV,FR.F,'Std_Cloth',FR.N),(BK.V,BK.UV,BK.F,'Std_Back',BK.N),(TV,TUV,TF,'Std_Tab',TN),(TS.V,TS.UV,TS.F,'Std_Tassel',TS.N)])
print('render verts',len(FR.V)+len(BK.V)+len(TV)+len(TS.V),'tris',len(FR.F)+len(BK.F)+len(TF)+len(TS.F),'tassel tris',len(TS.F))
# плоские текстуры для изнанки
Image.new('RGBA',(64,64),(221,202,179,255)).save('std/T_Std_Back_BC.png')
Image.new('RGB',(64,64),(128,128,255)).save('std/T_Std_Flat_N.png')
Image.new('RGBA',(64,64),(255,205,0,255)).save('std/T_Std_Back_ORM.png')
