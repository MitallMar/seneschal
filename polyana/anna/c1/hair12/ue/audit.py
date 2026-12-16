import json,sys,cv2,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

labels=('before','final')
def gap(frame):
    # Projected strip at f060 in the 1280 square, using coordinates of the 900 plate without caption
    y,x=np.indices(frame.shape[:2])*900/1280
    region=(y>=245)&(y<340)&(abs(x-(650-.45*y))<18)
    return np.percentile(frame[region].mean(1),[10,50,90])

def inspect(label):
    folder=Path(label)
    def read(key):
        a=cv2.imread(str(folder/(key+'.png')),cv2.IMREAD_COLOR)
        assert a.shape==(1280,2046,3) and a.std()>10,key
        return cv2.resize(a[:,383:1663],(128,128),interpolation=cv2.INTER_AREA).astype('f')
    with ThreadPoolExecutor(5) as pool:
        for tag in 'frlb':
            strip=np.stack(list(pool.map(read,[f'{tag}{i:03d}' for i in range(241)])))
            jumps=abs(np.diff(strip,axis=0)).mean((1,2,3))
            if tag=='f':
                print(label,'camera switch',jumps[:3])
                assert jumps[0]>10 and jumps[1]>10
            print(label,tag,'max step, frame after warmup',jumps[2:].max(),3+jumps[2:].argmax(),
                  'first vs last',abs(strip[0]-strip[-1]).mean())
    frame=cv2.imread(str(folder/'f060.png'))[:,383:1663]
    print(label,'gap f060',gap(frame))
    rows=json.loads((folder/'data.json').read_text())
    assert len(rows)==len(list(folder.glob('*.png')))==964
    assert all(r['elf']==1 and abs(r['dt']-1/60)<1e-6 for r in rows)
    print(label,'predicted LOD',set(r['lod'] for r in rows))
    return rows

if __name__=='__main__':
    a,b=map(inspect,labels)
    print('identical',sum(x==y for x,y in zip(a,b)))
    for k in a[0]:
        print(k,sum(x[k]!=y[k] for x,y in zip(a,b)))
    assert a==b
