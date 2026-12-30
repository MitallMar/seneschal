"""Measure the animal, excluding transparent background. Preserve all matched source frames."""
import json,sys
from pathlib import Path
import cv2,numpy as np

def measure(folder):
    result=json.loads((folder/'views.json').read_text('utf8'))
    for view in result['views']:
        k=view[0]
        a,b=[cv2.imread(str(folder/(k+str(i)+'.png')),cv2.IMREAD_UNCHANGED) for i in [0,1]]
        assert a.shape==b.shape==(890,1100,4)
        mask=(a[:,:,3]>0)|(b[:,:,3]>0)
        def rgb(q):
            alpha=q[:,:,3:4]/255.
            return q[:,:,:3]*alpha+[232,245,250]*(1.-alpha)
        v,w=map(rgb,(a,b))
        diff=np.abs(v-w).mean(2)
        def energy(x):
            z=x.mean(2)
            return np.abs(z-cv2.GaussianBlur(z,(7,7),1.2))[inner].mean()
        inner=cv2.erode((a[:,:,3]==255).astype('u1'),np.ones((7,7),'u1')).astype(bool)
        # Exclude outline pixels from the detail metric but not from the pixel error.
        y,x=np.unravel_index(cv2.blur(diff,(27,27)).argmax(),diff.shape)
        item=dict(mae=float(diff[mask].mean()),p95=float(np.percentile(diff[mask],95)),
                  detailRatio=float(energy(w)/energy(v)),alphaDelta=int(np.count_nonzero((a[:,:,3]>0)!=(b[:,:,3]>0))),
                  worst27=[int(x),int(y),float(cv2.blur(diff,(27,27))[y,x])])
        print(k,round(item['mae'],3),round(item['p95'],2),round(item['detailRatio'],3),item['alphaDelta'],item['worst27'])
        result.setdefault('measure',{})[k]=item
    with (folder/'difference.json').open('x',encoding='utf8') as fp:
        json.dump(result,fp,indent=2)
if __name__=='__main__':
    for folder in sys.argv[1:]:
        measure(Path(folder))
