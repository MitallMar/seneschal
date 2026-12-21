"""Independent fixtures from exact orthographic projections of a voxel solid."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

def projections():
    # [height, depth, width], shared vertical axis. The off-axis top step
    # and two perpendicular tunnels disambiguate mirroring and hole filling.
    solid=np.zeros((172,58,152),bool)
    solid[28:,:,:]=True
    solid[:28,0:30,0:55]=True
    solid[48:106,:,20:80]=False
    solid[118:154,15:43,:]=False
    front=solid.any(axis=1)
    left=solid.any(axis=2)
    assert front.sum()==152*144+55*28-58*60
    assert left.sum()==58*144+30*28-36*28
    def canvas(mask):
        a=np.zeros((256,256),np.uint8)
        x,y=(256-mask.shape[1])//2,42
        a[y:y+mask.shape[0],x:x+mask.shape[1]]=mask*190
        return a
    f,l=map(canvas,(front,left))
    return np.stack((f,l,f[:,::-1],l[:,::-1]))

def cases():
    a=projections()
    yield 'exact',a
    b=a.copy()
    b[2,90:148,124:184]=190
    assert np.count_nonzero(a!=b)==60*58
    yield 'plug',b
    b=a.copy()
    b[2]=b[0]
    yield 'copied_front',b
    b=a.copy()
    b[3]=np.roll(b[3],32,axis=1)
    yield 'slide',b
    b=a.copy()
    b[1]=0
    b[1,64:192,32:224]=np.asarray(Image.fromarray(a[1]).resize((192,128),Image.Resampling.NEAREST))
    yield 'scale',b
    b=a.copy()
    b[2,0:4,:]=0
    b[2,10,5]=245
    b[2,225,230]=245
    yield 'dust',b
    b=a.copy()
    b[0]=0
    yield 'empty',b
    b=a.copy()
    b[0]=np.roll(b[0],-42,axis=0)
    yield 'touch',b
    # Vary surface appearance without changing any occupied ray.
    b=a.copy()
    b[0,162:190,60:180]=100
    yield 'paint',b
    b=a.copy()
    b[[1,3]]=np.roll(b[[1,3]],18,axis=1)
    yield 'side_pair_low',b
    b=a.copy()
    b[1]=0
    b[1,64:192,32:224]=np.asarray(Image.fromarray(a[1]).resize((192,128),Image.Resampling.NEAREST))
    b[3]=b[1,:,::-1]
    yield 'side_pair_scale',b
    b=a.copy()
    b[0]=0
    b[0,128,30:220]=190
    yield 'thin_line',b
    b=a.copy()
    b[[1,3]]=0
    b[1,42:214,79:177]=180
    b[1,42:155,102:154]=0
    b[3]=b[1,:,::-1]
    yield 'joined_fork',b

def write(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for key,masks in cases():
        sheet=np.vstack([np.hstack(pair) for pair in (masks[:2],masks[2:])])
        Image.fromarray(sheet).resize((2048,2048),Image.Resampling.NEAREST).convert('RGB').save(dest/(key+'.png'))
    print('Exact width, depth and height:',152,58,172,'D/W',58/152)

if __name__=='__main__': write(Path(sys.argv[1]))
