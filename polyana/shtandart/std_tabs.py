import math, random
src=open('std_mesh.py').read()
exec(src[:src.index('# ---------------- tabs')])
random.seed(5)
TX=[-28.6,-10.1,10.1,28.6]
TPX=[(148,238),(354,442),(579,668),(784,876)]
W=8.0; T=0.55; r=T/2
TR=BARR+T/2+0.08          # centreline radius around bar
ZLOW=ZT-3.8; Y0=0.33      # legs end sewn on the cloth top
U0S=[0.11,0.16,0.22,0.27]; V0=0.705
def barz(x): return BARZ+0.25*math.sin(3.1*(x+BARL/2)/BARL)
def stadium(nf=7, nc=5):
    # cross-section points (dx across width, dn along thickness normal), with outward 2D normal
    pts=[]
    hw=W/2-r
    for i in range(nf+1):            # outer face, -hw..hw, dn=+r
        x=-hw+2*hw*i/nf; pts.append((x, r, 0, 1))
    for i in range(1,nc):            # right edge
        a=math.pi/2-math.pi*i/nc; pts.append((hw+r*math.cos(a), r*math.sin(a), math.cos(a), math.sin(a)))
    for i in range(nf+1):            # inner face hw..-hw, dn=-r
        x=hw-2*hw*i/nf; pts.append((x,-r,0,-1))
    for i in range(1,nc):
        a=-math.pi/2-math.pi*i/nc; pts.append((-hw+r*math.cos(a), r*math.sin(a), math.cos(a), math.sin(a)))
    pts.append(pts[0]); return pts
SEC=stadium()
tb=Mesh()
for k,tx in enumerate(TX):
    bz=barz(tx); ph=random.uniform(0,6.28)
    path=[]
    # front leg: bottom (y=-Y0, ZLOW) up to (y=-TR, bz)
    N=14
    for i in range(N+1):
        s=i/N; e=s*s*(3-2*s)
        path.append((-(Y0+(TR-Y0)*e), ZLOW+(bz-ZLOW)*s))
    for i in range(1,24):
        a=math.pi-math.pi*i/24
        path.append((TR*math.cos(a), bz+TR*math.sin(a)))
    for i in range(N+1):
        s=1-i/N; e=s*s*(3-2*s)
        path.append(((Y0+(TR-Y0)*e), ZLOW+(bz-ZLOW)*s))
    L=[0.0]
    for i in range(1,len(path)): L.append(L[-1]+math.dist(path[i],path[i-1]))
    rings=[]
    for i,(y,z) in enumerate(path):
        a=path[max(i-1,0)]; b=path[min(i+1,len(path)-1)]
        ty,tz=b[0]-a[0],b[1]-a[1]; tl=math.hypot(ty,tz); ty/=tl; tz/=tl
        ny,nz=-tz,ty                        # normal in yz plane (outward from loop interior)
        # make the normal point away from the bar/cloth centre
        cy,cz=0.0,(bz+ZLOW)/2
        if (y-cy)*ny+(z-cz)*nz<0: ny,nz=-ny,-nz
        t=L[i]/L[-1]
        bulge=0.10*math.sin(t*math.pi*3+ph)       # a little uneven fabric
        wide=1.0+0.04*(1-math.sin(t*math.pi))     # slightly wider where sewn
        ring=[]
        for (dx,dn,nx_,nn) in SEC:
            X=tx+dx*wide; Y=y+ny*(dn+bulge*0.3); Z=z+nz*(dn+bulge*0.3)
            px0,px1=TPX[k][0]+4,TPX[k][1]-4
            u=(px0+(dx*wide+W/2)/W*(px1-px0))/1024.0
            Lm=L[-1]/2; m=L[i] if L[i]<=Lm else L[-1]-L[i]
            row=229-(229-14)*m/Lm; v=1.0-row/2048.0
            nv=(nx_, ny*nn, nz*nn); nl=math.sqrt(sum(c*c for c in nv)) or 1
            ring.append(tb.v((X,Y,Z),(u,v),tuple(c/nl for c in nv)))
        rings.append(ring)
    for i in range(len(rings)-1):
        for s in range(len(SEC)-1):
            tb.quad(rings[i][s],rings[i+1][s],rings[i+1][s+1],rings[i][s+1])
    # end caps (flat)
    for ring,flip in ((rings[0],False),(rings[-1],True)):
        c=ring[0]
        for s in range(1,len(ring)-2):
            if flip: tb.tri(c,ring[s],ring[s+1])
            else: tb.tri(c,ring[s+1],ring[s])
write('std/SM_Std_Tabs.obj',[(tb,'Std_Tab')])
# brass: end balls + finial (as before) + small rivets through tab legs instead of plates
br=Mesh()
for sx in (-1,1):
    sphere(br,(sx*(BARL/2+2.4),0.0,BARZ+0.2),3.0,seg=20)
    tube(br,[(sx*(BARL/2-1.0),0,BARZ+0.2),(sx*(BARL/2+0.4),0,BARZ+0.2)],BARR+0.5,ring=16)
tube(br,[(top[0],top[1],297.0),(top[0],top[1],306.0)],2.6,ring=18)
sphere(br,(top[0],top[1],308.0),2.9,seg=18,sq=0.8)
rows=[]
for i in range(30):
    t=i/29; z=310+22*t
    w=3.6*math.sin(math.pi*min(1,t*1.15))**0.8*(1-t)**0.25+0.05
    th=max(0.15,w*0.22)
    ring_=[(w,0),(0,th),(-w,0),(0,-th),(w,0)]
    rows.append([br.v((top[0]+a,top[1]+b,z),(k/4,(z-310)/22),(a/(w+1e-3),b/(th+1e-3),0)) for k,(a,b) in enumerate(ring_)])
for i in range(len(rows)-1):
    for k in range(4): br.quad(rows[i][k],rows[i][k+1],rows[i+1][k+1],rows[i+1][k])
for tx in TX:
    for sy in (-1,1):
        for rx in (-1,1):
            pass  # заклёпки убраны: петли теперь двигаются
write('std/SM_Std_Brass.obj',[(br,'Std_Brass')])
print('tabs', len(tb.V), len(tb.F), 'brass', len(br.V))
