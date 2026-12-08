# Штандарт v5: одинаковая развёртка (UV) у физической и видимой сеток — по ней Chaos привязывает отрисовку к физике.
# Полотно с толщиной, петли с физикой (закреплена полоска на верху перекладины), тесьма + объёмные кисти-маятники.
import json, math, random
from PIL import Image
import numpy as np
from scipy import ndimage
random.seed(7)
XL,XR,ZB,ZT=-43.0,43.0,134.0,252.0
TX=[-28.6,-10.1,10.1,28.6]; TW=8.0
BARZ=262.0; BARR=1.7; BARL=96.0; TT=0.55; TR=BARR+TT/2+0.08
TH=0.15
PXX=960/86.0; PXZ=1804/118.0          # пикселей текстуры на 1 см
def barz(x): return BARZ+0.25*math.sin(3.1*(x+BARL/2)/BARL)
def ease(s): return s*s*(3-2*s)
def pu(x): return 32+(x-XL)*PXX                 # x -> столбец
def pr(z): return 171+(ZT-z)*PZ if False else 171+(ZT-z)*PXZ
def UV(px,row,shift=0.0): return (px/1024.0+shift, 1.0-row/2048.0)
def uvb(x,z): return UV(pu(x),pr(z))
NX=round((XR-XL)/1.5); NZ=round((ZT-ZB)/1.5)
gx=[XL+(XR-XL)*i/NX for i in range(NX+1)]; gz=[ZB+(ZT-ZB)*j/NZ for j in range(NZ+1)]
I0,I1,J0=2,NX-2,3
xb0,xb1,zb0=gx[I0],gx[I1],gz[J0]
# ---------- кисти по рисунку
im=np.array(Image.open('/home/claude/banner_in/Textures/T_MarchBanner_BC.tga'))
A=im[...,3]>127
prof=A[1912:1980,:].mean(0); lab,n=ndimage.label(prof>0.3)
bot_px=[float(np.mean(np.flatnonzero(lab==k+1))) for k in range(n)]
def side_rows(c0,c1):
    pl=A[171:1906,c0:c1].mean(1); lab,n=ndimage.label(pl>0.35)
    out=[]
    for k in range(n):
        idx=np.flatnonzero(lab==k+1)
        if len(idx)>=15: out.append(float(idx.mean())+171)
    return out
side_px={0:side_rows(30,66),1:side_rows(958,994)}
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
# ================= ФИЗИКА
S=M(); body={}
for j in range(J0,NZ+1):
    for i in range(I0,I1+1): body[(i,j)]=S.vt((gx[i],0.0,gz[j]),uvb(gx[i],gz[j]))
for j in range(J0,NZ):
    for i in range(I0,I1):
        p,q,r_,s_=body[(i,j)],body[(i+1,j)],body[(i+1,j+1)],body[(i,j+1)]
        if (i+j)%2: S.tri(p,q,r_); S.tri(p,r_,s_)
        else: S.tri(p,q,s_); S.tri(q,r_,s_)
pin=[]; heavy=[]
def tab_row(s,Sap,back):
    # строка текстуры по пути вдоль петли (s от верхнего края полотна)
    return (171-157*s/Sap) if s>=0 else (171-s*PXZ)
