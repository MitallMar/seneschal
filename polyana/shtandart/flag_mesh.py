import math, random
random.seed(3)
def write(path, V, UV, N, F, mat):
    with open(path,'w') as f:
        f.write("mtllib %s.mtl\no %s\n"%(path.split('/')[-1][:-4], mat))
        for v in V: f.write("v %.4f %.4f %.4f\n"%v)
        for t in UV: f.write("vt %.5f %.5f\n"%t)
        for n in N: f.write("vn %.4f %.4f %.4f\n"%n)
        f.write("usemtl %s\n"%mat)
        for tri in F: f.write("f "+" ".join("%d/%d/%d"%(i+1,i+1,i+1) for i in tri)+"\n")
    open(path[:-4]+'.mtl','w').write("newmtl %s\nKd 0.8 0.8 0.8\n"%mat)
# ---- flag: 150 x 100 cm in XZ plane, hoist edge at x=0, bottom z=0; normal -Y (one-sided, material two-sided)
NX,NZ=60,40; Wc,Hc=150.0,100.0
V=[];UV=[];N=[];F=[]
for j in range(NZ+1):
    for i in range(NX+1):
        x=Wc*i/NX; z=Hc*j/NZ
        V.append((x,0.0,z)); UV.append((i/NX, j/NZ)); N.append((0,-1,0))
idx=lambda i,j: j*(NX+1)+i
for j in range(NZ):
    for i in range(NX):
        a,b,c,d=idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1)
        if (i+j)%2: F+= [(a,b,c),(a,c,d)]
        else: F+= [(a,b,d),(b,c,d)]
write('flag/SM_Flag_Cloth.obj',V,UV,N,F,'Flag_Cloth')
print('flag verts',len(V),'tris',len(F))
# ---- pole: peeled wood, 330 cm (30 cm in ground), slight bend, taper, knob on top
R0,R1,L,Zb=3.0,2.3,330.0,-30.0
S,K=20,90
V=[];UV=[];N=[];F=[]
ph=[random.uniform(0,6.28) for _ in range(4)]
def center(t): return (0.8*math.sin(t*2.1+ph[0])-0.8*math.sin(ph[0]) , 0.6*math.sin(t*1.7+ph[1])-0.6*math.sin(ph[1]))
rings=[]
for k in range(K+1):
    t=k/K; z=Zb+L*t; r=R0+(R1-R0)*t
    cx,cy=center(t); ring=[]
    for s in range(S+1):
        a=2*math.pi*s/S
        rr=r*(1+0.04*math.sin(a*3+ph[2]+t*9)+0.025*math.sin(a*7+t*23+ph[3]))
        V.append((cx+rr*math.cos(a), cy+rr*math.sin(a), z)); N.append((math.cos(a),math.sin(a),0))
        UV.append((s/S, (z-Zb)/100.0)); ring.append(len(V)-1)
    rings.append(ring)
for k in range(K):
    for s in range(S):
        a,b,c,d=rings[k][s],rings[k][s+1],rings[k+1][s+1],rings[k+1][s]
        F+=[(a,b,c),(a,c,d)]
# knob: squashed sphere on top
cx,cy=center(1.0); top=Zb+L; RK=3.4
prev=rings[-1]
for m in range(1,9):
    th=m/8*math.pi/2; z=top+0.8+RK*1.1*math.sin(th); r=RK*math.cos(th) if m<8 else 0.01
    ring=[]
    for s in range(S+1):
        a=2*math.pi*s/S
        V.append((cx+r*math.cos(a), cy+r*math.sin(a), z)); N.append((math.cos(a)*math.cos(th),math.sin(a)*math.cos(th),math.sin(th)))
        UV.append((s/S*0.5, 3.4+m*0.01)); ring.append(len(V)-1)
    for s in range(S):
        F+=[(prev[s],prev[s+1],ring[s+1]),(prev[s],ring[s+1],ring[s])]
    prev=ring
write('flag/SM_Flag_Pole.obj',V,UV,N,F,'Flag_Pole')
print('pole verts',len(V),'tris',len(F), 'top', top)
