from pathlib import Path
import cv2 as cv,numpy as np,sys,json
root,old=map(Path,sys.argv[1:3])
report={}
for f in (root/'check/full').glob('*.png'):
    k,material,level=f.stem.split('_');l=int(level)
    shot=cv.imread(str(f))
    assert shot.shape==(192,576,3)
    for n,slot in enumerate(('Base','Normal','Orm')):
        if material=='rock' and n==2:continue
        src=old/'runs'/k/material/(slot+'.png' if l==0 else f'mips/{slot}.{l:02d}.png')
        ref=cv.imread(str(src));assert ref is not None
        pos=((np.arange(192)+.5)*len(ref)/192).astype(int)
        b=ref[pos[:,None],pos[None,:]]
        a=shot[:,192*n:192*(n+1)]
        diff=cv.absdiff(a,b)
        report[f.stem+'_'+slot]=[round(float(diff.mean()),4),int(np.max(diff)),int(np.percentile(diff,99))]
assert len(report)==328
for k in ('n4','n8'):
    for slot in ('Base','Normal','Orm'):
        seq=[(v[0],name) for name,v in report.items() if name.startswith(k+'_') and name.endswith('_'+slot)]
        print(k,slot,len(seq),round(float(np.mean([x for x,t in seq])),4),max(seq))
(root/'tables/probe.json').write_text(json.dumps(report,indent=1))