for tx in TX:
    bz=barz(tx)
    lo=max(i for i in range(I0,I1+1) if gx[i]<=tx-4.4); hi=min(i for i in range(I0,I1+1) if gx[i]>=tx+4.4)
    cols=list(range(lo,hi+1))
    xs=[gx[i] for i in cols]
    path=[]
    for k in range(1,8):
        s_=k/7; path.append((-TR*ease(s_), ZT+(bz-ZT)*s_, 0))
    for k in range(1,16):
        ang=math.pi-math.pi*k/16
        path.append((TR*math.cos(ang), bz+TR*math.sin(ang), 1 if abs(math.degrees(ang)-90)<12 else 0))
    for k in range(0,9):
        s_=k/8; path.append((TR-(TR-0.5)*ease(s_), bz+(ZT-3.6-bz)*s_, 0))
    # длины: от полотна до вершины и от свободного конца до вершины
    pts=[(0.0,ZT)]+[(p[0],p[1]) for p in path]
    L=[0.0]
    for a in range(1,len(pts)): L.append(L[-1]+math.dist(pts[a],pts[a-1]))
    apex=1+7+7                      # индекс вершины дуги в pts (k=8 дуги)
    Sap=L[apex]; Lend=L[-1]
    prev=[body[(i,NZ)] for i in cols]; heavy+=[p[0] for p in prev]
    for a,(y,z,p) in enumerate(path):
        idx=a+1
        if idx<=apex: row=tab_row(L[idx],Sap,False); sh=0.0
        else:
            sb=(Lend-L[idx])-(Lend-L[apex])+Sap   # симметрично от вершины
            row=tab_row(Sap-(L[idx]-L[apex]),Sap,True); sh=1.0
        row_v=[]
        for x in xs:
            vi=S.v((x,y,z)); ti=S.t(UV(pu(x),row,sh)); row_v.append((vi,ti))
        if idx==apex:      # шов: вершина дуги получает вторую UV для задней половины
            seam=[(vi,S.t(UV(pu(x),row,1.0))) for (vi,_),x in zip(row_v,xs)]
        for c in range(len(xs)-1):
            S.tri(prev[c],prev[c+1],row_v[c+1]); S.tri(prev[c],row_v[c+1],row_v[c])
        heavy+=[q[0] for q in row_v]
        if p: pin+=[q[0] for q in row_v]
        prev=seam if idx==apex else row_v
# тесьма и кисти
ROWS=[1.3,2.6,3.9,5.0]; HW=0.4; BR=0.7
def ribbon(top,tpos,bot,bpos,flip=False):
    i=j=0
    while i<len(top)-1 or j<len(bot)-1:
        if j>=len(bot)-1 or (i<len(top)-1 and tpos[i+1]<=bpos[j+1]):
            S.tri(*( (top[i+1],top[i],bot[j]) if flip else (top[i],top[i+1],bot[j]) )); i+=1
        else:
            S.tri(*( (bot[j+1],top[i],bot[j]) if flip else (top[i],bot[j+1],bot[j]) )); j+=1
tassels=[]   # dict: kind, xc,yc,ztop(3D), attach(va,vb), uvfun
zbr=zb0-BR; rbr=pr(zb0)+BR*PXZ          # строка тесьмы снизу
tid=[body[(i,J0)] for i in range(I0,I1+1)]; tpos=[gx[i] for i in range(I0,I1+1)]
bid=[];bpos=[]
def bv(p,uv): q=S.vt(p,uv); heavy.append(q[0]); return q
bid.append(bv((xb0,0.0,zbr),UV(pu(xb0),rbr))); bpos.append(xb0)
for px in bot_px:
    xc=XL+(px-32)/PXX
    if xc-HW<xb0+0.2 or xc+HW>xb1-0.2: continue
    l=bv((xc-HW,0.0,zbr),UV(px-8,rbr)); r=bv((xc+HW,0.0,zbr),UV(px+8,rbr))
    bid+=[l,r]; bpos+=[xc-HW,xc+HW]
    tassels.append(dict(kind='b',xc=xc,yc=0.0,zt=zbr,att=(l,r),px=px,row0=rbr))
bid.append(bv((xb1,0.0,zbr),UV(pu(xb1),rbr))); bpos.append(xb1)
ribbon(tid,tpos,bid,bpos)
for sd,ie,sg in ((0,I0,-1),(1,I1,1)):
    js=list(range(J0+1,NZ+1))
    tid=[body[(ie,j)] for j in js]; tpos=[gz[j] for j in js]
    xbr=gx[ie]+sg*BR; cbr=pu(xbr)
    bid=[bv((xbr,0.0,gz[J0+1]),UV(cbr,pr(gz[J0+1])))]; bpos=[gz[J0+1]]
    k=0
    for row in sorted(side_px[sd],reverse=True):       # снизу вверх
        zc=ZT-(row-171)/PXZ
        if zc-HW<gz[J0+1]+0.2 or zc+HW>ZT-0.5: continue
        lo=bv((xbr,0.0,zc-HW),UV(cbr,row+8)); hi=bv((xbr,0.0,zc+HW),UV(cbr,row-8))
        bid+=[lo,hi]; bpos+=[zc-HW,zc+HW]
        yc=0.32 if k%2 else -0.32; k+=1
        tassels.append(dict(kind='s',side=sd,xc=xbr+sg*0.45,yc=yc,zt=zc,att=(lo,hi),row=row,c0=cbr,sg=sg,xa=xbr))
    bid.append(bv((xbr,0.0,ZT-0.3),UV(cbr,pr(ZT-0.3)))); bpos.append(ZT-0.3)
    ribbon(tid,tpos,bid,bpos,flip=(sd==1))
