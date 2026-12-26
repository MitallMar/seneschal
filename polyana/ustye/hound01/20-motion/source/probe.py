from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from clips import *
import numpy as np
for clip,(n,fn,loop,events) in library(True).items():
    poses=[fn(i) for i in range(n+1)]
    tables=[p.pose() for p in poses]
    print(clip,'max slide',[(leg,round(max(p.extent[leg] for p in poses),4)) for leg in LEGS])
    for key in ['ArmL','ArmR','ThighL','ThighR']:
        x=[round(p.extent[('F' if 'Arm' in key else 'H')+key[-1]]*1000) for p in poses]
        if max(x)>14:print(key,x)
    peaks=[]
    for b in tables[0]:
        peaks.append(max((degrees(a[b][1].rotation_difference(c[b][1]).angle),b,i) for i,(a,c) in enumerate(zip(tables,tables[1:]))))
    print(sorted(peaks,reverse=True)[:6])
    if loop or clip=='bite':
        print('loop',max(((t[0]-tables[-1][b][0]).length,b) for b,t in tables[0].items()))
    if clip in ('strike','miss'):
        for i in [0,5,11,15,16,17,18,19,21,25,30,40,n]:
            p=poses[i]
            print(i,gd(p.world(p.mapped('Head',R['fang']))),gd(p.world(p.mapped('Jaw',R['chin']))))
