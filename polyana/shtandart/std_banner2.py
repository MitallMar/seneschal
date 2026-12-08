# Полотнище под текстуру художника: UV в пространстве картинки, бахрома нарезана полосками (своя физика),
# петли повторяют форму объёмных петель, закреплена узкая полоска на верху перекладины.
import json, math
XL,XR,ZB,ZT=-43.0,43.0,134.0,252.0
TX=[-28.6,-10.1,10.1,28.6]; TW=8.0
BARZ=262.0; BARR=1.7; BARL=96.0; T=0.55; TR=BARR+T/2+0.08
def barz(x): return BARZ+0.25*math.sin(3.1*(x+BARL/2)/BARL)
def ease(s): return s*s*(3-2*s)
def uv(x,z):   # картинка 1024x2048: полотнище с бахромой x 32..992, y 171..1975
    U=(32+(x-XL)/(XR-XL)*960)/1024.0
    V=(171+(ZT-z)/(ZT-ZB)*1804)/2048.0
    return (U,1.0-V)
SIDE_I=2; BOT_J=3          # бахрома: 2 столбца по бокам (3 см), 3 ряда снизу (4.5 см)
def wobj(path,objs):
    off=0
    with open(path,'w') as f:
        f.write("mtllib %s.mtl\no %s\n"%(path.split('/')[-1][:-4],path.split('/')[-1][:-4]))
        for o in objs:
            for p in o[0]: f.write("v %.4f %.4f %.4f\n"%p)
        for o in objs:
            for t in o[1]: f.write("vt %.6f %.6f\n"%t)
        for o in objs:
            nn=o[4] if len(o)>4 else [(0,-1,0)]*len(o[0])
            for n in nn: f.write("vn %.4f %.4f %.4f\n"%tuple(n))
        for o in objs:
            v,u_,fc,m=o[:4]
            f.write("usemtl %s\n"%m)
            for t in fc: f.write("f "+" ".join("%d/%d/%d"%(i+1+off,i+1+off,i+1+off) for i in t)+"\n")
            off+=len(v)
    open(path[:-4]+'.mtl','w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n"%m for m in sorted({o[3] for o in objs})))

def build(step, eps, sim):
    NX=round((XR-XL)/1.5); NZ=round((ZT-ZB)/1.5)        # линии разрезов — по физической сетке
    gx=[XL+(XR-XL)*i/NX for i in range(NX+1)]; gz=[ZB+(ZT-ZB)*j/NZ for j in range(NZ+1)]
    V=[];UV=[];F=[]
    def add(x,z):
        V.append((x,0.0,z)); UV.append(uv(x,z)); return len(V)-1
    def grid(x0,x1,z0,z1,nx,nz,share=None):
        # share: dict (ix,iz)->index для общих вершин
        idx=[[None]*(nx+1) for _ in range(nz+1)]
        for b in range(nz+1):
            for a in range(nx+1):
                if share and (a,b) in share: idx[b][a]=share[(a,b)]; continue
                idx[b][a]=add(x0+(x1-x0)*a/nx, z0+(z1-z0)*b/nz)
        for b in range(nz):
            for a in range(nx):
                p,q,r_,s_=idx[b][a],idx[b][a+1],idx[b+1][a+1],idx[b+1][a]
                F.extend([(p,q,r_),(p,r_,s_)] if (a+b)%2 else [(p,q,s_),(q,r_,s_)])
        return idx
    xb0,xb1=gx[SIDE_I],gx[NX-SIDE_I]; zb0=gz[BOT_J]
    if sim:
        body={}
        for j in range(BOT_J,NZ+1):
            for i in range(SIDE_I,NX-SIDE_I+1): body[(i,j)]=add(gx[i],gz[j])
        for j in range(BOT_J,NZ):
            for i in range(SIDE_I,NX-SIDE_I):
                p,q,r_,s_=body[(i,j)],body[(i+1,j)],body[(i+1,j+1)],body[(i,j+1)]
                F.extend([(p,q,r_),(p,r_,s_)] if (i+j)%2 else [(p,q,s_),(q,r_,s_)])
        corner={}
        # боковые полоски: каждая между рядами j и j+1, свои вершины снаружи
        for side in (0,1):
            for j in range(BOT_J,NZ):
                cols=range(0,SIDE_I+1) if side==0 else range(NX-SIDE_I,NX+1)
                vid={}
                for i in cols:
                    for jj in (j,j+1):
                        if (i,jj) in body: vid[(i,jj)]=body[(i,jj)]
                        else: vid[(i,jj)]=add(gx[i],gz[jj])
                cl=list(cols)
                for a in range(len(cl)-1):
                    i0,i1=cl[a],cl[a+1]
                    p,q,r_,s_=vid[(i0,j)],vid[(i1,j)],vid[(i1,j+1)],vid[(i0,j+1)]
                    F.extend([(p,q,r_),(p,r_,s_)])
                if j==BOT_J:
                    for i in cols: corner[(i,BOT_J)]=vid[(i,BOT_J)]
        # нижние полоски: каждая между столбцами i и i+1, свои вершины ниже ряда BOT_J
        for i in range(NX):
            vid={}
            for ii in (i,i+1):
                for jj in range(BOT_J+1):
                    if jj==BOT_J: vid[(ii,jj)]=body.get((ii,jj), corner.get((ii,jj)))
                    else: vid[(ii,jj)]=add(gx[ii],gz[jj])
            for jj in range(BOT_J):
                p,q,r_,s_=vid[(i,jj)],vid[(i+1,jj)],vid[(i+1,jj+1)],vid[(i,jj+1)]
                F.extend([(p,q,r_),(p,r_,s_)])
        return V,UV,F,body,NX,NZ,gx,gz
    # отрисовка: тело сплошной сеткой, бахрома кусками с зазором eps у разрезов
    nxb=round((xb1-xb0)/step); nzb=round((ZT-zb0)/step)
    grid(xb0,xb1,zb0,ZT,nxb,nzb)
    ns=max(2,round((gx[SIDE_I]-XL)/step))
    for j in range(BOT_J,NZ):
        z0=gz[j]+(eps if j>BOT_J else 0); z1=gz[j+1]-(eps if j+1<NZ else 0)
        nz_=max(2,round((z1-z0)/step))
        grid(XL,gx[SIDE_I],z0,z1,ns,nz_); grid(gx[NX-SIDE_I],XR,z0,z1,ns,nz_)
    nb=max(2,round((gz[BOT_J]-ZB)/step))
    for i in range(NX):
        x0=gx[i]+(eps if i>0 else 0); x1=gx[i+1]-(eps if i+1<NX else 0)
        grid(x0,x1,ZB,gz[BOT_J],max(2,round((x1-x0)/step)),nb)
    return V,UV,F

V,UV,F,body,NX,NZ,gx,gz=build(1.5,0,True)
# петли в физике (как в std_cloth4)
pin=[]; tab=[]
for tx in TX:
    bz=barz(tx)
    cols=[i for i in range(NX+1) if abs(gx[i]-tx)<=TW/2+0.01]
    xs=[gx[i] for i in cols]
    path=[]
    for k in range(1,8):
        s_=k/7; path.append((-TR*ease(s_), ZT+(bz-ZT)*s_, False))
    for k in range(1,16):
        ang=math.pi-math.pi*k/16
        path.append((TR*math.cos(ang), bz+TR*math.sin(ang), abs(math.degrees(ang)-90)<12))
    for k in range(0,7):
        s_=k/6; path.append((TR-(TR-0.45)*ease(s_), bz+(ZT+1.0-bz)*s_, False))
    prev=[body[(i,NZ)] for i in cols]; tab+=prev
    for (y,z,p) in path:
        row=[]
        for x in xs:
            V.append((x,y,z)); UV.append(uv(x,ZT)); row.append(len(V)-1)
        for c in range(len(xs)-1):
            a_,b_,cc,d=prev[c],prev[c+1],row[c+1],row[c]
            F.extend([(a_,b_,cc),(a_,cc,d)])
        tab+=row; prev=row
        if p: pin+=row
wobj('std/SM_Std_ClothSim.obj',[(V,UV,F,'Std_Cloth')])
json.dump({'pin':pin,'tab':sorted(set(tab)),'nverts':len(V)},open('std/sim_idx.json','w'))
print('sim verts',len(V),'tris',len(F),'pin',len(pin),'tab',len(set(tab)))
V2,UV2,F2=build(0.6,0.03,False)
TV=[];TUV=[];TF=[];TN=[]
for l in open('std/SM_Std_Tabs.obj'):
    s=l.split()
    if not s: continue
    if s[0]=='v': TV.append(tuple(map(float,s[1:4])))
    elif s[0]=='vn': TN.append(tuple(map(float,s[1:4])))
    elif s[0]=='vt': TUV.append(tuple(map(float,s[1:3])))
    elif s[0]=='f': TF.append(tuple(int(x.split('/')[0])-1 for x in s[1:]))
wobj('std/SM_Std_ClothRender.obj',[(V2,UV2,F2,'Std_Cloth'),(TV,TUV,TF,'Std_Tab',TN)])
print('render verts',len(V2)+len(TV))
