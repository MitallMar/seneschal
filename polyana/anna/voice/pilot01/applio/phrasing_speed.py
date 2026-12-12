from pathlib import Path
import numpy as np,sys,json,random
root=Path('../Anna_Voice').resolve()
sys.path.insert(0,str(root/'tools'))
import worker
from voxcpm import VoxCPM
import torch,soundfile as sf
d=Path('Anna01/phrasing').resolve()
torch.set_num_threads(4)
m=VoxCPM(str(root/'models/VoxCPM2'),enable_denoiser=False,optimize=False,device='cuda')
job=json.loads((d.parent/'vox/job.json').read_text(encoding='utf8'))
for key,file in [('chat','3_2_095640'),('slow','1_2_001253'),('laugh','3_2_258222')]:
 p=root/'experiments/Pilot01/control'/(file+'.wav')
 for seed in [8325,8326]:
  torch.manual_seed(seed);np.random.seed(seed);random.seed(seed)
  with torch.no_grad():y=np.asarray(m.generate(text=job['text'],reference_wav_path=str(p),cfg_value=2.0,inference_timesteps=12,normalize=False,denoise=False,max_len=900),dtype=np.float32).reshape(-1)
  sf.write(d/f'{key}{seed}.wav',y*min(1,.95/abs(y).max()),m.tts_model.sample_rate,subtype='PCM_24')
  print(key,seed,len(y)/m.tts_model.sample_rate,flush=True)