def tas_uv(t,dz,side):   # UV точки маятника: dz вдоль кисти (0..5), side -1/+1 поперёк
    if t['kind']=='b': return UV(t['px']+8*side, t['row0']+(1975-t['row0'])*dz/5.0)
    c=t['c0']; tip=33.0 if t['side']==0 else 991.0
    return UV(c+(tip-c)*dz/5.0, t['row']-8*side*(1 if t['side']==0 else -1))
for t in tassels:
    prev=t['att']
    for dz in ROWS:
        l=S.vt((t['xc']-HW,t['yc'],t['zt']-dz),tas_uv(t,dz,-1)); r=S.vt((t['xc']+HW,t['yc'],t['zt']-dz),tas_uv(t,dz,1))
        heavy+=[l[0],r[0]]
        S.tri(prev[0],l,r); S.tri(prev[0],r,prev[1]); prev=(l,r)
# порядок вершин = порядок первого появления в треугольниках (так их нумерует импорт ткани)
order=[];seen=set()
for tr in S.F:
    for v,t in tr:
        if v not in seen: seen.add(v); order.append(v)
newi={o:k for k,o in enumerate(order)}
S2=M(); S2.V=[S.V[o] for o in order]; S2.N=[S.N[o] for o in order]; S2.T=S.T
S2.F=[tuple((newi[v],t) for v,t in tr) for tr in S.F]
wobj('std/SM_Std_ClothSim.obj',[(S2,'Std_Cloth')])
json.dump({'pin':sorted(newi[v] for v in set(pin)),'heavy':sorted(newi[v] for v in set(heavy)),'nverts':len(S.V)},open('std/sim_idx.json','w'))
print('tassels',len(tassels),'sim verts',len(S.V),'pin',len(set(pin)),'heavy',len(set(heavy)))
# ================= ОТРИСОВКА
step=0.6
nxb=round((xb1-xb0)/step); nzb=round((ZT-zb0)/step)
def bgrid(m,y,nrm):
    idx=[[m.vt((xb0+(xb1-xb0)*a/nxb,y,zb0+(ZT-zb0)*b/nzb),uvb(xb0+(xb1-xb0)*a/nxb,zb0+(ZT-zb0)*b/nzb),nrm) for a in range(nxb+1)] for b in range(nzb+1)]
    for b in range(nzb):
        for a in range(nxb):
            p,q,r_,s_=idx[b][a],idx[b][a+1],idx[b+1][a+1],idx[b+1][a]
            if (a+b)%2: m.tri(p,q,r_); m.tri(p,r_,s_)
            else: m.tri(p,q,s_); m.tri(q,r_,s_)
FR=M(); bgrid(FR,-TH,(0,-1,0))
BK=M(); bgrid(BK,TH,(0,1,0))
per=[]
for a in range(nxb+1): per.append((xb0+(xb1-xb0)*a/nxb, zb0, (0,0,-1)))
for b in range(1,nzb+1): per.append((xb1, zb0+(ZT-zb0)*b/nzb, (1,0,0)))
for a in range(nxb-1,-1,-1): per.append((xb0+(xb1-xb0)*a/nxb, ZT, (0,0,1)))
for b in range(nzb-1,0,-1): per.append((xb0, zb0+(ZT-zb0)*b/nzb, (-1,0,0)))
per.append(per[0]); pp=None
for (x,z,n_) in per:
    f_=BK.vt((x,-TH,z),uvb(x,z),n_); b2=BK.vt((x,TH,z),uvb(x,z),n_)
    if pp: BK.tri(pp[0],f_,b2); BK.tri(pp[0],b2,pp[1])
    pp=(f_,b2)
