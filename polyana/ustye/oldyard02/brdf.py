"""Build the common sRGB, normal and roughness/metallic texture library from CC0 scans."""
from pathlib import Path
import numpy as np, cv2 as cv, sys, json, hashlib, math
out=Path(sys.argv[1])/'materials';out.mkdir(parents=True,exist_ok=True)
src=Path(sys.argv[2])
local=Path('C:/Seneshal/Castle/Bedzin textures')
cv.setNumThreads(3)
np.random.seed(9743)
sources={}
def channel(path,size):
    a=cv.imread(str(path),cv.IMREAD_COLOR)
    assert a is not None, path
    return cv.resize(a,(size,size),interpolation=cv.INTER_AREA)[:,:,::-1].astype(np.float32)/255
def load(name,N):
    page=src/(name+'.json')
    if page.exists():
        rec=json.loads(page.read_text('utf8'));sources[name]=rec
        files={k:src/v['file'] for k,v in rec['maps'].items()}
        assert all(hashlib.sha256(files[k].read_bytes()).hexdigest()==v['sha256'] for k,v in rec['maps'].items())
    else:
        folder=local/name
        files={k:next(folder.glob('*'+part+'*.jpg'),None) for k,part in [('Diffuse','diff'),('nor_gl','nor_gl'),('Rough','rough'),('AO','_ao')]}
        sources[name]=dict(id=name,title=name,page='https://polyhaven.com/a/'+name,license='CC0',maps={k:dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for k,p in files.items() if p})
    c=channel(files['Diffuse'],N)
    n=channel(files['nor_gl'],N)*2-1 if files.get('nor_gl') else normal(c.mean(2),5)
    rough=channel(files['Rough'],N)[:,:,0] if files.get('Rough') else np.full(c.shape[:2],.83)
    ao=channel(files['AO'],N)[:,:,0] if files.get('AO') else np.ones(c.shape[:2],np.float32)
    return c,n,rough,ao
def save(path,A,quality):
    assert np.isfinite(A).all()
    pixels=np.rint(np.clip(A,0,1)*255).astype('uint8')
    assert cv.imwrite(str(path),pixels[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,quality,cv.IMWRITE_JPEG_SAMPLING_FACTOR,cv.IMWRITE_JPEG_SAMPLING_FACTOR_444])
def norm(n):
    n[:,:,2]=np.maximum(n[:,:,2],.18)
    return n/np.sqrt((n*n).sum(2,keepdims=True))
def normal(h,strength):
    return norm(np.stack([(np.roll(h,1,1)-np.roll(h,-1,1))*strength,(np.roll(h,-1,0)-np.roll(h,1,0))*strength,np.ones_like(h)],axis=2))
