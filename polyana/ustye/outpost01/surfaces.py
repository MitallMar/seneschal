"""Calibrated sets of base/normal/roughness maps from the local CC0 scans."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,json,hashlib
cv.setNumThreads(3)
out=Path(sys.argv[1])/'Source'/'Quarry'
out.mkdir(parents=True,exist_ok=True)
root=Path('C:/Polyana/Dolya/art')
yard=root/'OldYard02'/'materials'
sen=Path('C:/Seneshal/Assets/textures/rock_face_03')
clay=Path('C:/Seneshal/Castle/Bedzin textures/dry_mud_field_001')
log={}
def load(p):
    log[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    a=cv.imread(str(p),1)
    return cv.resize(a,(N,N),interpolation=cv.INTER_AREA)[:,:,::-1].astype('f')/255
def mid(a,s=.17):return (a-a.mean())*s/max(.001,a.std())+0.5
def z(a):return (a-a.mean())/max(.0001,a.std())
def noise(dx,dy=None):
    nx=max(2,int(N/dx));ny=max(2,int(N/(dy or dx)))
    a=rng.standard_normal((ny,nx),dtype='f')
    a=np.pad(a,2,mode='wrap')
    w,h=round((nx+4)*N/nx),round((ny+4)*N/ny)
    x,y=(w-N)//2,(h-N)//2
    return cv.resize(a,(w,h),interpolation=cv.INTER_CUBIC)[y:y+N,x:x+N]
def normal(a,gain):
    return np.stack([(np.roll(a,1,1)-np.roll(a,-1,1))*gain,(np.roll(a,-1,0)-np.roll(a,1,0))*gain,np.ones_like(a)],axis=2)
def outmap(name,C,n,r):
    n=n/(np.linalg.norm(n,axis=2)[:,:,None]+.000001)
    for k,data in [('Color',C),('Normal',.5+.5*n),('Rough',r)]:
        path=out/(name+'_'+k+'.jpg')
        if len(data.shape)>2:data=data[:,:,::-1]
        assert cv.imwrite(str(path),np.clip(data*255+.5,0,255).astype('uint8'),[cv.IMWRITE_JPEG_QUALITY,94,cv.IMWRITE_JPEG_SAMPLING_FACTOR,cv.IMWRITE_JPEG_SAMPLING_FACTOR_444])
def normtex(file):
    return load(file)*2-1
for i,name in enumerate(['Block','Rock','Loam','Salt','Stream','Patina']):
    rng=np.random.default_rng(1288+i)
    N=[1536,2048,1536,1024,512,512][i]
    sharp=load(yard/'cut_base.jpg').mean(2)
    rock=load(sen/'rock_face_03_Diffuse_2k.jpg')
    rc=z(rock.mean(2))
    l=load(clay/'dry_mud_field_001_Diffuse_2k.jpg').mean(2)
    flow=noise(34,150)*.5+noise(17,70)*.37+noise(85,240)*.52
    mood=noise(125)*.63+noise(41)*.37+noise(9)*.26
    fine=noise(1)*.52+noise(3)*.51+noise(14)*.45
    if name=='Block':
        cut=z(sharp)
        v=cut*.083+rc*.045+z(l)*.042+fine*.057+mood*.043
        pits=np.clip((-cut-1.6)*.52,0,.68)
        rust=np.clip((mood-.27+.36*flow)*.88,0,.8)
        m=.659+v-pits*.14
        C=np.stack([m+.014+.076*rust,m+.006+.018*rust,m-.015-.074*rust],axis=2)
        n=normtex(yard/'cut_normal.jpg')*.73+normal(v,.81)*.74+normtex(sen/'rock_face_03_nor_gl_2k.jpg')*.56
        r=.751+.069*mood-.069*cut+.052*fine
    if name=='Rock':
        v=rc*.101+z(sharp)*.034+fine*.04+mood*.082+.035*flow
        m=.613+v
        C=np.stack([m+flow*.032,m-.006,m-.02-.03*flow],axis=2)
        n=normtex(sen/'rock_face_03_nor_gl_2k.jpg')+normal(v,.84)*.34
        r=load(sen/'rock_face_03_Rough_2k.jpg')[:,:,0]*.63+.18+.081*mood
    if name=='Loam':
        s=z(l)
        v=s*.078+fine*.067+rc*.032+mood*.048
        m=.654+v
        C=np.stack([m+.034,m+.006,m-.041],axis=2)
        n=normtex(clay/'dry_mud_field_001_nor_gl_2k.jpg')+.64*normal(v,1.31)
        r=.801+.079*mood-.07*s
    if name=='Salt':
        f=noise(7,150)*.55+flow+.35*noise(4,42)
        m=.749+.066*f+rc*.045+fine*.028
        C=np.stack([m+.026,m+.004,m-.028],axis=2)
        n=normal(f*.094+m*.39,1.9);r=.412+.09*flow+.05*fine
    if name=='Patina':
        ff=load(yard/'bronze_base.jpg')
        m=.031+.057*fine+.061*rc+.096*mood
        p=np.clip(.25-.73*rc+.41*flow,0,1)
        C=np.stack([m+.61-p*.39,m+.467+p*.04,m+.292+p*.23],axis=2)*.82+.18*ff
        n=normtex(yard/'bronze_normal.jpg')+.64*normal(m,1.41);r=.472+p*.23+fine*.07
    if name=='Stream':
        f=noise(45,5)*.81+noise(12,2)*.33+noise(33,17)*.72
        m=.481+.037*f
        C=np.stack([m,m,m],axis=2)
        n=normal(f,.105);r=.131+.026*mood
    if name=='Block':
        dst=out.parent.parent/'Kit';dst.mkdir(exist_ok=True)
        for title,coeff in [('Dressed',[.708,.705,.702]),('Course',[1.04,.98,.85])]:
            img=np.clip(255*C*np.array(coeff),0,255).astype('uint8')
            cv.imwrite(str(dst/(title+'.jpg')),img[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,94])
    outmap(name,C,n,r)
(out/'maps.json').write_text(json.dumps(log,indent=2))