# петли (объёмные), UV как у физики
TB=M(); W=8.0; r0=TT/2; Y0=0.33; ZLOW=ZT-3.8
def stadium(nf=7,nc=5):
    pts=[]; hw=W/2-r0
    for i in range(nf+1): x=-hw+2*hw*i/nf; pts.append((x,r0,0,1))
    for i in range(1,nc): a=math.pi/2-math.pi*i/nc; pts.append((hw+r0*math.cos(a),r0*math.sin(a),math.cos(a),math.sin(a)))
    for i in range(nf+1): x=hw-2*hw*i/nf; pts.append((x,-r0,0,-1))
    for i in range(1,nc): a=-math.pi/2-math.pi*i/nc; pts.append((-hw+r0*math.cos(a),r0*math.sin(a),math.cos(a),math.sin(a)))
    pts.append(pts[0]); return pts
SEC=stadium()
random.seed(5)
for k,tx in enumerate(TX):
    bz=barz(tx); ph=random.uniform(0,6.28)
    path=[]
    for i in range(15): s=i/14; e=ease(s); path.append((-(Y0+(TR-Y0)*e), ZLOW+(bz-ZLOW)*s))
    for i in range(1,24): a=math.pi-math.pi*i/24; path.append((TR*math.cos(a), bz+TR*math.sin(a)))
    for i in range(15): s=1-i/14; e=ease(s); path.append(((Y0+(TR-Y0)*e), ZLOW+(bz-ZLOW)*s))
    L=[0.0]
    for i in range(1,len(path)): L.append(L[-1]+math.dist(path[i],path[i-1]))
    ap=14+12; L0=(ZT-ZLOW)/(bz-ZLOW)*L[14] if False else None
    # где передняя нога пересекает верх полотна (z=252)
    def cross(seq):
        for i in range(1,len(seq)):
            if path[seq[i]][1]>=ZT>path[seq[i-1]][1] or path[seq[i]][1]>=ZT and path[seq[i-1]][1]<ZT:
                a,b=seq[i-1],seq[i]; f=(ZT-path[a][1])/(path[b][1]-path[a][1]); return L[a]+(L[b]-L[a])*f
        return L[seq[0]]
    Lf=cross(list(range(0,ap+1))); Sap=L[ap]-Lf
    Lb=L[-1]-cross(list(range(len(path)-1,ap-1,-1))[::-1][::-1]) if False else None
    # задняя нога: расстояние от конца
    back=list(range(len(path)-1,ap-1,-1))
    Lback=[L[-1]-L[i] for i in range(len(path))]
    Lfb=None
    for i in range(1,len(back)):
        a,b=back[i-1],back[i]
        if path[b][1]>=ZT>path[a][1]:
            f=(ZT-path[a][1])/(path[b][1]-path[a][1]); Lfb=Lback[a]+(Lback[b]-Lback[a])*f; break
    Sapb=Lback[ap]-Lfb
    rings=[]
    for i,(y,z) in enumerate(path):
        a_=path[max(i-1,0)]; b_=path[min(i+1,len(path)-1)]
        ty,tz=b_[0]-a_[0],b_[1]-a_[1]; tl=math.hypot(ty,tz); ty/=tl; tz/=tl
        ny,nz=-tz,ty; cz=(bz+ZLOW)/2
        if (y)*ny+(z-cz)*nz<0: ny,nz=-ny,-nz
        tpar=L[i]/L[-1]; bulge=0.10*math.sin(tpar*math.pi*3+ph); wide=1.0+0.04*(1-math.sin(tpar*math.pi))
        verts=[]
        for (dx,dn,nx_,nn) in SEC:
            X=tx+dx*wide; Y=y+ny*(dn+bulge*0.3); Z=z+nz*(dn+bulge*0.3)
            nv=(nx_,ny*nn,nz*nn); nl=math.sqrt(sum(c*c for c in nv)) or 1
            verts.append(TB.v((X,Y,Z),tuple(c/nl for c in nv)))
        def uvs(back_):
            out=[]
            for (dx,dn,nx_,nn) in SEC:
                X=tx+dx*wide
                if back_: s=Sapb-(Lback[i]-Lfb); row=tab_row(Sapb-s if False else (Lback[i]-Lfb),Sapb,True); sh=1.0
                else: row=tab_row(L[i]-Lf,Sap,False); sh=0.0
                out.append(TB.t(UV(pu(X),row,sh)))
            return out
        if i<ap: rings.append([(v,t) for v,t in zip(verts,uvs(False))])
        elif i>ap: rings.append([(v,t) for v,t in zip(verts,uvs(True))])
        else:
            rings.append(([(v,t) for v,t in zip(verts,uvs(False))],[(v,t) for v,t in zip(verts,uvs(True))]))
    for i in range(len(rings)-1):
        A_=rings[i][1] if i==ap else rings[i]
        B_=rings[i+1][0] if i+1==ap else rings[i+1]
        for s in range(len(SEC)-1):
            TB.tri(A_[s],B_[s],B_[s+1]); TB.tri(A_[s],B_[s+1],A_[s+1])
    for ring,flip in ((rings[0],False),(rings[-1],True)):
        c=ring[0]
        for s in range(1,len(ring)-2):
            if flip: TB.tri(c,ring[s],ring[s+1])
            else: TB.tri(c,ring[s+1],ring[s])
