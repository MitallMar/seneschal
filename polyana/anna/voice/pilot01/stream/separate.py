from pathlib import Path
import numpy as np, soundfile as sf, subprocess as sp, csv, json, os, time
os.environ['TORCH_HOME']=str(Path('weights').resolve())
import torch, torchaudio
torch.set_num_threads(4)
sr=44100
def secs(x):
 h,m,s=map(int,x.split(':'));return h*3600+m*60+s
Path('raw').mkdir(exist_ok=True); Path('voice').mkdir(exist_ok=True)
tasks={}
for folder in sorted(Path('../../Pilot01_inputs').glob('Twitch_*')):
 for i,row in enumerate(csv.DictReader((folder/'intervals.csv').open(encoding='utf-8-sig')),1):
  k=folder.name[-1]+'_'+str(i)
  a,b=map(secs,[row['start'],row['end']])
  tasks[k]=dict(row,a=a,b=b,path=str(folder/'incoming'/row['source']))
Path('index.json').write_text(json.dumps(tasks,indent=2,ensure_ascii=False),encoding='utf8')
for k,t in tasks.items():
 p=Path('raw',k+'.wav')
 if not p.exists():sp.run(['ffmpeg','-loglevel','error','-ss',str(t['a']),'-i',t['path'],'-t',str(t['b']-t['a']),'-ar','44100','-c:a','pcm_f32le',str(p)],check=True)
 assert sf.info(p).frames==(t['b']-t['a'])*sr
 print(k,sf.info(p).duration,flush=True)
model=torchaudio.pipelines.HDEMUCS_HIGH_MUSDB_PLUS.get_model().eval().cuda()
idx=model.sources.index('vocals')
n=10*sr;ov=sr;fade=np.linspace(0,1,ov,dtype=np.float32)
start=time.time()
with torch.inference_mode():
 for k,t in tasks.items():
  out=Path('voice',k+'.wav')
  if out.exists() and sf.info(out).frames==(t['b']-t['a'])*sr:continue
  with sf.SoundFile('raw/'+k+'.wav') as f,sf.SoundFile(out,'w',sr,1,subtype='FLOAT') as g:
   prev=None
   for j in range(0,len(f),n-ov):
    f.seek(j); x=f.read(n,dtype='float32')
    data=torch.from_numpy(np.pad(x,((0,n-len(x)),(0,0))).T.copy()).cuda()
    ref=data.mean(0);mu=ref.mean();std=ref.std().clamp(min=1e-6)
    y=(model(((data-mu)/std)[None])[0,idx].mean(0)*std+mu).cpu().numpy()[:len(x)]
    assert np.isfinite(y).all()
    if prev is not None:y[:ov]=prev*(1-fade)+y[:ov]*fade
    if j+n>=len(f):g.write(y);break
    g.write(y[:-ov]);prev=y[-ov:]
    if j%(90*sr)==0:print(k,j/sr,round(time.time()-start,1),flush=True)
  assert sf.info(out).frames==sf.info('raw/'+k+'.wav').frames
  print('done',k,round(time.time()-start,1),flush=True)
