import sys,json,os
from pathlib import Path
import numpy as np,soundfile as sf
root=Path('../Anna_Voice').resolve()
sys.path.insert(0,str(root/'tools'))
import quality as q
import torch
work=Path('Anna01')
out=work/'listen';out.mkdir(exist_ok=True)
paths={'source':'vox/source.wav','ref':'vox/reference.wav','vox':'vox/result.wav','seed':'seed44/result.wav'}
for epoch in [5,10]:
 for key in ['source','vox']:paths[key+str(epoch)]=f'{key}_rvc{epoch}.wav'
torch.set_num_threads(4)
q.envelopes={}
model=root/'models/whisper-small'
q.proc=q.WhisperProcessor.from_pretrained(model,local_files_only=True)
q.asr=q.WhisperForConditionalGeneration.from_pretrained(model,local_files_only=True,dtype=torch.float16).cuda().eval()
results={}
for k,path in paths.items():
 y,s=sf.read(work/path,dtype='float32')
 if y.ndim==2:y=y.mean(1)
 assert np.isfinite(y).all() and abs(y).max()>.01
 file=out/(k+'.wav')
 sf.write(file,y,s,subtype='PCM_24')
 d=q.stats(file)
 if k=='ref':d.pop('word_edits');d.pop('words')
 else:
  base='vox' if k.startswith('vox') else 'source'
  a,b=q.envelopes[base],q.envelopes[k];size=min(len(a),len(b))
  d['pause_pct']=round(float(np.mean((a[:size]>-25)==(b[:size]>-25)))*100,1)
  d['delta_ms']=round((d['seconds']-results.get(base,d)['seconds'])*1000)
 results[k]=d
 print(k,d,flush=True)
(out/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