# объёмные кисти
TS=M()
def tube(pts,rads,uvs,seg,cap=True):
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
            rg.append(TS.vt(tuple(p[k]+d[k]*rads[i] for k in range(3)),uvs[i](an),tuple(d)))
        rings.append(rg)
    for i in range(len(rings)-1):
        for s in range(seg):
            a,b=rings[i][s],rings[i][(s+1)%seg]; c,d=rings[i+1][(s+1)%seg],rings[i+1][s]
            TS.tri(a,b,c); TS.tri(a,c,d)
    if cap:
        c=TS.vt(pts[-1],uvs[-1](0),(0,0,-1))
        for s in range(seg): TS.tri(rings[-1][s],rings[-1][(s+1)%seg],c)
def tuv(t,dz,wob):      # UV внутри области маятника (wob — смещение поперёк, -1..1)
    if t['kind']=='b': return UV(t['px']+2.5*wob, t['row0']+(1975-t['row0'])*min(dz,5.0)/5.0)
    c=t['c0']; tip=33.0 if t['side']==0 else 991.0
    return UV(c+(tip-c)*min(dz,5.0)/5.0, t['row']+2.5*wob)
for t in tassels:
    xc,yc,zt=t['xc'],t['yc'],t['zt']
    xa=t['xa'] if t['kind']=='s' else xc
    za=zt
    tube([(xa,0.0,za+0.05),((xa+xc)/2,yc/2,za-0.25),(xc,yc,zt-0.5)],[0.09,0.09,0.11],
         [lambda an,t=t:tuv(t,0.15,math.cos(an)*0.3)]*3,6,cap=False)
    hp=[];hr=[];hu=[]
    for k in range(9):
        q=k/8; z=zt-0.5-1.15*q
        r=0.16+0.22*math.sin(math.pi*min(1,q*1.1))**0.7
        if k==8: r=0.2
        hp.append((xc,yc,z)); hr.append(r); hu.append(lambda an,t=t,dz=0.5+1.15*q: tuv(t,dz,math.cos(an)))
    tube(hp,hr,hu,10)
    L0=3.1+random.uniform(-0.25,0.25)
    for qn in range(9):
        an0=2*math.pi*qn/9+random.uniform(-0.2,0.2); Lq=L0*random.uniform(0.88,1.05)
        rt=0.12; rb=0.3+random.uniform(0,0.12)
        pts=[];rr=[];uu=[]
        for k in range(6):
            q=k/5; rad=rt+(rb-rt)*q; dz=1.6+Lq*q
            pts.append((xc+rad*math.cos(an0),yc+rad*math.sin(an0),zt-dz)); rr.append(0.065 if k<5 else 0.04)
            uu.append(lambda an,t=t,dz=dz,w=math.cos(an0): tuv(t,dz,w))
        tube(pts,rr,uu,4)
wobj('std/SM_Std_ClothRender.obj',[(FR,'Std_Cloth'),(BK,'Std_Back'),(TB,'Std_Tab'),(TS,'Std_Tassel')])
print('render verts',len(FR.V)+len(BK.V)+len(TB.V)+len(TS.V),'tris',len(FR.F)+len(BK.F)+len(TB.F)+len(TS.F))
