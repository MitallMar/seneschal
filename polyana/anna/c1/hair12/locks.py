t=np.linspace(0,1,38)[None,:,None]
def ease(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def spline(p):
    p=np.asarray(p,float)
    if p.ndim==2:p=p[None]
    u=t*(p.shape[1]-1)
    i=np.minimum(u.astype(int),p.shape[1]-2)
    u=u-i
    p=np.concatenate([p[:,:1],p,p[:,-1:]],axis=1)
    a,b,c,d=[p[:,i.ravel()+k] for k in range(4)]
    return b+.5*u*((c-a)+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a)))

def relax(x,n=3):
    x=x.copy()
    for _ in range(n):
        x[:,1:-1]=.25*(x[:,:-2]+2*x[:,1:-1]+x[:,2:])
    return x

def fit(x):
    x=x.copy()
    for row in x:
        row[0]=tree.find_nearest(Vector(row[0]))[0]
    for k in range(4):
        move=np.zeros_like(x)
        for i,row in enumerate(x):
            for j,v in enumerate(row[1:18],1):
                q,n,_,d=tree.find_nearest(Vector(v))
                lim=min(.5*j,1.25)
                if (Vector(v)-q).dot(n)<lim:
                    move[i,j]=np.array(q+n*(lim+.12))-v
        x+=move if k==3 else .55*move+.62*relax(move,2)
    return x

def add(label,x,material,lo=.072,hi=.122):
    x=fit(x)
    n=len(x)
    name='12 '+label+' '+material
    o=bpy.data.objects.new(name,bpy.data.hair_curves.new(name))
    sc.collection.objects.link(o)
    d=o.data
    d.add_curves([38]*n)
    d.position_data.foreach_set('vector',(x*.001).astype('f').ravel())
    attr=d.attributes.get('radius') or d.attributes.new('radius','FLOAT','POINT')
    dia=rng.uniform(lo,hi,(n,1,1))*(1-.955*t**2.25)*(.87+.13*ease(t/.105))
    attr.data.foreach_set('value',(dia*.0005).astype('f').ravel())
    d.materials.append(sc.objects[material].active_material)
    print(name,n,'length',np.percentile(np.linalg.norm(np.diff(x,axis=1),axis=2).sum(1),[0,50,100]),flush=True)

# Keep the entire 07 fine layer and all endpoints. Ease crossings within each
# fan of short bangs, progressively returning to the individual ends.
o=sc.objects['Pearl']
a,r=read(o)
short=np.linalg.norm(np.diff(a,axis=1),axis=2).sum(1)<.2
x=a[short].astype(float)*1000
idx=np.argsort(x[:,-1,0])
guide=np.empty_like(x)
for group in np.array_split(idx,11):
    guide[group]=x[group].mean(0)
blend=ease((t-.05)/.26)*ease((1-t)/.32)
y=relax(x,2)+.39*blend*(guide-x)
y[:,:5]=x[:,:5]
y[:,5:10]=x[:,5:10]+ease((t[:,5:10]-.11)/.14)*(y[:,5:10]-x[:,5:10])
a[short,5:-1]=y[:,5:-1]*.001
o.data.position_data.foreach_set('vector',a.ravel())
o.data.update_tag()
o.update_tag()
# Neighbouring ribbons: vary depth and end location together. Keep the
# lower trajectories outside the eye. Coordinates in millimetres.
inner=np.array([[12,-76,354],[6,-85,363],[-4,-103,358],[-14,-118,343],
    [-22,-124,326],[-29,-126,309],[-36,-126,296],[-43,-125,286],[-49,-124,279]])
outer=np.array([[7,-66,362],[-10,-80,370],[-35,-104,360],[-55,-115,339],
    [-65,-111,311],[-72,-105,284],[-79,-97,257],[-86,-92,227],[-90,-88,203]])
