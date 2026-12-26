"""Local NVIDIA NTC round-trip. No automatic retries or substitution of BCn transcodes."""
import sys,json,time,subprocess,re,hashlib,struct
from pathlib import Path
from PIL import Image
root=Path(sys.argv[1]);cli=Path(sys.argv[2])
profiles={'n4':4,'n8':8}
mat=json.loads((root/'manifest/raw_index.json').read_text('utf8'))
def run(params,log):
    t=time.perf_counter()
    with log.open('wb') as f:
        p=subprocess.run([cli,*params],cwd=root,stdout=f,stderr=subprocess.STDOUT,timeout=240)
    sec=time.perf_counter()-t
    text=log.read_text('utf8','replace')
    if p.returncode:raise RuntimeError(text[-750:])
    return sec,text
def slot_name(slot):return slot.title()
def encode(name,key,steps):
    b=profiles[key]
    folder=root/'runs'/key;folder.mkdir(parents=True,exist_ok=True)
    file=folder/(name+'.ntc');dest=folder/name
    dest.mkdir(exist_ok=True)
    spec=folder/(name+'.json')
    if spec.exists():
        a=json.loads(spec.read_text())
        assert a['steps']==steps and hashlib.sha256(file.read_bytes()).hexdigest()==a['sha256']
        return
    trainlog=root/'logs'/(key+'_'+name+'_train.log')
    if file.exists():
        log=trainlog.read_text('utf8','replace')
        assert 'Training: '+str(steps)+' steps' in log and 'File size: '+str(file.stat().st_size)+' bytes' in log
        sec=None
    else:
        sec,log=run([root/'manifest'/(name+'.json'),'-c','-b',str(b),'-S',str(steps),'--stepsPerIteration','5000','--randomSeed','3265','-o',file],trainlog)
    decode,info=run([file,'-D','-d','--saveMips','-i',dest,'--imageFormat','PNG'],root/'logs'/(key+'_'+name+'_decode.log'))
    rows=mat[name]
    assert len(list(dest.rglob('*.png')))==len(rows)*rows[0]['mips']
    for row in rows:
        k=slot_name(row['slot'])
        for i in range(row['mips']):
            path=dest/(k+'.png' if i==0 else f'mips/{k}.{i:02}.png')
            with Image.open(path) as im:
                im.load()
                assert im.size==(max(1,row['width']>>i),max(1,row['height']>>i)) and im.mode in ('RGB','P','L','RGBA'),path
    assert 'RGB color space: sRGB' in info and info.count('RGB color space: Linear')==len(rows)-1
    numbers=lambda rx,st:float(re.findall(rx,st)[-1])
    record={'name':name,'profile':key,'width':rows[0]['width'],'mips':rows[0]['mips'],'maps':len(rows),'requested_bpp':b,'steps':steps,'ntc_bytes':file.stat().st_size,
            'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'train_wall':round(sec,3) if sec else None,'decode_wall':round(decode,3),'nominal_bpp':numbers(r'--bitsPerPixel ([.\d]+)',info),
            'cuda_ms':numbers(r'CUDA decompression time: ([.\d]+)',info),'train_db':numbers(r'intermediate PSNR: ([.\d]+)',log)}
    spec.write_text(json.dumps(record,indent=2))
    print(key,name,record['ntc_bytes'],record['nominal_bpp'],record['train_db'],record['train_wall'],record['cuda_ms'],flush=True)
for k in sys.argv[3].split(','):
    for name in (sys.argv[4:] or ['hewn','blackiron','slate']+[k for k in mat if k not in ('hewn','blackiron','slate')]):
        encode(name,k,50000)
