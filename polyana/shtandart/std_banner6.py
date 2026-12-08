# v6: рабочая схема v2 (сетка + бахрома нарезана полосками от края), но разрезы — между нарисованными кистями,
# по одной объёмной кисти на полоску; полотно с толщиной; петли с физикой.
import json, math, random
from PIL import Image
import numpy as np
from scipy import ndimage
random.seed(7)
XL,XR,ZB,ZT=-43.0,43.0,134.0,252.0
TX=[-28.6,-10.1,10.1,28.6]; TW=8.0
BARZ=262.0; BARR=1.7; BARL=96.0; TT=0.55; TR=BARR+TT/2+0.08
TH=0.15
PXX=960/86.0; PXZ=1804/118.0
def barz(x): return BARZ+0.25*math.sin(3.1*(x+BARL/2)/BARL)
def ease(s): return s*s*(3-2*s)
def pu(x): return 32+(x-XL)*PXX
def pr(z): return 171+(ZT-z)*PXZ
def UV(px,row): return (px/1024.0, 1.0-row/2048.0)
def uvb(x,z): return UV(pu(x),pr(z))
XB0=XL+(68-32)/PXX; XB1=XR-(992-955)/PXX      # край полотна без бахромы
XB0=-39.98; XB1=39.98; ZB0=138.48
im=np.array(Image.open('/home/claude/banner_in/Textures/T_MarchBanner_BC.tga'))
A=im[...,3]>127
prof=A[1912:1980,:].mean(0); lab,n=ndimage.label(prof>0.3)
bot_x=[XL+(float(np.mean(np.flatnonzero(lab==k+1)))-32)/PXX for k in range(n)]
bot_x=[x for x in bot_x if XB0+0.6<x<XB1-0.6]
def side_rows(c0,c1):
    pl=A[171:1906,c0:c1].mean(1); lab,n=ndimage.label(pl>0.35); out=[]
    for k in range(n):
        idx=np.flatnonzero(lab==k+1)
        if len(idx)>=15: out.append(ZT-(float(idx.mean())+171-171)/PXZ)
    return out
side_z={0:[z for z in side_rows(30,66) if ZB0+0.8<z<ZT-0.8],1:[z for z in side_rows(958,994) if ZB0+0.8<z<ZT-0.8]}
# сетка X: разрезы посередине между кистями + сами центры кистей, дополнить до шага <=1.6
def build_axis(lo,hi,centers,maxstep=1.6):
    c=sorted(centers); cuts=[lo]+[(c[i]+c[i+1])/2 for i in range(len(c)-1)]+[hi]
    pts=sorted(set(cuts)|set(c))
    # слить почти совпадающие линии (иначе вырожденные треугольники и склейка вершин при импорте)
    merged=[pts[0]]
    for p in pts[1:]:
        if p-merged[-1]<0.45:
            if merged[-1] in cuts and p not in cuts: continue
            if p in cuts and merged[-1] not in cuts: merged[-1]=p; continue
            merged[-1]=(merged[-1]+p)/2
            if merged[-1] not in cuts: cuts.append(merged[-1])
        else: merged.append(p)
    pts=merged; out=[pts[0]]
    for p in pts[1:]:
        gap=p-out[-1]; k=max(1,math.ceil(gap/maxstep-1e-9))
        for j in range(1,k+1): out.append(out[-1]+(p-out[-1])/(k-j+1) if False else None) if False else None
        prev=out[-1]
        for j in range(1,k+1): out.append(prev+gap*j/k)
    return out,cuts
gxb,cutx=build_axis(XB0,XB1,bot_x)
zs_all=sorted(set(side_z[0])|set(side_z[1]))
gzb,cutz=build_axis(ZB0,ZT,zs_all)
gx=[XL,(XL+XB0)/2]+gxb+[(XB1+XR)/2,XR]          # 2 столбца бахромы с каждой стороны
gz=[ZB,ZB+(ZB0-ZB)/3,ZB+2*(ZB0-ZB)/3]+gzb         # 3 ряда бахромы снизу
I0,I1,J0=2,len(gx)-3,3; NX=len(gx)-1; NZ=len(gz)-1
print('grid',len(gx),len(gz),'bottom tassels',len(bot_x),'side',len(side_z[0]),len(side_z[1]))

