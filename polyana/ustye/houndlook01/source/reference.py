"""Orthographic material guides from the original mesh charts. Linear mapping in metres."""
import sys
import cv2 as cv
from pathlib import Path
import numpy as np
work=Path(sys.argv[1])
root=Path(__file__).parent.parent
cv.setNumThreads(2)
tex=cv.imread(str(work/'original/30-surface/v05/maps/2k/albedo.png'))
for mode,name in [(1,'coat'),(2,'whole'),(3,'horn')]:
    raw=np.memmap(work/f'atlas{mode}.f32',mode='r',dtype='float32',shape=(896,1536,15))
    rgb=cv.remap(tex,raw[:,:,8]*2048-.5,(1-raw[:,:,9])*2048-.5,cv.INTER_LINEAR).astype('f')
    # Neutral fill and broad, low-contrast lighting to indicate anatomy only.
    ndotl=np.maximum(0,-raw[:,:,3]*.71+raw[:,:,4]*.19+raw[:,:,5]*.67)
    rgb*=.86+ndotl[:,:,None]*.32
    rgb[raw[:,:,13]<0]=[155,154,151]
    assert cv.imwrite(str(root/'samples'/(name+'_guide.png')),np.clip(rgb,0,255).astype('uint8'))
