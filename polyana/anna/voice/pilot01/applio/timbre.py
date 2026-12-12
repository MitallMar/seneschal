from pathlib import Path
import sys,torch,torchaudio as ta,numpy as np,soundfile as sf,json
from scipy.signal import resample_poly
root=Path('../Anna_Voice').resolve()
sys.path.insert(0,str(root/'src/seed'))
from modules.campplus.DTDNN import CAMPPlus
torch.set_num_threads(4)
model=CAMPPlus(feat_dim=80,embedding_size=192)
model.load_state_dict(torch.load(root/'models/campplus/campplus_cn_common.bin',map_location='cpu',weights_only=True))
model.eval()
@torch.inference_mode()
def embed(path):
 y,s=sf.read(path,dtype='float32')
 t=torch.from_numpy(resample_poly(y,16000,s)).reshape(1,-1)
 f=ta.compliance.kaldi.fbank(t,num_mel_bins=80,dither=0,sample_frequency=16000)
 return torch.nn.functional.normalize(model((f-f.mean(0))[None]),dim=1)[0].numpy()
refs=[p for p in (root/'experiments/Pilot01/control').glob('*.wav') if p.stem!='3_2_095640']
assert len(refs)==7
mat=np.stack([embed(p) for p in refs])
d=Path('Anna01/listen')
r={}
for p in sorted(d.glob('*.wav')):
 vals=mat@embed(p)
 r[p.stem]=[round(float(x),3) for x in np.percentile(vals,[25,50,75])]
 print(p.stem,r[p.stem])
(d/'timbre.json').write_text(json.dumps(dict(controls=[p.name for p in refs],cosine_quartiles=r),indent=2))
