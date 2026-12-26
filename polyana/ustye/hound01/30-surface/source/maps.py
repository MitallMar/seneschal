"""Encode byte planes from the procedural CPU bake. No source artwork is sampled."""
from pathlib import Path
from PIL import Image
import sys
import math
out=Path(sys.argv[1])
work=out/'bake'
for name in ['albedo','normal','orm','masks','detail','toolNormal']:
    if name=='detail' and not (work/'detail.rgb').exists():continue
    raw=(work/(name+'.rgb')).read_bytes()
    n=math.isqrt(len(raw)//3)
    assert n*n*3==len(raw)
    src=Image.frombytes("RGB",(n,n),raw)
    if name=='toolNormal':
        src.save(work/'paint-normal.png',compress_level=2)
        continue
    if name=='detail':
        src.save(work/'anatomy-tool-coverage.png',compress_level=2)
        continue
    if name=='masks':
        src.save(work/'relief-curvature-visibility.png',compress_level=2)
        continue
    for res in (1024,2048,4096):
        if res>n:break
        d=out/'maps'/f'{res//1024}k'
        d.mkdir(exist_ok=True,parents=True)
        im=src if res==n else src.resize((res,res),Image.Resampling.BICUBIC)
        im.save(d/(name+'.png'),compress_level=2)
        print(d/name,im.getextrema())