def tab_uv_row(y,z,bz):
    # строка текстуры для точки петли по её положению (одинаково для физики и отрисовки)
    if z<bz:
        back = y>0
        w = z if not back else None
        if back: w2 = z
    th=None
    if z>=bz:
        th=math.degrees(math.atan2(z-bz,y))            # 180 спереди (y<0), 90 сверху, 0 сзади
        th=min(180,max(0,th if th>=0 else th+360))
        w=bz+TR*math.radians(180-th)
        b=min(1,max(0,(105-th)/30))
    elif y<=0: w=z; b=0.0
    else: w=bz+TR*math.pi+(bz-z); b=1.0
    wa=bz+TR*math.pi/2
    wm=w if w<=wa else 2*wa-w
    row=171-157*(wm-ZT)/(wa-ZT) if wm>=ZT else 171+(ZT-wm)*PXZ
    return row-2048*ease(b)
class M:
    def __init__(s): s.V=[];s.N=[];s.T=[];s.F=[]
    def v(s,p,n=(0,-1,0)): s.V.append(tuple(p)); s.N.append(tuple(n)); return len(s.V)-1
    def t(s,uv): s.T.append(tuple(uv)); return len(s.T)-1
    def vt(s,p,uv,n=(0,-1,0)): return (s.v(p,n),s.t(uv))
    def tri(s,a,b,c): s.F.append((a,b,c))