bands=[]
for u,n in [(.02,70),(.14,84),(.28,88),(.42,84),(.53,92),(.61,98),(.72,100),(.84,80),(.94,76)]:
    f=np.clip(rng.normal(u,.043,(n,1,1)),0,1)
    path=spline(inner+(outer-inner)*f)
    path[:,:,0]-=(5.4*np.sin(np.pi*f)*ease(t/.53))[:,:,0]
    path[:,:,1]-=(4*np.sin(np.pi*f)*np.sin(np.pi*t))[:,:,0]
    noise=rng.normal(size=(n,1,3))*[1.9,2.4,1.5]+spline(rng.normal(size=(n,6,3)))*[.68,.78,.62]
    bands.append(path+noise+rng.normal(size=(n,1,3))*[1.6,2.,5.4]*t**3)
add('Transition',np.concatenate(bands),'Pearl')
# Restore fine coverage along a few coherent short sections.
bands=[]
for group in np.array_split(idx,9):
    anchor=y[group].mean(0)
    n=48
    ribbon=anchor+.39*(y[rng.choice(group,n)]-anchor)
    bands.append(ribbon+rng.normal(size=(n,1,3))*[1.45,1.7,1.1]+spline(rng.normal(size=(n,5,3)))*[.6,.6,.7])
add('Fringe',np.concatenate(bands),'Pearl',.058,.102)
save('B')
# Follow each original spiral in its own moving frame.
gold=ref['Gold'].astype(float)*1000
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
sections=[]
for side in [-1,1]:
    src=gold[gold[:,0,0]*side>0]
    axis=relax(src.mean(0,keepdims=True),2)
    tangent=unit(np.gradient(axis,axis=1))
    v=unit(np.cross(tangent,[0,1,0]))
    w=np.cross(tangent,v)
    for lock in range(19):
        n=35
        angle=lock*2.4+side*(1.45*t-.65)+rng.normal(0,.115,(n,1,1))
        rad=(((lock+.7)/19)**.5*11+rng.normal(0,1.3,(n,1,1)))
        rad*=1. if side==1 else .98
        width=rad*(.31+.8*ease(t/.36)-.75*ease((t-.62)/.38))
        line=axis+width*(v*np.cos(angle)+w*np.sin(angle))
        line+=.27*(relax(src[rng.integers(len(src),size=n)])-axis)
        line+=rng.normal(size=(n,1,3))*[1.2,1.6,1.5]+spline(rng.normal(size=(n,7,3)))*.73
        line+=t**3*tangent*(rng.normal(0,5,(n,1,1))+rng.normal(2,7))
        sections.append(line)
add('Curl',np.concatenate(sections),'Gold',.078,.13)
save('C')

# Low swept fan. Move roots down the temporal slope and backwards.
sections=[]
for side in [-1,1]:
    near=np.array([[68,-48,338],[86,-47,330],[105,-40,320],[118,-29,319],
        [129,-13,332],[137,0,354],[136,13,378],[123,26,396],[101,36,411]],float)
    rear=np.array([[89,14,308],[98,12,306],[109,9,306],[120,6,311],
        [130,7,325],[137,12,347],[136,20,369],[124,27,389],[106,35,403]],float)
    for j in range(16):
        n=42
        f=np.clip(rng.normal((j+.25)/16,.045,(n,1,1)),0,1)
        p=spline(near+(rear-near)*f)
        p[:,:,0]=side*p[:,:,0]+4.7
        p[:,:,2]+=side*4.8*ease((t[:,:,0]-.45)/.55)
        wave=rng.normal(size=(1,1,3))*[2.2,2.1,2.45]+rng.normal(size=(n,1,3))*[1.55,1.72,1.8]
        p+=wave+spline(rng.normal(size=(n,7,3)))*.78
        p+=t**3*[-side,.4,.6]*(rng.normal(0,5,(n,1,1))+rng.normal(-3,4))
        sections.append(p)
add('Fan',np.concatenate(sections),'Gold',.074,.12)
save('D')
