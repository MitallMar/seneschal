import os,json,sys
from pathlib import Path
import soundfile as sf,numpy as np,torch
from scipy.signal import resample_poly
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
from transformers import WhisperProcessor,WhisperForConditionalGeneration
torch.set_num_threads(4)
model=Path('../../models/whisper-small').resolve()
proc=WhisperProcessor.from_pretrained(model,local_files_only=True)
net=WhisperForConditionalGeneration.from_pretrained(model,local_files_only=True,dtype=torch.float16).cuda().eval()
rows=json.load(open('cuts.json'))
if len(sys.argv)>1:rows=json.load(open(sys.argv[1]))
def read(x):
 w,sr=sf.read(x.get('mode',x['method'])+'/'+x['k']+'.wav',start=x['a']*441,stop=x['z']*441,dtype='float32')
 if w.ndim>1:w=w.mean(1)
 return resample_poly(w,160,441)
out=Path('text.jsonl')
done={json.loads(l)['id'] for l in out.read_text(encoding='utf8').splitlines()} if out.exists() else set()
rows=[x for x in rows if x['id'] not in done]
with torch.inference_mode(),out.open('a',encoding='utf8') as f:
 for i in range(0,len(rows),12):
  batch=rows[i:i+12]
  features=proc([read(x) for x in batch],sampling_rate=16000,return_tensors='pt',return_attention_mask=True)
  tokens=net.generate(features.input_features.to('cuda',dtype=torch.float16),attention_mask=features.attention_mask.cuda(),language='ru',task='transcribe',max_new_tokens=90)
  for x,txt in zip(batch,proc.batch_decode(tokens,skip_special_tokens=True)):
   f.write(json.dumps(dict(id=x['id'],text=txt.strip()),ensure_ascii=False)+'\n')
  f.flush();print(i+len(batch),flush=True)