def wobj(path,parts):
    nm=path.split('/')[-1][:-4]; ov=ot=0
    with open(path,'w') as f:
        f.write("mtllib %s.mtl\no %s\n"%(nm,nm))
        for m,_ in parts:
            for p in m.V: f.write("v %.4f %.4f %.4f\n"%p)
        for m,_ in parts:
            for t in m.T: f.write("vt %.6f %.6f\n"%t)
        for m,_ in parts:
            for n_ in m.N: f.write("vn %.4f %.4f %.4f\n"%n_)
        for m,mat in parts:
            f.write("usemtl %s\n"%mat)
            for tr in m.F: f.write("f "+" ".join("%d/%d/%d"%(v+1+ov,t+1+ot,v+1+ov) for v,t in tr)+"\n")
            ov+=len(m.V); ot+=len(m.T)
    open(path[:-4]+'.mtl','w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n"%m for m in sorted({p[1] for p in parts})))
def quad(m,p,q,r_,s_,alt):
    if alt: m.tri(p,q,r_); m.tri(p,r_,s_)
    else: m.tri(p,q,s_); m.tri(q,r_,s_)
# ================= ФИЗИКА (как v2)
S=M(); body={}; heavy=[]
for j in range(J0,NZ+1):
    for i in range(I0,I1+1): body[(i,j)]=S.vt((gx[i],0.0,gz[j]),uvb(gx[i],gz[j]))
for j in range(J0,NZ):
    for i in range(I0,I1):
        quad(S,body[(i,j)],body[(i+1,j)],body[(i+1,j+1)],body[(i,j+1)],(i+j)%2)
corner={}
# боковые полоски: между соседними разрезами по z (одна кисть на полоску)
jcut=sorted(set(min(range(len(gz)),key=lambda j:abs(gz[j]-c)) for c in cutz))
for side in (0,1):
    cols=list(range(0,I0+1)) if side==0 else list(range(I1,NX+1))
    for a in range(len(jcut)-1):
        j0,j1=jcut[a],jcut[a+1]
        vid={}
        for i in cols:
            for jj in range(j0,j1+1):
                vid[(i,jj)]=body[(i,jj)] if (i,jj) in body else S.vt((gx[i],0.0,gz[jj]),uvb(gx[i],gz[jj]))
                if (i,jj) not in body: heavy.append(vid[(i,jj)][0])
        for c in range(len(cols)-1):
            for jj in range(j0,j1):
                i0,i1=cols[c],cols[c+1]
                p,q,r_,s_=vid[(i0,jj)],vid[(i1,jj)],vid[(i1,jj+1)],vid[(i0,jj+1)]
                S.tri(p,q,r_); S.tri(p,r_,s_)
        if a==0:
            for i in cols: corner[(i,J0)]=vid[(i,J0)]
# нижние полоски: между соседними разрезами по x
icut=sorted(set(min(range(len(gx)),key=lambda i:abs(gx[i]-c)) for c in cutx))
icut=[0]+[i for i in icut if 0<i<NX]+[NX] if False else icut
spans=[(0,I0)]+[(icut[a],icut[a+1]) for a in range(len(icut)-1)]+[(I1,NX)]
for (i0,i1) in spans:
    vid={}
    for ii in range(i0,i1+1):
        for jj in range(J0+1):
            if jj==J0: vid[(ii,jj)]=body.get((ii,jj), corner.get((ii,jj)))
            else:
                vid[(ii,jj)]=S.vt((gx[ii],0.0,gz[jj]),uvb(gx[ii],gz[jj])); heavy.append(vid[(ii,jj)][0])
    for ii in range(i0,i1):
        for jj in range(J0):
            p,q,r_,s_=vid[(ii,jj)],vid[(ii+1,jj)],vid[(ii+1,jj+1)],vid[(ii,jj+1)]
            S.tri(p,q,r_); S.tri(p,r_,s_)
# петли (как v4/v2: форма объёмной петли, UV — рисунок петли; задняя половина зеркально, без шва)
pin=[]
for tx in TX:
    bz=barz(tx)
    lo=max(i for i in range(I0,I1+1) if gx[i]<=tx-4.4); hi=min(i for i in range(I0,I1+1) if gx[i]>=tx+4.4)
    cols=list(range(lo,hi+1)); xs0=[gx[i] for i in cols]
    # ряды петли выше полотна — ровный шаг строго по ширине объёмной петли (иначе лишний край болтается)
    xs=[tx-4.25+8.5*q/(len(cols)-1) for q in range(len(cols))]
    path=[]
    for k in range(1,8): s_=k/7; path.append((-TR*ease(s_), ZT+(bz-ZT)*s_, 0))
    for k in range(1,16):
        ang=math.pi-math.pi*k/16; path.append((TR*math.cos(ang), bz+TR*math.sin(ang), 1 if abs(math.degrees(ang)-90)<40 else 0))
    for k in range(0,9): s_=k/8; path.append((TR-(TR-0.5)*ease(s_), bz+(ZT-3.6-bz)*s_, 0))
    pts=[(0.0,ZT)]+[(p[0],p[1]) for p in path]
    L=[0.0]
    for a in range(1,len(pts)): L.append(L[-1]+math.dist(pts[a],pts[a-1]))
    apex=15; Sap=L[apex]
    prev=[body[(i,NZ)] for i in cols]
    for a,(y,z,p) in enumerate(path):
        idx=a+1
        row=tab_uv_row(y,z,bz)
        rowv=[S.vt((x,y,z),UV(pu(x),row)) for x in xs]
        for c in range(len(xs)-1): S.tri(prev[c],prev[c+1],rowv[c+1]); S.tri(prev[c],rowv[c+1],rowv[c])
        heavy+=[q[0] for q in rowv]
        if p: pin+=[q[0] for q in rowv]
        prev=rowv
heavy+=[body[(i,NZ)][0] for i in range(I0,I1+1)]
wobj('std/SM_Std_ClothSim.obj',[(S,'Std_Cloth')])
json.dump({'pin':sorted(set(pin)),'heavy':sorted(set(heavy)),'nverts':len(S.V)},open('std/sim_idx.json','w'))
print('sim verts',len(S.V),'pin',len(set(pin)),'heavy',len(set(heavy)))
# ================= ОТРИСОВКА
FR=M(); BK=M()
def bgrid(m,y,nrm,step=0.6):
    nxb=round((XB1-XB0)/step); nzb=round((ZT-ZB0)/step)
    idx=[[m.vt((XB0+(XB1-XB0)*a/nxb,y,ZB0+(ZT-ZB0)*b/nzb),uvb(XB0+(XB1-XB0)*a/nxb,ZB0+(ZT-ZB0)*b/nzb),nrm) for a in range(nxb+1)] for b in range(nzb+1)]
    for b in range(nzb):
        for a in range(nxb): quad(m,idx[b][a],idx[b][a+1],idx[b+1][a+1],idx[b+1][a],(a+b)%2)
    return nxb,nzb
nxb,nzb=bgrid(FR,-TH,(0,-1,0)); bgrid(BK,TH,(0,1,0))
per=[]
for a in range(nxb+1): per.append((XB0+(XB1-XB0)*a/nxb, ZB0, (0,0,-1)))
for b in range(1,nzb+1): per.append((XB1, ZB0+(ZT-ZB0)*b/nzb, (1,0,0)))
for a in range(nxb-1,-1,-1): per.append((XB0+(XB1-XB0)*a/nxb, ZT, (0,0,1)))
for b in range(nzb-1,0,-1): per.append((XB0, ZB0+(ZT-ZB0)*b/nzb, (-1,0,0)))
per.append(per[0]); pp=None
for (x,z,n_) in per:
    f_=BK.vt((x,-TH,z),uvb(x,z),n_); b2=BK.vt((x,TH,z),uvb(x,z),n_)
    if pp: BK.tri(pp[0],f_,b2); BK.tri(pp[0],b2,pp[1])
    pp=(f_,b2)
# петли (объёмные)
TB=M(); W=8.0; r0=TT/2; Y0=0.33; ZLOW=ZT-3.8
def stadium(nf=7,nc=5):
    pts=[]; hw=W/2-r0
    for i in range(nf+1): x=-hw+2*hw*i/nf; pts.append((x,r0,0,1))
    for i in range(1,nc): a=math.pi/2-math.pi*i/nc; pts.append((hw+r0*math.cos(a),r0*math.sin(a),math.cos(a),math.sin(a)))
    for i in range(nf+1): x=hw-2*hw*i/nf; pts.append((x,-r0,0,-1))
    for i in range(1,nc): a=-math.pi/2-math.pi*i/nc; pts.append((-hw+r0*math.cos(a),r0*math.sin(a),math.cos(a),math.sin(a)))
    pts.append(pts[0]); return pts
SEC=stadium(); random.seed(5)
for k,tx in enumerate(TX):
    bz=barz(tx); ph=random.uniform(0,6.28); path=[]
    for i in range(15): s=i/14; e=ease(s); path.append((-(Y0+(TR-Y0)*e), ZLOW+(bz-ZLOW)*s))
    for i in range(1,24): a=math.pi-math.pi*i/24; path.append((TR*math.cos(a), bz+TR*math.sin(a)))
    for i in range(15): s=1-i/14; e=ease(s); path.append(((Y0+(TR-Y0)*e), ZLOW+(bz-ZLOW)*s))
    L=[0.0]
    for i in range(1,len(path)): L.append(L[-1]+math.dist(path[i],path[i-1]))
    ap=26; Lm=L[ap]
    def zcross(seq,Ls):
        for i in range(1,len(seq)):
            a,b=seq[i-1],seq[i]
            if (path[a][1]-ZT)*(path[b][1]-ZT)<=0 and path[a][1]!=path[b][1]:
                f=(ZT-path[a][1])/(path[b][1]-path[a][1]); return Ls[a]+(Ls[b]-Ls[a])*f
        return 0.0
    Lf=zcross(list(range(0,ap+1)),L); Sapf=Lm-Lf
    Lb=[L[-1]-x for x in L]; Lfb=zcross(list(range(len(path)-1,ap-1,-1)),Lb); Sapb=Lb[ap]-Lfb
    rings=[]
    for i,(y,z) in enumerate(path):
        a_=path[max(i-1,0)]; b_=path[min(i+1,len(path)-1)]
        ty,tz=b_[0]-a_[0],b_[1]-a_[1]; tl=math.hypot(ty,tz); ty/=tl; tz/=tl
        ny,nz=-tz,ty; cz=(bz+ZLOW)/2
        if y*ny+(z-cz)*nz<0: ny,nz=-ny,-nz
        tp=L[i]/L[-1]; bulge=0.10*math.sin(tp*math.pi*3+ph); wide=1.0+0.04*(1-math.sin(tp*math.pi))
        row=tab_uv_row(y,z,bz)
        rg=[]
        for (dx,dn,nx_,nn) in SEC:
            X=tx+dx*wide; Y=y+ny*(dn+bulge*0.3); Z=z+nz*(dn+bulge*0.3)
            nv=(nx_,ny*nn,nz*nn); nl=math.sqrt(sum(c*c for c in nv)) or 1
            rg.append(TB.vt((X,Y,Z),UV(pu(X),row),tuple(c/nl for c in nv)))
        rings.append(rg)
    for i in range(len(rings)-1):
        for s in range(len(SEC)-1):
            TB.tri(rings[i][s],rings[i+1][s],rings[i+1][s+1]); TB.tri(rings[i][s],rings[i+1][s+1],rings[i][s+1])
    for ring,flip in ((rings[0],False),(rings[-1],True)):
        c=ring[0]
        for s in range(1,len(ring)-2):
            if flip: TB.tri(c,ring[s],ring[s+1])
            else: TB.tri(c,ring[s+1],ring[s])
# кисти
TS=M()
def tube(pts,rads,uvf,seg,cap=True):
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
            rg.append(TS.vt(tuple(p[k]+d[k]*rads[i] for k in range(3)),uvf(i,an),tuple(d)))
        rings.append(rg)
    for i in range(len(rings)-1):
        for s in range(seg):
            a,b=rings[i][s],rings[i][(s+1)%seg]; c,d=rings[i+1][(s+1)%seg],rings[i+1][s]
            TS.tri(a,b,c); TS.tri(a,c,d)
    if cap:
        c=TS.vt(pts[-1],uvf(len(pts)-1,0),(0,0,-1))
        for s in range(seg): TS.tri(rings[-1][s],rings[-1][(s+1)%seg],c)
def tassel(origin,axis,perp,length,uvmap):
    # origin — точка крепления на кромке; axis — направление кисти; uvmap(t, w) -> UV (t 0..1 вдоль, w -1..1 поперёк)
    sc=length/4.8
    P=lambda d,o1=0,o2=0: tuple(origin[k]+axis[k]*d*sc+perp[k]*o1+(0,1,0)[k]*o2 for k in range(3))
    tube([P(0.0),P(0.25),P(0.5)],[0.09,0.09,0.11],lambda i,an:uvmap(0.03,math.cos(an)*0.3),6,cap=False)
    hp=[];hr=[]
    for k in range(9):
        q=k/8; hp.append(P(0.5+1.15*q)); r=0.16+0.22*math.sin(math.pi*min(1,q*1.1))**0.7; hr.append((0.2 if k==8 else r)*min(1,sc*1.2))
    tube(hp,hr,lambda i,an:uvmap((0.5+1.15*i/8)/4.8,math.cos(an)),10)
    L0=3.1+random.uniform(-0.25,0.25)
    for qn in range(9):
        an0=2*math.pi*qn/9+random.uniform(-0.2,0.2); Lq=L0*random.uniform(0.88,1.05); rb=0.3+random.uniform(0,0.12)
        pts=[];rr=[]
        for k in range(6):
            q=k/5; rad=(0.12+(rb-0.12)*q)*min(1,sc*1.2)
            pts.append(P(1.6+Lq*q, rad*math.cos(an0), rad*math.sin(an0))); rr.append((0.065 if k<5 else 0.04)*min(1,sc*1.3))
        tube(pts,rr,lambda i,an,an0=an0,Lq=Lq:uvmap(min(1,(1.6+Lq*i/5)/4.8),math.cos(an0)),4)
# нижние кисти: висят вниз из кромки
for xc in bot_x:
    pxc=pu(xc)
    tassel((xc,0.0,ZB0),(0,0,-1),(1,0,0),4.6,lambda t,w,pxc=pxc:UV(pxc+2.5*w, 1910+62*t))
# боковые: торчат вбок по рисунку (физика их опустит)
for sd,sg in ((0,-1),(1,1)):
    xe=XB0 if sd==0 else XB1
    for zc in side_z[sd]:
        rc=pr(zc); c0=pu(xe)
        tip=33.0 if sd==0 else 991.0
        tassel((xe,0.0,zc),(sg,0,0),(0,0,1),3.1,lambda t,w,rc=rc,c0=c0,tip=tip:UV(c0+(tip-c0)*t, rc+2.5*w))
wobj('std/SM_Std_ClothRender.obj',[(FR,'Std_Cloth'),(BK,'Std_Back'),(TB,'Std_Tab'),(TS,'Std_Tassel')])
print('render verts',len(FR.V)+len(BK.V)+len(TB.V)+len(TS.V),'tris',len(FR.F)+len(BK.F)+len(TB.F)+len(TS.F))
