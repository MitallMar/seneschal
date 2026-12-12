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
p=str(d/'prompt.wav')
txt='Это было слишком нереально. Это было… Это было всё-таки слишком нереально для меня.'
a='А я покупала, помню, какую-то шоколадку в детстве за десять рублей.'
b='А я… я покупала, помню, какую-то шоколадку в детстве за десять рублей.'
long='А я… я покупала, помню, какую-то шоколадку в детстве за десять рублей. Я всегда просила у мамы десять рублей… шла в киоск и покупала эту шоколадку.'
for k,line,cont in [('long1',long,True),('long2',long,False),('long3','(Говорит мягко и неторопливо, с лёгким придыханием и естественными паузами.)'+long,False)]:
 torch.manual_seed(8325);np.random.seed(8325);random.seed(8325)
 job=dict(text=line,reference_wav_path=p,cfg_value=2.0,inference_timesteps=12,normalize=False,denoise=False,max_len=300)
 if cont:job.update(prompt_text=txt,prompt_wav_path=p)
 (d/(k+'.json')).write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding='utf8')
 with torch.no_grad():y=np.asarray(m.generate(**job),dtype=np.float32).reshape(-1)
 assert np.isfinite(y).all() and abs(y).max()>.01
 sf.write(d/(k+'.wav'),y*min(1,.95/abs(y).max()),m.tts_model.sample_rate,subtype='PCM_24')
 print(k,len(y)/m.tts_model.sample_rate,flush=True)
