import math, random
random.seed(21)
class Mesh:
    def __init__(s): s.V=[];s.UV=[];s.N=[];s.F=[]
    def v(s,p,uv,n): s.V.append(p); s.UV.append(uv); s.N.append(n); return len(s.V)-1
    def tri(s,a,b,c): s.F.append((a,b,c))
    def quad(s,a,b,c,d): s.F+= [(a,b,c),(a,c,d)]
def write(path, parts):
    # parts: list of (Mesh, material)
    off=0
    with open(path,'w') as f:
        f.write("mtllib %s.mtl\n"%path.split('/')[-1][:-4])
        for m,mat in parts:
            for p in m.V: f.write("v %.4f %.4f %.4f\n"%p)
        for m,mat in parts:
            for t in m.UV: f.write("vt %.5f %.5f\n"%t)
        for m,mat in parts:
            for n in m.N: f.write("vn %.4f %.4f %.4f\n"%n)
        for m,mat in parts:
            f.write("o %s\nusemtl %s\n"%(mat,mat))
            for tri in m.F: f.write("f "+" ".join("%d/%d/%d"%(i+1+off,i+1+off,i+1+off) for i in tri)+"\n")
            off+=len(m.V)
    open(path[:-4]+'.mtl','w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n"%mat for mat in sorted({p[1] for p in parts})))
def tube(m, path, radius, ring=14, uscale=1.0, vlen=100.0, rfun=None, cap=False):
    # path: list of points; radius const or rfun(t,a)
    L=[0.0]
    for i in range(1,len(path)): L.append(L[-1]+math.dist(path[i],path[i-1]))
    rings=[]
    for i,p in enumerate(path):
        a_=path[max(i-1,0)]; b_=path[min(i+1,len(path)-1)]
        t=[b_[k]-a_[k] for k in range(3)]; tl=math.sqrt(sum(x*x for x in t)) or 1; t=[x/tl for x in t]
        up=[0,0,1] if abs(t[2])<0.9 else [1,0,0]
        n1=[up[1]*t[2]-up[2]*t[1], up[2]*t[0]-up[0]*t[2], up[0]*t[1]-up[1]*t[0]]; l=math.sqrt(sum(x*x for x in n1)); n1=[x/l for x in n1]
        n2=[t[1]*n1[2]-t[2]*n1[1], t[2]*n1[0]-t[0]*n1[2], t[0]*n1[1]-t[1]*n1[0]]
        r_=[]
        for s in range(ring+1):
            a=2*math.pi*s/ring
            rr=rfun(i/(len(path)-1),a,L[i]) if rfun else radius
            d=[math.cos(a)*n1[k]+math.sin(a)*n2[k] for k in range(3)]
            r_.append(m.v(tuple(p[k]+d[k]*rr for k in range(3)), (s/ring*uscale, L[i]/vlen), tuple(d)))
        rings.append(r_)
    for i in range(len(rings)-1):
        for s in range(ring): m.quad(rings[i][s],rings[i][s+1],rings[i+1][s+1],rings[i+1][s])
    return rings
def sphere(m, c, r, seg=16, sq=1.0):
    rows=[]
    for i in range(seg//2+1):
        th=math.pi*i/(seg//2); row=[]
        for j in range(seg+1):
            ph=2*math.pi*j/seg
            d=(math.sin(th)*math.cos(ph), math.sin(th)*math.sin(ph), math.cos(th))
            row.append(m.v((c[0]+d[0]*r,c[1]+d[1]*r,c[2]+d[2]*r*sq),(j/seg,i/(seg//2)),d))
        rows.append(row)
    for i in range(len(rows)-1):
        for j in range(seg): m.quad(rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1])
# ---------------- layout (cm), banner plane y=0, pole behind at y=+4.5
FW,FH,FR=70.0,110.0,8.0        # fabric w,h, fringe band
XL,XR=-FW/2-FR, FW/2+FR         # -43..43
ZT=252.0; ZB=ZT-FH-FR           # 252 .. 134
BARZ=262.0; BARR=1.7; BARL=96.0
POLEY=4.5
# ---------------- cloth (grid 2 cm)
cl=Mesh(); NX=int((XR-XL)/2); NZ=int((ZT-ZB)/2)
for j in range(NZ+1):
    for i in range(NX+1):
        x=XL+(XR-XL)*i/NX; z=ZB+(ZT-ZB)*j/NZ
        cl.v((x,0.0,z),(i/NX,j/NZ),(0,-1,0))
for j in range(NZ):
    for i in range(NX):
        a=j*(NX+1)+i; b=a+1; c=b+NX+1; d=a+NX+1
        if (i+j)%2: cl.F+= [(a,b,c),(a,c,d)]
        else: cl.F+= [(a,b,d),(b,c,d)]
write('std/SM_Std_Cloth.obj',[(cl,'Std_Cloth')])
print('cloth', NX, NZ, len(cl.V))
# ---------------- pole (no knob), top at 300; spear finial separate (brass)
po=Mesh()
ph=[random.uniform(0,6.28) for _ in range(4)]
def pc(t): return (0.7*math.sin(t*2.1+ph[0])-0.7*math.sin(ph[0]+2.1), POLEY+0.5*math.sin(t*1.7+ph[1])-0.5*math.sin(ph[1]+1.7))
path=[]; K=90
for k in range(K+1):
    t=k/K; z=-30+330*t; cx,cy=pc(t); path.append((cx,cy,z))
tube(po,path,0,ring=20,uscale=1.0,vlen=100.0,rfun=lambda t,a,L:(3.0+(2.3-3.0)*t)*(1+0.04*math.sin(a*3+ph[2]+t*9)+0.025*math.sin(a*7+t*23+ph[3])))
write('std/SM_Std_Pole.obj',[(po,'Std_Wood')])
top=pc(1.0)
# ---------------- crossbar (dark wood) along X, in front of pole
ba=Mesh()
bpath=[(-BARL/2+BARL*i/40, 0.0, BARZ+0.25*math.sin(i/40*3.1)) for i in range(41)]
tube(ba,bpath,BARR,ring=16,uscale=1.0,vlen=60.0)
# lashing of bar to pole: rope coils
rp=Mesh()
for k in range(5):
    a0=k*0.9
    coil=[]
    for s in range(25):
        a=2*math.pi*s/24
        coil.append((-3.4+k*1.7*0.5+0.0, (POLEY+0.0)/2+math.cos(a)*(POLEY/2+2.4), BARZ+math.sin(a)*2.6))
    tube(rp,coil,0.45,ring=8,uscale=1,vlen=10)
# guy ropes from finial base to bar ends: 3-strand twisted look
def rope(a,b,sag,n=60):
    pts=[]
    for i in range(n+1):
        t=i/n; p=[a[k]+(b[k]-a[k])*t for k in range(3)]; p[2]-=sag*4*t*(1-t); pts.append(tuple(p))
    return pts
for sx in (-1,1):
    pts=rope((top[0]+sx*1.8, top[1]-0.5, 296.0),(sx*(BARL/2-3.0),0.0,BARZ+1.6),1.2)
    tube(rp,pts,0.55,ring=10,uscale=1,vlen=4,rfun=lambda t,a,L:0.55*(1+0.18*math.cos(3*a+L*2.2)))
# ---------------- tabs (4 loops of banner fabric) around bar; UV into plain fabric area
tb=Mesh()
TABW=5.0; TX=[-27.0,-9.5,9.5,27.0]; TR=BARR+0.35
u0,u1=0.16,0.22; v0,v1=0.70,0.84
for tx in TX:
    prof=[]
    # front leg up, around bar (from angle -90 front-bottom... going over top), back leg down
    for i in range(6): prof.append((-0.35, ZT-0.5+ (BARZ-ZT+0.5)*i/5*0.95))
    for i in range(1,23):
        a=math.pi*(1.0+ i/22*1.0)   # semicircle from front(y-) over top to back(y+)
        a=-math.pi/2 - math.pi*i/22 + math.pi    # param
    arc=[]
    for i in range(0,25):
        ang=math.radians(180-180*i/24)  # 180 (front, y-) -> 0 (back, y+), passing over top
        arc.append((TR*math.cos(ang)*-1*-1 if False else -TR*math.cos(math.radians(180*i/24)) , BARZ+TR*math.sin(math.radians(180*i/24))))
    pts=[(-TR, ZT+ (BARZ-ZT)*i/6) for i in range(6)]+arc+[(TR, BARZ-(BARZ-ZT)*i/6) for i in range(1,7)]
    Ls=[0]
    for i in range(1,len(pts)): Ls.append(Ls[-1]+math.dist(pts[i],pts[i-1]))
    rows=[]
    for i,(y,z) in enumerate(pts):
        row=[]
        for s in range(5):
            x=tx-TABW/2+TABW*s/4
            row.append(tb.v((x,y,z),(u0+(u1-u0)*s/4, v0+(v1-v0)*Ls[i]/Ls[-1]),(0,-1,0)))
        rows.append(row)
    for i in range(len(rows)-1):
        for s in range(4): tb.quad(rows[i][s],rows[i][s+1],rows[i+1][s+1],rows[i+1][s])
write('std/SM_Std_Tabs.obj',[(tb,'Std_Cloth')])
# ---------------- brass: bar end balls, spear finial with socket, tab plates with rivets
br=Mesh()
for sx in (-1,1):
    sphere(br,(sx*(BARL/2+2.4),0.0,BARZ+0.2),3.0,seg=20)
    tube(br,[(sx*(BARL/2-1.0),0,BARZ+0.2),(sx*(BARL/2+0.4),0,BARZ+0.2)],BARR+0.5,ring=16)
# finial: socket cylinder + bulb + leaf blade (lozenge cross-section)
tube(br,[(top[0],top[1],297.0),(top[0],top[1],306.0)],2.6,ring=18)
sphere(br,(top[0],top[1],308.0),2.9,seg=18,sq=0.8)
blade=[]
for i in range(30):
    t=i/29; z=310+22*t
    w=3.6*math.sin(math.pi*min(1,t*1.15))**0.8*(1-t)**0.25+0.05
    blade.append((z,w))
rows=[]
for z,w in blade:
    th=max(0.15,w*0.22)
    ring_=[(w,0),(0,th),(-w,0),(0,-th),(w,0)]
    row=[br.v((top[0]+a,top[1]+b,z),(k/4,(z-310)/22),(a/(w+1e-3),b/(th+1e-3),0)) for k,(a,b) in enumerate(ring_)]
    rows.append(row)
for i in range(len(rows)-1):
    for k in range(4): br.quad(rows[i][k],rows[i][k+1],rows[i+1][k+1],rows[i+1][k])
for tx in TX:
    # plate on front leg of tab
    y=-TR-0.12; zc=ZT+3.2; w,h=3.6,2.6
    a=br.v((tx-w/2,y,zc-h/2),(0,0),(0,-1,0)); b=br.v((tx+w/2,y,zc-h/2),(1,0),(0,-1,0)); c=br.v((tx+w/2,y,zc+h/2),(1,1),(0,-1,0)); d=br.v((tx-w/2,y,zc+h/2),(0,1),(0,-1,0))
    br.quad(a,b,c,d); br.quad(a,d,c,b)
    for rx in (-1,1):
        sphere(br,(tx+rx*1.05,y-0.05,zc),0.42,seg=10,sq=1.0)
write('std/SM_Std_Brass.obj',[(br,'Std_Brass')])
write('std/SM_Std_Bar.obj',[(ba,'Std_DarkWood')])
write('std/SM_Std_Rope.obj',[(rp,'Std_Rope')])
print('ok top', top, 'verts', len(po.V),len(ba.V),len(rp.V),len(tb.V),len(br.V))
