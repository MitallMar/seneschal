# sim-сетка: полотнище 1.5 см + полоски петель над верхним краем (закреплены только у перекладины)
import json, math
XL,XR,ZB,ZT=-43.0,43.0,134.0,252.0
TX=[-27.0,-9.5,9.5,27.0]; TW=7.2; ZPIN=260.0
step=1.5
NX=round((XR-XL)/step); NZ=round((ZT-ZB)/step)
V=[];UV=[];F=[]
for j in range(NZ+1):
    for i in range(NX+1):
        x=XL+(XR-XL)*i/NX; z=ZB+(ZT-ZB)*j/NZ
        V.append((x,0.0,z)); UV.append((i/NX,j/NZ))
for j in range(NZ):
    for i in range(NX):
        a=j*(NX+1)+i; b=a+1; c=b+NX+1; d=a+NX+1
        F+= [(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)]
top0=NZ*(NX+1)
pin=[]; tab=[]
BARZ=262.0; BARR=1.7; BARL=96.0; T=0.55
TR=BARR+T/2+0.08
def barz(x): return BARZ+0.25*math.sin(3.1*(x+BARL/2)/BARL)
def ease(s): return s*s*(3-2*s)
for tx in TX:
    bz=barz(tx)
    cols=[i for i in range(NX+1) if abs(XL+(XR-XL)*i/NX-tx)<=TW/2+0.01]
    xs=[XL+(XR-XL)*i/NX for i in cols]
    path=[]   # (y,z,pinned)
    NF=7
    for k in range(1,NF+1):                 # передняя нога: от верха полотнища к перекладине
        s_=k/NF; path.append((-TR*ease(s_), ZT+(bz-ZT)*s_, False))
    NA=16
    for k in range(1,NA):                   # дуга над перекладиной, 180° -> 0°
        ang=math.pi-math.pi*k/NA
        path.append((TR*math.cos(ang), bz+TR*math.sin(ang), abs(math.degrees(ang)-90)<12))
    NB=6
    for k in range(0,NB+1):                 # задняя нога, свободный конец над полотнищем
        s_=k/NB; path.append((TR-(TR-0.45)*ease(s_), bz+(ZT+1.0-bz)*s_, False))
    prev=[top0+i for i in cols]; tab+=prev
    for (y,z,p) in path:
        row=[]
        for x in xs:
            V.append((x,y,z)); UV.append(((x-XL)/(XR-XL),1.0+(z-ZT)/(ZT-ZB))); row.append(len(V)-1)
        for c in range(len(xs)-1):
            a_,b_,cc,d=prev[c],prev[c+1],row[c+1],row[c]
            F.extend([(a_,b_,cc),(a_,cc,d)])
        tab+=row; prev=row
        if p: pin+=row
def wobj(path,objs):
    # objs: [(V,UV,F,mat)]
    off=0
    with open(path,'w') as f:
        f.write("mtllib %s.mtl\n"%path.split('/')[-1][:-4])
        for o in objs:
            for p in o[0]: f.write("v %.4f %.4f %.4f\n"%p)
        for o in objs:
            for t in o[1]: f.write("vt %.6f %.6f\n"%t)
        for o in objs:
            nn=o[4] if len(o)>4 else [(0,-1,0)]*len(o[0])
            for n in nn: f.write("vn %.4f %.4f %.4f\n"%tuple(n))
        for o in objs:
            v,uv,fc,m=o[:4]
            if off==0: f.write("o %s\n"%path.split('/')[-1][:-4])
            f.write("usemtl %s\n"%m)
            for t in fc: f.write("f "+" ".join("%d/%d/%d"%(i+1+off,i+1+off,i+1+off) for i in t)+"\n")
            off+=len(v)
    open(path[:-4]+'.mtl','w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n"%m for m in sorted({o[3] for o in objs})))
wobj('std/SM_Std_ClothSim.obj',[(V,UV,F,'Std_Cloth')])
json.dump({'pin':pin,'tab':sorted(set(tab)),'nverts':len(V)},open('std/sim_idx.json','w'))
print('sim verts',len(V),'pin',len(pin),pin[:6],'tab',len(set(tab)))
# render: полотнище 0.6 см + объёмные петли (из SM_Std_Tabs.obj, нормали берём оттуда же)
step=0.6
NX2=round((XR-XL)/step); NZ2=round((ZT-ZB)/step)
V2=[];UV2=[];F2=[]
for j in range(NZ2+1):
    for i in range(NX2+1):
        V2.append((XL+(XR-XL)*i/NX2,0.0,ZB+(ZT-ZB)*j/NZ2)); UV2.append((i/NX2,j/NZ2))
for j in range(NZ2):
    for i in range(NX2):
        a=j*(NX2+1)+i; b=a+1; c=b+NX2+1; d=a+NX2+1
        F2+= [(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)]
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
