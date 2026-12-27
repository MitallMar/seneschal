"""Direct colour ablation with exactly the same mesh, lights and 2k mipmaps."""
from exhibit import *
from pack import pack
from PIL import Image
import itertools

def images(work,base,release,dst):
    root=base/'K01'
    maps=root/'no_chip/G/2k'
    for k in ['orm','normal']:
        assert digest(release/('2k/'+k+'.png'))==digest(maps/(k+'.png'))
    temp=base/'K01N.glb'
    if not temp.exists():pack(work,root,maps,temp)
    stage(work,dst,{'K01N':temp,'K01G':release/'K01G.glb'},release/'chip.png')
    jobs=[]
    for i,angle,span,tag in itertools.product(range(2),[0,90,180,270],[2.65,16.,32.],['K01N','K01G','mask']):
        name=f'{i}-{angle}-{int(span)}-{tag}'
        jobs.append(pose_job('K01G' if tag=='mask' else tag,name,'Ambush',t=[0.,.9][i],az=angle,
             span=span,el=54. if span==32. else 49.,mat='chip' if tag=='mask' else 'pbr',
             at=[0,.415,.253],bank=True,crop=[1350,1080] if span<3 else [280,238]))
    take(work,dst,jobs,dst/'comparison',1920,1080)

def compare(dst):
    data=[]
    for i,span,az in itertools.product(range(2),[2,16,32],[0,90,180,270]):
        def read_array(tag):
            return np.array(Image.open(dst/'comparison'/f'{i}-{az}-{span}-{tag}.png')).astype(float)[:,:,:3]
        delta=abs(read_array('K01G')-read_array('K01N')).max(2)
        chip=read_array('mask')[:,:,0]
        data.append(dict(pose=i,field=span,angle=az,maximum=int(delta.max()),above8=int((delta>=8).sum()),
            above16=int((delta>=16).sum()),response=float(delta.sum()),mask=int((chip>=128).sum()),peak=int(chip.max())))
    write(dst/'signal.json',data)
    for i,span in itertools.product(range(2),[2,16,32]):
        print(i,span,[(q['maximum'],q['above8'],q['above16'],q['mask']) for q in data if q['pose']==i and q['field']==span])

if __name__=='__main__':
    work,base,release,dst=map(Path,sys.argv[1:5])
    images(work,base,release,dst)
    compare(dst)
