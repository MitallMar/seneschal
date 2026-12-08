import numpy as np, collections
def load(p):
    V=[];T=[];F=[];mats=[];cur=None
    for l in open(p):
        s=l.split()
        if not s: continue
        if s[0]=='v': V.append(list(map(float,s[1:4])))
        elif s[0]=='vt': T.append(list(map(float,s[1:3])))
        elif s[0]=='usemtl': cur=s[1]
        elif s[0]=='f':
            F.append([tuple(int(x)-1 for x in c.split('/')[:2]) for c in s[1:]]); mats.append(cur)
    return np.array(V),np.array(T),F,mats
SV,ST,SF,_=load('std/SM_Std_ClothSim.obj')
RV,RT,RF,RM=load('std/SM_Std_ClothRender.obj')
# spatial hash of sim tris in UV
cell=0.004; grid=collections.defaultdict(list)
tri2=[]
for k,f in enumerate(SF):
    uv=np.array([ST[t] for _,t in f]); P=np.array([SV[v] for v,_ in f]); tri2.append((uv,P))
    mn=uv.min(0);mx=uv.max(0)
    for i in range(int(mn[0]//cell),int(mx[0]//cell)+1):
        for j in range(int(mn[1]//cell),int(mx[1]//cell)+1): grid[(i,j)].append(k)
def locate(u):
    best=None
    for k in grid.get((int(u[0]//cell),int(u[1]//cell)),[]):
        uv,P=tri2[k]
        a,b,c=uv; v0=b-a; v1=c-a; v2=u-a
        d=v0[0]*v1[1]-v1[0]*v0[1]
        if abs(d)<1e-14: continue
        l1=(v2[0]*v1[1]-v1[0]*v2[1])/d; l2=(v0[0]*v2[1]-v2[0]*v0[1])/d; l0=1-l1-l2
        if min(l0,l1,l2)>=-1e-6: return P[0]*l0+P[1]*l1+P[2]*l2
    return None
stat=collections.defaultdict(lambda:[0,0,[]])
seen=set()
for f,m in zip(RF,RM):
    for v,t in f:
        if (v,t) in seen: continue
        seen.add((v,t))
        q=locate(RT[t]); st=stat[m]
        if q is None: st[1]+=1
        else: st[0]+=1; st[2].append(np.linalg.norm(q-RV[v]))
for m,(ok,miss,d) in stat.items():
    d=np.array(d) if d else np.array([0])
    print(m,'inside',ok,'outside',miss,'dist med %.2f p95 %.2f max %.2f'%(np.median(d),np.percentile(d,95),d.max()))
bad=[]
seen=set()
for f,m in zip(RF,RM):
    if m!='Std_Tab': continue
    for v,t in f:
        if (v,t) in seen: continue
        seen.add((v,t)); q=locate(RT[t])
        if q is not None and np.linalg.norm(q-RV[v])>2: bad.append((round(RT[t][0],3),round((1-RT[t][1])*2048),round(RV[v][0],1),round(RV[v][1],2),round(RV[v][2],1),round(float(np.linalg.norm(q-RV[v])),1)))
print('bad',len(bad)); print(bad[:12])
