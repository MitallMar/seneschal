"""Independent checks for storage, decoded surface data and the final lit scenes in Godot 4.8."""
import hashlib,json,numpy as np,cv2 as cv,sys,csv,math
from pathlib import Path
from statistics import median
cv.setNumThreads(3)
root=Path(sys.argv[1]);previous=Path(sys.argv[2]);tables=root/'tables'
def read(p):return json.loads(p.read_text('utf8'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def png(p):
    a=cv.imread(str(p),cv.IMREAD_COLOR);assert a is not None,p
    return a[:,:,::-1]
def compare(a,b):
    assert a.shape==b.shape
    d=cv.absdiff(a,b)
    mse=np.mean(np.square(d.astype('f')),dtype=np.float64)
    peak=d.max(2)
    return dict(mae=round(float(d.mean()),4),psnr=round(10*math.log10(65025/mse),3) if mse else None,
        p99=int(np.percentile(peak,99)),over10=round(np.mean(peak>10).item()*100,4))
def normals(img):
    xy=img[:,:,:2].astype('f')*(2/255)-1
    v=np.sqrt(np.clip(1.-(xy**2).sum(axis=2),0,1))
    vec=np.dstack([xy,v]);return vec/np.maximum(np.linalg.norm(vec,axis=2,keepdims=True),.0001)
def angle(a,b):
    # atan2 is stable close to identical normals. Process stripes to bound peak RAM.
    total=0.
    for j in range(0,len(a),128):
        p,q=normals(a[j:j+128]),normals(b[j:j+128])
        total+=float(np.arctan2(np.linalg.norm(np.cross(p,q),axis=2),np.sum(p*q,axis=2)).sum(dtype=np.float64))
    return math.degrees(total/(a.shape[0]*a.shape[1]))
def source(name,row,profile,level):
    if profile in ('raw','bc','hq'):return root/'mips'/profile/row['stem']/('%02d.png'%level)
    k=row['slot'].title();return root/'runs'/profile/name/(k+'.png' if level==0 else f'mips/{k}.{level:02d}.png')
def save_csv(fname,rows):
    with (tables/fname).open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.DictWriter(f,fieldnames=rows[0]);c.writeheader();c.writerows(rows)
profiles=['raw','bc','hq','n4','n8']
cases=['town','street','small','timber','forge','arch','roof','grain','metal']
inventory=read(root/'manifest/raw_index.json')
assert len(inventory)==14 and sum(map(len,inventory.values()))==41
layouts={k:read(root/'mips'/(k+'.json')) for k in profiles[:3]}
assert all(len(a)==41 for a in layouts.values())
reference=read(previous/'bench/hashes.json')
report={'version':'NVIDIA RTXNTC 0.10.1 beta','sizes':{},'materials':{},'sets':{},'images':{},'cameras':cases}
records=[];logs=[]
for name,rows in inventory.items():
    material=report['materials'][name]={}
    for key in profiles:
        if key in layouts:
            size=sum(layouts[key][r['stem']+'.jpg'][0] for r in rows)
            # Cross-check BC sizes from block counts, including the final 2x2 and 1x1 levels.
            if key!='raw':
                expected=sum(max(1,math.ceil((r['width']>>i)/4))**2*(16 if key=='hq' or r['slot']=='normal' else 8) for r in rows for i in range(r['mips']))
                assert size==expected,(size,expected)
        else:
            record=read(root/'runs'/key/(name+'.json'));f=root/'runs'/key/(name+'.ntc')
            size=f.stat().st_size
            assert sha(f)==record['sha256'] and size==record['ntc_bytes'] and record['maps']==len(rows)
            logs.append(record)
        record={'material':name,'profile':key,'bytes':size,'maps':len(rows),'width':rows[0]['width'],'mips':rows[0]['mips']}
        for row in rows:
            role=row['slot']
            if key=='raw':
                f=row['stem']+'.jpg'
                for p in profiles[:3]:assert sha(root/'bench'/p/f)==reference[f]
                continue
            a=png(source(name,row,'raw',0));b=png(source(name,row,key,0))
            assert a.shape==b.shape and a.shape[:2]==(row['height'],row['width'])
            if role=='base':record['base_mae']=compare(a,b)['mae']
            elif role=='normal':record['normal_deg']=round(angle(a,b),4)
            elif role=='orm':
                mae=cv.absdiff(a,b).mean((0,1))
                for i,k in enumerate(['occlusion','roughness','metalness']):record[k+'_mae']=round(float(mae[i]),4)
        material[key]=record
        if key!='raw':
            for metric in ('occlusion_mae','metalness_mae','roughness_mae'):record.setdefault(metric,None)
            records.append(record)
    print(name,[material[p]['bytes'] for p in profiles[1:]],flush=True)
for k in profiles:
    report['sizes'][k]=sum(a[k]['bytes'] for a in report['materials'].values())
    if k!='raw':
        # One vote per source texel; calculate ORM only for sets that have it.
        av={}
        for m in ['base_mae','normal_deg','occlusion_mae','roughness_mae','metalness_mae']:
            vals=[(r[m],r['width']**2) for r in records if r['profile']==k and r.get(m)!=None]
            av[m]=round(sum(x*n for x,n in vals)/sum(n for _,n in vals),4)
        report['sets'][k]=av
for k in profiles[:3]:
    sizes=[(root/'bench/.godot/imported'/f).stat().st_size for name in reference for f in [next(s.split('res://.godot/imported/')[1].split('"')[0] for s in (root/'bench'/k/(name+'.import')).read_text('utf8').splitlines() if s.startswith('path'))]]
    assert len(sizes)==41
    report.setdefault('containers',{})[k]=sum(sizes)
    assert report['sizes'][k]==read(previous/'views'/k/'info.json')['image_bytes']
for k in profiles[3:]:
    report.setdefault('base_bpp',{})[k]=sorted(set(r['nominal_bpp'] for r in logs if r['profile']==k))
    report.setdefault('cuda_ms',{})[k]=sum(r['cuda_ms'] for r in logs if r['profile']==k)
    report.setdefault('elapsed_s',{})[k]=round(sum((r['train_wall'] or 0.)+r['decode_wall'] for r in logs if r['profile']==k),3)
report['mips']=sum(a[2] for a in layouts['raw'].values())
save_csv('maps.csv',records)
save_csv('compression.csv',logs)
for key in profiles:
    folder=root/'views'/key
    data=read(folder/'info.json')
    assert data['resolution']==[1920,1080] and data['buildings']==40 and data['triangles']==1904368 and data['gpu']=='NVIDIA GeForce RTX 5070 Ti'
    assert data['size_3d']==1 and data['msaa']==2 and len(data['layouts'])==41
    for name in reference:
        assert data['layouts'][name][2:5]==read(previous/'views/raw/info.json')['layouts'][name][2:5]
    assert np.array_equal(png(folder/'repeat.png'),png(folder/'timber.png'))
    if key in profiles[:3]:
        for shot in cases:
            a=png(folder/(shot+'.png'));b=png(previous/'views'/key/(shot+'.png'))
            assert np.array_equal(a,b),(key,shot,compare(a,b))
for shot in cases:
    results=report['images'][shot]={}
    ref=png(root/'views/raw'/(shot+'.png'))
    for key in profiles[1:]:
        results[key]=compare(ref,png(root/'views'/key/(shot+'.png')))
    print(shot,[results[k]['mae'] for k in profiles[1:]])
print('Sizes',report['sizes'],'containers',report['containers'])
print('Scores',report['sets'])
write(tables/'results.json',report)
(tables/'results.js').write_text('const Stats='+json.dumps(report,ensure_ascii=False)+';','utf8')
