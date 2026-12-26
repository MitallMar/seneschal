from pathlib import Path
import cv2 as cv,numpy as np,json,hashlib,sys,csv,math,statistics
root,old=map(Path,sys.argv[1:3])
cv.setNumThreads(2)
d=root/'tables'
def read(p):return json.loads(p.read_text('utf8'))
def median(samples):return round(float(statistics.median(samples)),4)
def savecsv(name,rows):
    with (d/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
views=['town','street','small','timber','forge','arch','roof','grain','metal']
modes=['bc','hq','n4','n8','n8f']
if (root/'views/n8q/info.json').exists():
    modes.extend(k for k in ['n8q','n4q','n8qf'] if (root/'views'/k/'info.json').exists())
samples={m:[] for m in modes}
stats={'profiles':{},'errors':{},'vs_offline':{},'cases':views}
mib=1048576
logs=[];draws=[];reference=None
for f in sorted((root/'runs').glob('*/frames.bin')):
    folder=f.parent
    if not folder.name.startswith(('final_','fast_')):continue
    a=read(folder/'info.json');os=read(folder/'os.json');k=a['profile']
    assert os['pid']==a['pid'] and a['resolution']==[1920,1080] and a['size_3d']==1 and a['vsync']==0 and a['fps_cap']==0 and a['msaa']==2
    assert a['api']=='forward_plus' and a['driver']=='vulkan' and '5070 Ti' in a['gpu'] and a['triangles']==1904368 and a['buildings']==40 and a['centers']==40
    assert a['materials']==25 and a['n']==240 and a['warmup']==180
    if k.startswith('n'):
        assert a['networks']==14 and a['live_surface_materials']==20 and 'layouts' not in a
        assert all(t[0]=='DATA_FORMAT_B4G4R4A4_UNORM_PACK16' for t in a['compressed_inputs'].values())
    else:
        assert len(a['layouts'])==41 and a['pixel_formats']==({'FORMAT_BPTC_RGBA':41} if k=='hq' else {'FORMAT_DXT1':27,'FORMAT_RGTC_RG':14})
    x=np.fromfile(f,'<f8').reshape((3,240,10))
    assert np.isfinite(x).all() and (x[:,:,2:5]>0).all() and (x[:,:,1]==np.arange(240)).all()
    draws.append(x[:,:,5:].copy())
    mem=np.array(a['memory'])/mib
    z=[r for r in os['data'] if any(t0<r[0]<t1 for t0,t1 in a['ranges']) and r[1]>0]
    assert len(z)>=6
    frameperf=[]
    for i,(t0,t1) in enumerate(a['ranges']):
        rows=x[i]
        assert abs(t1-t0-np.sum(rows[:,2])/1e6)<.012 and (rows[:,0]==i).all()
        w=[r for r in z if t0<r[0]<t1]
        assert w
        v=dict(run=folder.name,profile=k,view=views[i],fps=round(1e6/np.mean(rows[:,2]),4),ms=round(np.mean(rows[:,2])*1e-3,4),p99ms=round(np.percentile(rows[:,2],99)/1e3,4),gpu_ms=round(np.mean(rows[:,3]),4),cpu_ms=round(np.mean(rows[:,4]),4),draws=round(np.mean(rows[:,5]),3),visible_primitives=round(np.mean(rows[:,6]),3),godot_mib=median(mem[:,0]),textures_mib=median(mem[:,1]),buffers_mib=median(mem[:,2]),process_mib=median(r[1]/mib for r in w),gpu_mhz=median(r[5] for r in w),gpu_load=median(r[3] for r in w),board_w=median(r[6] for r in w))
        logs.append(v);frameperf.append(v)
    samples[k].append(dict(godot=median(mem[:,0]),texture=median(mem[:,1]),buffer=median(mem[:,2]),windows=median(r[1]/mib for r in z),board_delta=median((r[2]-os['start'][0])/mib for r in z),frames=frameperf,taps=4 if k.endswith('f') else 1,code_bytes=a.get('live_bytes',a.get('image_bytes'))))
savecsv('runs.csv',logs)
for k,series in samples.items():
    if not series:continue
    result=stats['profiles'][k]={v:median(p[v] for p in series) for v in ['godot','texture','windows','board_delta','buffer','code_bytes']}
    result['num']=len(series)
    result['osrange']=[min(p['windows'] for p in series),max(p['windows'] for p in series)]
    result['routes']=[]
    for j in range(3):
        q={v:median(p['frames'][j][v] for p in series) for v in ['fps','ms','p99ms','gpu_ms','cpu_ms','gpu_load','gpu_mhz','board_w','draws','visible_primitives']}
        q['range']=[min(p['frames'][j]['fps'] for p in series),max(p['frames'][j]['fps'] for p in series)]
        result['routes'].append(q)
    print(k,len(series),[result[t] for t in ['godot','texture','windows','board_delta']], [round(w['fps'],1) for w in result['routes']],[round(w['gpu_ms'],2) for w in result['routes']])
assert len(logs)==72 and all(len(v)==3 for v in samples.values())
if draws:
    all_draws=np.stack(draws)
    stats['draw_mismatches']=int(np.any(all_draws!=draws[0],axis=3).sum())
    print('Draw mismatch',stats['draw_mismatches'],np.max(abs(all_draws-draws[0]),axis=(0,1,2)))
assert stats['draw_mismatches']==0
def frame(base,k,name):
    f=base/'views'/k/(name+'.png');a=cv.imread(str(f))
    assert a.shape==(1080,1920,3)
    return a
def delta(a,b):
    e=cv.absdiff(a,b)
    return round(float(e.mean()),4)
for k in modes+['raw']:
    assert np.array_equal(frame(root,k,'repeat'),frame(root,k,'timber')),k
for view in views:
    raw=frame(root,'raw',view)
    scores=stats['errors'][view]={};offline=stats['vs_offline'][view]={}
    for k in modes+['raw']:
        cur=frame(root,k,view)
        if k in ['raw','bc','hq']:
            assert np.array_equal(cur,frame(old,k,view)),(k,view)
        else:
            offline[k]=delta(cur,frame(old,k[:2],view))
        scores[k]=delta(raw,cur)
    print(view,[scores[k] for k in modes])
for new,original in [('n8q','n8'),('n4q','n4'),('n8qf','n8f')]:
    for v in views:
        with (root/'views'/new/(v+'.png')).open('rb') as f:live=hashlib.file_digest(f,'sha256').hexdigest()
        with (root/'views'/original/(v+'.png')).open('rb') as f:ref=hashlib.file_digest(f,'sha256').hexdigest()
        assert live==ref,(new,original,v)
stats['unchanged_png']=27
probe=read(d/'probe.json')
stats['probe']={}
for k in ['n4','n8']:
    stats['probe'][k]={i:round(float(np.mean([v[0] for t,v in probe.items() if t.startswith(k+'_') and t.endswith('_'+i)])),4) for i in ['Base','Normal','Orm']}
(d/'results.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
(d/'results.js').write_text('const Stats='+json.dumps(stats,ensure_ascii=False)+';','utf8')
