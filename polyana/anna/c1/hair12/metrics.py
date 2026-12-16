import numpy as np
from PIL import Image
from pathlib import Path
src=np.load('check/ref.npz')
z=np.load('check/change.npz')
names=['Chestnut','Pearl','Honey','Gold','Violet']
pose=np.load('../../Anna_C1/cache/pose.npz')
with open('../08/data.bin','rb') as old,open('../11/data.bin','rb') as new:
    for name in names:
        def data(f):
            n=int(np.fromfile(f,'i',1)[0])
            return np.fromfile(f,'f',n*38*4).reshape(n,38,4)
        a,b=data(old),data(new)
        assert np.array_equal(a[:,:,3],b[:,:,3])
        assert np.array_equal(a[:,[0,-1]],b[:,[0,-1]])
        if name!='Pearl':assert np.array_equal(a,b)
        keys=[k for k in src.files if k not in ('V','T') and not k.endswith('_r') and next((n for n in names if k.endswith(n)),names[0])==name]
        co=np.concatenate([src[k] for k in keys])*1000
        r=np.concatenate([src[k+'_r'] for k in keys])
        pos=((co-pose['t'])@pose['R']/pose['scale'])*[.1,-.1,.1]
        assert np.allclose(b[:,:,:3],pos,rtol=0,atol=.00001)
        assert np.allclose(b[:,:,3],r*200/pose['scale'],rtol=0,atol=.000001)
        print(name,len(a),'08/11 root median mm',np.median(b[:,0,3])*10)
for name in ['Pearl','07 Fine Pearl','12 Transition Pearl','12 Fringe Pearl']:
    a=(src if name in src else z)[name]*1000
    lengths=np.linalg.norm(np.diff(a,axis=1),axis=2).sum(1)
    if name in src:
        for i in [lengths<200,lengths>=200]:
            print(name,len(a[i]),lengths[i].min(),lengths[i].max())
            x=a[i]
            rows=x[np.arange(len(x)),abs(x[:,:,2]-320).argmin(1)]
            print('median xyz',np.median(rows,0))
    else:print(name,len(a),'between 176 and 276',sum((lengths>=176)&(lengths<=276)))
for v in ['front','angle','side','other','back','bangs','part','left','right']:
    def read(label):
        with Image.open(Path('raw')/f'{label}_{v}.png') as im:return np.array(im.convert('RGB'),float)
    base=read('11')
    for label in 'ABCD':
        img=read(label)
        assert img.shape==base.shape
    if v=='bangs':
        for label in ['repeat','A','B','C','D']:
            img=read(label)
            print(label,'mean |delta|',abs(img-base).mean())
        # Fixed strip along the parting between the two lengths, in the -18 degree view
        for label in ['11','repeat','A','B','C','D']:
            img=read(label)
            Y,X=np.indices(img.shape[:2])
            mask=(Y>295)&(Y<595)&(abs(X-(839-.45*Y))<39)
            vals=img[mask]
            print(label,len(vals),'median RGB',np.median(vals,0),'red minus blue, median',np.median(vals[:,0]-vals[:,2]))