def rand(N,x,y=None):
    f=np.random.normal(0,1,(y or x,x)).astype('f')
    p=np.pad(f,2,mode='wrap')
    return cv.resize(p,((x+4)*N//x,((y or x)+4)*N//(y or x)),interpolation=cv.INTER_CUBIC)[2*N//(y or x):2*N//(y or x)+N,2*N//x:2*N//x+N]
def ramp(a,start,end):
    t=np.clip((a-start)/(end-start),0,1)
    return t*t*(3-2*t)
def wash(c,mask,colour):
    return c*(1-mask[:,:,None])+np.array(colour,dtype='f')*mask[:,:,None]
def make(key,name,W=1024,relief=1.,contrast=1.,detail=0.):
    c,n,g,ao=load(name,W);v=c.mean(2)
    u=rand(W,4)*.7+rand(W,16)*.34+rand(W,64)*.19+rand(W,256)*.09
    flow=rand(W,32,4)*.55+rand(W,128,16)*.31+rand(W,512,32)*.18
    g=np.clip(g,.08,.98);met=np.zeros_like(g)
    micro=(v-cv.GaussianBlur(v,(0,0),W*.008))
    L=(v-v.mean())/(v.std()+.01)
    c=np.clip((.7+np.clip(L,-3,2)*(.145*contrast)+.38*micro+detail*u)[:,:,None]+(c-v[:,:,None]-(c-v[:,:,None]).mean((0,1)))*.89,.07,.99)
    c*=np.clip(.24+.78*ao,.37,1)[:,:,None]
    n[:,:,:2]*=relief
    if key=='hewn':
        # Long open checks in the scan, lighter exposed strips and dark torn fibres.
        crack=ramp(-L+flow*.37,1.,2.2);polish=ramp(u*.82+flow*.34+L*.34,.57,1.76)
        c*=np.clip(1+.084*flow-.19*crack,.42,1.1)[:,:,None]
        c=wash(c,polish*.21,[.88,.86,.81])
        g=.73+.21*(g-g.mean())+.135*crack-.27*polish+.062*flow
    if key=='paint':
        wear=ramp(1.7*(v-v.mean())+u*.44+.23*flow,-.15,.62)
        c=wash(c*np.array([.56,.84,.83],dtype='f'),wear*.93,[.71,.49,.33])*(.87+.23*micro+.097*flow)[:,:,None]
        g=.49+.33*wear+np.clip(g-.5,-.35,.35)*.27
    if key in ['wall','field','fired','lime']:
        pores=ramp(-L-u*.4,.65,2.1)
        washout=ramp(.72*u+.48*flow,.2,1.72)
        wet=ramp(flow*.62-u*.36,.45,1.41)
        c=wash(c,.38*pores*washout,[.22,.304,.149])
        c*=np.clip(.97+.061*u-.19*wet,.57,1.13)[:,:,None]
        g=.69+.39*(g-g.mean())+.16*pores-.22*wet+.08*u
        if key=='lime':
            c=wash(c,pores*.49,[.34,.271,.171])
    if key=='blackiron':
        rust=ramp(-L+.47*u,.09,1.4)
        c=wash(.5*c+.21,rust,[.61,.337,.167])*(1+.1*u+.57*micro)[:,:,None]
        g=.36+.49*rust+.08*u
        met=.89-.78*rust
    if key=='bronze':
        spot=ramp(-L+.61*u,.15,1.98)
        c=(.67+.12*u+.17*micro+flow*.031)[:,:,None]*np.ones_like(c)
        c=wash(c,.71*spot,[.334,.557,.449])
        met=.82-.29*spot
        g=.42+.207*spot+.071*u
        n[:,:,:2]*=.48
    if key=='cut':
        c=c*.74+.154
        g=.61+.18*u+.11*L
    if key=='clay':
        c=c*.68+.223
    if key in ['shake','slate','clay']:
        # Atlas of sixteen individual tiles. Top is shaded by the preceding course.
        fy,fx=np.indices((W,W),dtype='f')/(W/4)
        x=fx%1.;y=fy%1.
        tail=ramp(y,.73,1.)
        seam=ramp(.5-np.abs(x-.5),0,.065)
        shadow=(1-ramp(y,.06,.36))*.34+.21*(1-seam)
        wet=ramp(.73*u+.53*flow+.39*L,.44,1.58)*(.65+.35*tail)
        moss=ramp(.65*u-.48*L+.33*flow+.72*(1-y),.71,1.65)
        if key=='clay':moss*=.62
        c*=np.clip(1.01-shadow-.185*wet+.14*tail+.072*flow,.35,1.23)[:,:,None]
        c=wash(c,moss*.7,[.41,.481,.302])
        c=wash(c,ramp(tail+.215*L,.88,1.42)*.27,[.83,.825,.757])
        g=.66+.24*(g-g.mean())+.185*moss-.257*wet+.062*flow-.092*tail
        h=normal(.02*flow+.11*seam-.131*tail-moss*.048,1.27)
        n[:,:,:2]+=h[:,:,:2]
    if key=='cloth':
        y,x=np.indices((W,W),dtype='f')
        weave=(np.sin(x*math.pi*.55)*np.sin(y*math.pi*.56))
        c=(np.ones_like(c)*.72+.158*weave[:,:,None])*(1+.1*u+.104*flow)[:,:,None]
        g=.79+.08*u
        n=normal(weave,.12)
    c=np.clip(c,.03,1)
    orm=np.stack((ao,np.clip(g,.105,.969),met),axis=2)
    save(out/(key+'_base.jpg'),c,91)
    save(out/(key+'_normal.jpg'),norm(n)*.5+.5,92)
    save(out/(key+'_orm.jpg'),orm,89)
    print(key,W,'albedo, roughness, metal',round(float(c.mean()),3),*[round(float(x.mean()),3) for x in [g,met]],flush=True)
recipes=[
 ('hewn','rough_wood',2048,1.24,1.06,.025),
 ('paint','weathered_peeling_timber',1024,1.2,.96,.04),
 ('wall','rustic_stone_wall',2048,1.44,.95,.02),
 ('field','old_stone_wall_02',2048,1.54,1.27,.044),
 ('fired','medieval_red_brick',1024,1.31,1.17,.029),
 ('cut','sandstone_cracks',1024,1.14,1.13,.052),
 ('lime','rough_plaster_03',1024,1.05,.72,.034),
 ('blackiron','rusty_metal_03',1024,1.23,1.02,.024),
 ('bronze','rusty_metal_03',512,.76,.82,.018),
 ('shake','rough_wood',1536,1.17,.89,.031),
 ('slate','rock_face_03',1536,.97,.85,.042),
 ('clay','sandstone_cracks',1536,.85,.88,.039),
 ('cloth','rough_wood',512,.76,1.,.049)]
for recipe in recipes:make(*recipe)
(out/'sources.json').write_text(json.dumps(sources,indent=2,ensure_ascii=False),'utf8')
