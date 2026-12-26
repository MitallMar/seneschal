"""Compute medians of run means. Validate profile identity, texture roles, geometry, repeatability and image deltas."""
from pathlib import Path
import numpy as np, cv2 as cv, sys, json, statistics, csv, hashlib, collections
from math import log10
root=Path(sys.argv[1])
directory=root/'tables'
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def med(xs):return float(statistics.median(xs))
def fmt(x):return round(float(x),4)
def hashfile(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
mi=2**20
keys=['raw','bc','hq']
routes=['town','32m','16m']
expected=[{'FORMAT_RGB8':41},{'FORMAT_DXT1':27,'FORMAT_RGTC_RG':14},{'FORMAT_BPTC_RGBA':41}]
records=[];drivers={};scene=[];mem={k:[] for k in keys};draw=[];windows={k:[] for k in keys}
files=read(root/'bench/hashes.json')
for k in keys:
    assert all(hashfile(root/'bench'/k/f)==h for f,h in files.items())
def decode(a,ref):
    assert a['vsync']==0 and a['size_3d']==1 and a['fps_cap']==0 and a['resolution']==[1920,1080] and a['api']=='forward_plus' and a['driver']=='vulkan'
    assert a['buildings']==40 and a['triangles']==1904368 and a['msaa']==2 and a['materials']==25
    assert a['pixel_formats']==expected[keys.index(ref)] and set(a['layouts'])==set(files)
    drivers[ref]=sorted(set(m[5] for m in a['layouts'].values()))
    assert all(m[4]>=10 for m in a['layouts'].values())
    scene.append((a['gpu'],a['version'],str(a['shapes']),str(sorted((f,m[2:5]) for f,m in a['layouts'].items()))))
for d in sorted((root/'runs').glob('final_*')):
    a=read(d/'info.json');os=read(d/'os.json')
    k=a['profile'];decode(a,k)
    assert a['pid']==os['pid'] and a['n']==1200 and a['centers']==40 and a['warmup']==760
    arr=np.fromfile(d/'frames.bin',dtype='<f8').reshape((3,1200,10))
    assert np.isfinite(arr).all() and (arr[:,:,2:5]>0).all() and np.array_equal(arr[0,:,1],np.arange(1200))
    draw.append(arr[:,:,5:].copy())
    counters=np.array(a['memory'])/mi
    assert np.array_equal(counters[:,0],counters[:,4]) and np.array_equal(counters[:,1],counters[:,3])
    samples=[r for r in os['data'] if any(x<r[0]<y for x,y in a['ranges']) and r[1]>0]
    assert len(samples)>10
    win=med([r[1]/mi for r in samples]);windows[k].append(win)
    mem[k].append([med(counters[:,1]),med(counters[:,0]),win])
    for j in range(3):
        x,y=a['ranges'][j];rows=arr[j]
        assert abs(y-x-rows[:,2].sum()/1e6)<.01
        assert np.all(rows[:,0]==j)
        w=[r for r in samples if x<r[0]<y]
        assert w
        records.append(dict(run=d.name,profile=k,view=routes[j],fps=fmt(1e6/np.mean(rows[:,2])),ms=fmt(rows[:,2].mean()/1000),gpu_ms=fmt(np.mean(rows[:,3])),cpu_ms=fmt(rows[:,4].mean()),p99_ms=fmt(np.percentile(rows[:,2],99)/1000),draws=fmt(rows[:,5].mean()),triangles_visible=fmt(rows[:,6].mean()),texture_mib=fmt(med(counters[:,1])),godot_mib=fmt(med(counters[:,0])),windows_mib=fmt(med([r[1]/mi for r in w])),clock_mhz=med([r[5] for r in w]),gpu_load=med([r[3] for r in w])))
assert len(records)==54 and len(set(scene))==1
def tocsv(file,rows):
    with (directory/file).open('w',encoding='utf-8-sig',newline='') as fp:
        log=csv.DictWriter(fp,fieldnames=rows[0])
        log.writeheader();log.writerows(rows)
tocsv('runs.csv',records)
draw=np.array(draw)
mismatch=int(np.any(draw!=draw[0],axis=3).sum())
print('draw differences',mismatch,'max',np.abs(draw-draw[0]).max(axis=(0,1,2)))
report={'profiles':{},'gpu':scene[0][0],'version':scene[0][1],'mismatched_frames':mismatch,'images':{},'layout':scene[0][2]}
for k in keys:
    assert len(mem[k])==6
    m=np.median(mem[k],axis=0)
    report['profiles'][k]=dict(texture=fmt(m[0]),godot=fmt(m[1]),windows=fmt(m[2]),formats=expected[keys.index(k)],rd_formats=drivers[k],windows_range=[fmt(min(windows[k])),fmt(max(windows[k]))],routes=[])
    for v in routes:
        rows=[r for r in records if r['profile']==k and r['view']==v]
        F=[r['fps'] for r in rows]
        row={key:fmt(med([r[key] for r in rows])) for key in ['fps','gpu_ms','cpu_ms','ms','p99_ms','draws','triangles_visible']}
        row.update(min_fps=min(F),max_fps=max(F))
        report['profiles'][k]['routes'].append(row)
    print(k,m,[round(d['fps'],2) for d in report['profiles'][k]['routes']])
def image(p):
    im=cv.imread(str(p),cv.IMREAD_COLOR)
    assert im is not None and im.shape==(1080,1920,3) and np.std(im)>5,p
    return im
for k in keys:
    p=root/'views'/k
    decode(read(p/'info.json'),k)
    assert np.array_equal(image(p/'timber.png'),image(p/'repeat.png'))
for label in ['town','street','small','timber','forge','arch','roof','grain','metal']:
    pair=report['images'][label]={}
    ref=image(root/'views/raw'/(label+'.png'))
    for k in keys[1:]:
        diff=cv.absdiff(ref,image(root/'views'/k/(label+'.png')))
        maximal=diff.max(2)
        pair[k]=dict(mae=fmt(diff.mean()),p99_rgb_max=int(np.percentile(maximal,99)),percent_gt10=fmt(100*np.mean(maximal>10)),psnr=fmt(10*log10(255**2/(diff.astype('f')**2).mean())))
    print(label,pair['bc']['mae'],pair['hq']['mae'])
def paired():
    p=root/'runs/paired'
    a=read(p/'info.json')
    decode(a,'raw')
    assert a['mode']=='paired' and a['n']==234
    vals=np.fromfile(p/'paired.bin',dtype='<f8').reshape((12,3,3,234,10))
    assert np.isfinite(vals).all() and np.all(vals[:,:,:, :,5:8]>0)
    rows=[]
    for block in vals:
        for route in block:
            assert set(route[:,0,2])=={0,1,2}
            for series in route:
                j,k=map(int,series[0,1:3])
                rows.append(dict(block=int(series[0,0])+1,view=routes[j],profile=keys[k],position=int(series[0,3])+1,fps=fmt(1e6/np.mean(series[:,5])),gpu_ms=fmt(np.mean(series[:,6])),frame_ms=fmt(np.mean(series[:,5])/1e3)))
    tocsv('pairs.csv',rows)
    result={}
    for view in routes:
        tab={(r['profile'],r['block']):r for r in rows if r['view']==view}
        for k in keys:
            assert set(collections.Counter(r['position'] for r in rows if r['view']==view and r['profile']==k).values())=={4}
        result[view]={}
        for k in keys:
            change=[(tab[k,i]['fps']/tab['raw',i]['fps']-1)*100 for i in range(1,13)]
            gpu=[(tab[k,i]['gpu_ms']/tab['raw',i]['gpu_ms']-1)*100 for i in range(1,13)]
            result[view][k]=dict(fps=fmt(med([tab[k,i]['fps'] for i in range(1,13)])),fps_change_pct=fmt(med(change)),wins=sum(v>0 for v in change),gpu_change_pct=fmt(med(gpu)))
        print(view,result[view])
    for k in keys:
        d=cv.absdiff(image(p/(k+'.png')),image(root/'views'/k/'forge.png'))
        print('switched',k,fmt(d.mean()),d.max())
        assert d.mean()<.01
    return result
report['paired']=paired()
report['info']='Godot 4.8 · Vulkan Forward+ · 1920 × 1080 · 6 запусков каждого режима · 1 200 кадров на маршрут · VSync выключена.'
report['note']='На крупном плане сравните ржавый кожух малой печи. В режиме BC7 лучше сохраняются тёмные участки и переходы цвета.'
(directory/'results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
(directory/'results.js').write_text('const Stats='+json.dumps(report,ensure_ascii=False)+';','utf8')
