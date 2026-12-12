import sys,json,time,subprocess
from pathlib import Path
import numpy as np,soundfile as sf
import torch,torchaudio as ta
root=Path('../..').resolve()
sys.path.insert(0,str(root/'src/seed'))
from modules.campplus.DTDNN import CAMPPlus
torch.set_num_threads(3)
model=CAMPPlus(feat_dim=80,embedding_size=192)
model.load_state_dict(torch.load(root/'models/campplus/campplus_cn_common.bin',map_location='cpu',weights_only=True))
model.eval().cuda()
with torch.inference_mode():
 for k,t in json.load(open('index.json',encoding='utf8')).items():
  name='voice/'+k+'.wav'
  while sf.info(name).frames!=(t['b']-t['a'])*44100:time.sleep(3)
  a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',name,'-ar','16000','-f','f32le','-']),dtype='float32')
  a=torch.from_numpy(a.copy()).reshape(-1,16000)
  vec=[]
  for i in range(0,len(a)-2,48):
   data=a[i:i+50].reshape(1,-1)
   f=ta.compliance.kaldi.fbank(data,num_mel_bins=80,dither=0,sample_frequency=16000)
   batch=torch.stack([f[j*100:j*100+298] for j in range(data.numel()//16000-2)])
   vec.append(torch.nn.functional.normalize(model((batch-batch.mean(1,keepdim=True)).cuda()),dim=1).cpu().numpy())
  np.save('tmp_'+k,np.vstack(vec))
  print(k,len(np.vstack(vec)))
